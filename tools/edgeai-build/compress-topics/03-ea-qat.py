# Compression 1.3: quantisation aware training. Checked against Bengio, Leonard and Courville, "Estimating or
# Propagating Gradients Through Stochastic Neurons" (2013, the straight through estimator), Jacob et al. (CVPR 2018,
# simulated quantisation in training, batch norm freezing), Krishnamoorthi's whitepaper (2018), Esser et al., "Learned
# Step Size Quantization" (LSQ, ICLR 2020), Google's "Gemma 3 QAT Models" post (April 2025: int4 QAT, the 27B model
# from 54 GB in BF16 to 14.1 GB), Apple's 2025 foundation model report (2 bit QAT for the on-device model), Ma et al.,
# "The Era of 1-bit LLMs" (BitNet b1.58, 2024), and the PyTorch torchao QAT and TensorFlow Model Optimization docs.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-qat')
K = Kit()

K.code('fake', r'''
# Fake quantisation: quantise and dequantise in the forward pass, so training "feels" the rounding
import numpy as np

def fake_quant(x, s, bits=4):
    qmax = 2 ** (bits - 1) - 1
    return np.clip(np.round(x / s), -qmax, qmax) * s

w = np.array([0.31, -0.07, 0.52, 0.18])
print("weights      :", w)
print("4 bit (s=0.1):", fake_quant(w, 0.1))
print("still floats, but only on the grid: the next layer sees exactly what the device will compute")
''')

K.code('ste', r'''
# The straight through estimator: round() has zero gradient almost everywhere, so we pretend it is the identity
import numpy as np

x = np.linspace(-0.25, 0.25, 6)
s = 0.1
forward = np.round(x / s) * s
true_grad = np.zeros_like(x)                                         # the real slope of a staircase: flat
ste_grad = ((x / s > -7) & (x / s < 7)).astype(float)               # STE: slope 1 inside the range, 0 outside
for a, f, t, g in zip(x, forward, true_grad, ste_grad):
    print(f"x={a:+.2f}  rounded={f:+.2f}  true slope={t:.0f}  STE slope={g:.0f}")
''')

K.code('qat', r'''
# Train a tiny linear model with 2 bit weights, with and without QAT, and compare
import numpy as np

rng = np.random.default_rng(0)
X = rng.normal(size=(500, 4))
w_true = np.array([0.9, -0.4, 0.25, 0.6])
y = X @ w_true + rng.normal(0, 0.05, 500)

def q(w, s=0.3, bits=2):                       # 2 bits: only the levels -s, 0, +s
    qmax = 2 ** (bits - 1) - 1
    return np.clip(np.round(w / s), -qmax, qmax) * s

def train(qat, steps=300, lr=0.05):
    w = np.zeros(4)
    for _ in range(steps):
        wf = q(w) if qat else w                 # QAT: the forward pass uses the quantised weights
        grad = X.T @ (X @ wf - y) / len(X)      # STE: use this gradient for the float weights
        w -= lr * grad
    return w

for name, flag in [("float training, then quantise (PTQ)", False), ("quantisation aware training", True)]:
    w = train(flag)
    mse = ((X @ q(w) - y) ** 2).mean()
    print(f"{name:38s} 2 bit weights {q(w)}  error {mse:.4f}")
''', long=True)

K.lesson('why', 'Why train with quantisation', f'''
{talk('Post training quantisation works well at 8 bits. At 4 bits and below it often breaks, because the model never learned to live with such coarse numbers. Quantisation aware training, QAT, fixes this by letting the model practise. During training, the weights and activations are rounded in the forward pass, exactly as they will be on the device. The model feels the rounding errors and adjusts its weights to work well despite them. It is like a singer who rehearses with the same small microphone they will use on stage, rather than a studio one.')}
{wwh('Quantisation aware training simulates quantisation during training or fine tuning, so the model learns weights that still work after rounding.',
     'Below 8 bits, or for sensitive models, PTQ can lose a lot of accuracy. QAT usually recovers most of it.',
     'Insert fake quantisation (quantise then dequantise) in the forward pass, pass gradients straight through the rounding, and fine tune for a short while.')}
{table(['Who used QAT', 'Result'], [
    ['Google, Gemma 3 QAT models (April 2025)', 'int4 versions with quality close to BF16. The 27B model went from 54 GB to 14.1 GB.'],
    ['Apple on device model (2025 report)', 'About 3 billion parameters trained to work at 2 bits per weight.'],
    ['Google, integer only MobileNets (2018)', 'QAT with frozen batch norm statistics for 8 bit phones.'],
    ['BitNet b1.58 (2024)', 'Models trained from scratch with weights of only -1, 0 and +1.']])}
''', kw=['quantisation aware training', 'QAT', 'low bit', 'Gemma 3 QAT', 'BitNet', 'fine tuning'])

K.lesson('fake', 'Fake quantisation', f'''
{talk('In QAT the weights are still stored as floats during training, so they can change by tiny amounts. But before they are used, each weight is quantised and immediately dequantised. The result is still a float, but it sits exactly on the integer grid. This is called fake quantisation, or simulated quantisation. Activations get the same treatment, usually with a range learned during training. So every layer sees exactly the values the device will compute, and the loss reflects the real, rounded model.')}
{fx('Fake quantisation', 'fq(x) = s &middot; clamp( round( x / s ), q<sub>min</sub>, q<sub>max</sub> )', 'Quantise and dequantise in one step. Output is a float on the grid.', key=True)}
{run('fake')}
{viz('eaqat')}
''', kw=['fake quantisation', 'simulated quantisation', 'quantise dequantise', 'grid', 'shadow weights'])

K.lesson('ste', 'The straight through estimator', f'''
{talk('There is a problem. Rounding is a staircase. Its slope is zero almost everywhere and undefined at the jumps. Gradient descent needs slopes, so with honest gradients nothing would ever change. The trick, described by Yoshua Bengio and colleagues in 2013, is the straight through estimator, STE. In the backward pass we pretend the rounding was not there, and pass the gradient straight through, as if the function were the identity. We only block it outside the clipping range, where the value is stuck at the end of the grid. It is a white lie, but it works remarkably well.')}
{fx('Straight through estimator', frac('&part; fq(x)', '&part; x') + ' &asymp; 1 if q<sub>min</sub> &le; x / s &le; q<sub>max</sub>, else 0', 'Treat rounding as the identity inside the range.', key=True)}
{run('ste')}
{note('Learned Step Size Quantization (LSQ, Esser et al., ICLR 2020) also learns the scale s itself by gradient descent, which helps a lot at 2 to 4 bits.', 'tip')}
''', kw=['straight through estimator', 'STE', 'gradient', 'rounding', 'LSQ', 'learned step size'])

K.lesson('practice', 'QAT in practice', f'''
{talk('You rarely train from scratch with QAT. Instead you take the trained float model, insert fake quantisation, and fine tune for a small share of the original training, often a few percent of the epochs, with a small learning rate. Start from good PTQ ranges. Freeze batch norm statistics after a while, because they keep changing otherwise and the folded weights jump around. Then export the quantised model. In PyTorch the torchao library prepares and converts models for QAT, and TensorFlow has the Model Optimization toolkit for LiteRT models.')}
{steps('A QAT fine tuning recipe', [
    'Start from the trained float model and its PTQ ranges.',
    'Insert fake quantisation for weights and activations (torchao QAT prepare, or TF Model Optimization quantize_model).',
    'Fine tune with about one tenth of the original learning rate for a few percent of the original epochs.',
    'Freeze batch norm statistics and observers for the last part.',
    'Convert to a real quantised model and export it.',
    'Compare accuracy against the float model and the PTQ model on the same test set.'])}
{run('qat')}
{tradeoff([
    ['PTQ', 'Minutes, no training pipeline, a little data', 'May lose accuracy at low bits'],
    ['QAT', 'Best accuracy at 4 bits and below', 'Needs the training data, code and GPU time'],
    ['QAT plus distillation', 'Even better: the float model teaches the quantised one', 'More engineering']])}
''', kw=['QAT recipe', 'fine tuning', 'learning rate', 'freeze batch norm', 'torchao', 'TensorFlow Model Optimization'])

K.lesson('lowbit', 'Very low bits', f'''
{talk('With QAT, models can go surprisingly low. Apple reported its roughly three billion parameter on device model was trained to work at 2 bits per weight. BitNet b1.58 from Microsoft Research in 2024 trained language models from scratch whose weights are only minus one, zero or plus one, about 1.58 bits each, because log base 2 of 3 is about 1.58. With such weights, matrix multiplication needs only additions and subtractions. These methods need full training or long fine tuning, but they show where edge AI is heading.')}
{fx('Bits for 3 levels', 'log<sub>2</sub> 3 &asymp; 1.58 bits', 'Weights in -1, 0, +1.')}
{see('edge-ai', 'ea-llmquant', 'LLM quantisation: GPTQ, AWQ and GGUF', 'Compression 2.1 covers the 4 bit methods used for language models without retraining.')}
''', kw=['2 bit', 'ternary', 'BitNet b1.58', '1.58 bit', 'low bit training'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the model can practise with rounding during training. A student writes fake quantisation and the straight through estimator. A professional runs QAT fine tuning to rescue a 4 bit model. An expert designs learned scales and very low bit training.')}
{ladder(
    '<p>Let the model practise with rounded numbers, so it is not surprised on the phone.</p>',
    '<p>fq(x) = s round(x/s), STE gradient of 1 inside the range.</p>',
    '<p>QAT fine tuning recipes, freezing batch norm, torchao and TF Model Optimization, QAT plus distillation.</p>',
    '<p>LSQ, mixed precision search, 2 bit and ternary training, quantised training of LLMs.</p>')}
{grow('Know why QAT helps.', 'Write fake quant and STE.', 'Train at very low bits.')}
{deep('why STE works', '<p>The rounded value is never more than s/2 from the float value, so the float weights and the rounded weights are close neighbours. Following the gradient of the loss with respect to the rounded weights, and applying it to the float weights, moves both in roughly the right direction. Over many steps the float weights cross rounding boundaries when it helps.</p>')}
''', kw=['beginner', 'expert', 'STE intuition'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>QAT</b>: simulate quantisation while training so the model learns to cope with rounding.',
    '<b>Fake quant</b>: fq(x) = s &middot; clamp(round(x/s)). Floats on the grid.',
    '<b>STE</b>: treat rounding as the identity in the backward pass, inside the range (Bengio 2013). LSQ learns s.',
    '<b>Practice</b>: fine tune a few percent of epochs, small learning rate, freeze batch norm, then convert.',
    '<b>Low bits</b>: Gemma 3 QAT int4 (2025), Apple 2 bit (2025), BitNet b1.58.'],
    'Compression 2.1: LLM quantisation with GPTQ, AWQ and GGUF.')}
{files('Two tasks: fake quantisation and the STE gradient mask.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'QAT stands for', ['Quick AI test', 'Quantisation aware training', 'Quantum accuracy test', 'Query and tune'], 1, 'Training aware of rounding.', 'The model practises with rounded numbers.')
K.quiz('e', 'Fake quantisation outputs', ['Integers only', 'Floats that sit on the quantisation grid', 'Random numbers', 'Nothing'], 1, 'Quantise then dequantise.', 'Still floats.')
K.quiz('e', 'When is QAT most useful?', ['At 32 bits', 'At 4 bits and below, or when PTQ loses too much', 'Never', 'Only for databases'], 1, 'Low bits.', 'PTQ is enough at 8 bits for many models.')
K.quiz('m', 'The true gradient of round(x) is', ['1 everywhere', 'Zero almost everywhere', '2', 'Negative'], 1, 'A staircase.', 'That is why STE is needed.')
K.quiz('m', 'The straight through estimator passes the gradient', ['As zero', 'As if rounding were the identity, inside the clip range', 'Only for biases', 'Backwards in time'], 1, 'Identity.', 'Zero outside the range.')
K.quiz('m', 'A QAT fine tune usually uses', ['A big learning rate from scratch', 'A small learning rate for a few percent of the original epochs', 'No data', 'Only one step'], 1, 'Gentle fine tuning.', 'Start from the float model.')
K.quiz('m', 'Why freeze batch norm statistics late in QAT?', ['They are wrong', 'Changing statistics make the folded weights jump around', 'To save disk', 'To add bits'], 1, 'Stability.', 'Jacob et al., 2018.')
K.quiz('h', 'LSQ learns', ['The labels', 'The quantisation step size s by gradient descent', 'The bit width', 'The dataset'], 1, 'Learned step size.', 'Esser et al., ICLR 2020.')
K.quiz('h', 'BitNet b1.58 weights take values', ['0 to 255', '-1, 0 and +1', 'Any float', 'Only 0'], 1, 'Ternary.', 'log2 3 is about 1.58.')
K.quiz('h', 'Google’s Gemma 3 27B QAT int4 model needs about', ['54 GB', '14.1 GB', '1 GB', '200 GB'], 1, 'Four times smaller.', 'From 54 GB in BF16.')
K.quiz('x', 'Interview: PTQ int4 of your speech model loses 6 points of word accuracy. What next?', ['Ship it', 'QAT fine tune from the float model with fake quant and STE, learned scales, a small learning rate, distillation from the float model as teacher, and compare on the same test set', 'Go to int2 with PTQ', 'Remove the decoder'], 1, 'QAT plus distillation.', 'Measure against float and PTQ.')

K.calc('e', 'With s = 0.1, what is round(0.27 / 0.1) &times; 0.1?', '0.3', 'Round 2.7.', ['0.27 / 0.1 = 2.7.', 'Round to 3.', eq('3 &times; 0.1 = 0.3')], check=0.3)
K.calc('e', '4 bit symmetric levels go from -7 to 7. How many levels is that?', '15', 'Count.', ['-7 to -1 is 7 levels.', '0 and 1 to 7 is 8 more.', eq('15 levels')], check=15)
K.calc('m', 's = 0.1, 4 bit symmetric. What is fq(1.5)? (clipped)', '0.7', 'Clip at 7.', ['1.5 / 0.1 = 15.', 'Clip to 7.', eq('7 &times; 0.1 = 0.7')], check=0.7)
K.calc('m', 'In the same setup, is the STE gradient at x = 1.5 equal to 0 or 1?', '0', 'Outside the range.', ['x / s = 15.', '15 is above q<sub>max</sub> = 7.', eq('gradient 0')], check=0)
K.calc('h', 'A 27B model in BF16 is 54 GB. At int4 weights alone, how many GB?', '13.5', '4 bits is a quarter of 16.', ['54 / 4.', 'Scales and other layers add a little.', eq('13.5 GB (Google reported 14.1 GB)')], check=13.5)
K.calc('h', 'How many bits are needed to store 3 levels, as log2 3? (2 decimals)', '1.58', 'Log base 2.', ['2<sup>1</sup> = 2 and 2<sup>2</sup> = 4.', 'log<sub>2</sub> 3 is between.', eq('&asymp; 1.58')], check=1.585, tol=0.006)

K.assign('fq', 'e', 'Fake quantisation',
         '<p>Write <code>fq(x, s, bits)</code> returning s &times; clamp(round(x / s), -qmax, qmax) with qmax = 2<sup>bits - 1</sup> - 1, rounded to 4 decimals.</p>',
         '''
def fq(x, s, bits):
    # your code here
    pass
''', [('fq(0.27, 0.1, 4)', 0.3), ('fq(1.5, 0.1, 4)', 0.7), ('fq(-0.04, 0.1, 8)', 0.0), ('fq(-2.0, 0.5, 2)', -0.5)],
         '''
def fq(x, s, bits):
    qmax = 2 ** (bits - 1) - 1
    q = max(-qmax, min(qmax, round(x / s)))
    return round(q * s, 4)
''', 'Clamp after rounding.', '<p>In QAT this runs in the forward pass for every weight.</p>')
K.assign('ste', 'm', 'Straight through gradient',
         '<p>Write <code>ste_grad(xs, s, bits, upstream)</code>. For each x in the list xs, return upstream if -qmax &le; x / s &le; qmax, else 0, as a list.</p>',
         '''
def ste_grad(xs, s, bits, upstream):
    # your code here
    pass
''', [('ste_grad([0.1, 0.9, -0.2], 0.1, 4, 1.0)', [1.0, 0, 1.0]), ('ste_grad([0.7, -0.7], 0.1, 4, 2.0)', [2.0, 2.0])],
         '''
def ste_grad(xs, s, bits, upstream):
    qmax = 2 ** (bits - 1) - 1
    return [upstream if -qmax <= x / s <= qmax else 0 for x in xs]
''', 'Inside the range: pass through. Outside: block.', '<p>Blocking outside the range stops weights drifting further past the grid.</p>')

K.must('QAT', 'Simulate quantisation during training or fine tuning so the model learns rounding robust weights. Use it below 8 bits or when PTQ fails.')
K.must('Fake quant', 'fq(x) = s &middot; clamp(round(x/s), q<sub>min</sub>, q<sub>max</sub>): floats on the grid in the forward pass.')
K.must('STE', 'Backward pass treats rounding as identity inside the range, zero outside (Bengio 2013). LSQ learns the step size.')
K.must('Recipe', 'Start from float and PTQ ranges, fine tune a few percent of epochs at a small LR, freeze batch norm, convert, compare.')
K.must('Low bits', 'Gemma 3 QAT int4 (27B: 54 GB to 14.1 GB), Apple 2 bit on device model, BitNet b1.58 ternary weights.')

T = K.topic(
    slug='ea-qat', topic='ea-qat', step=(1, 'Quantisation', 'ea-c1', 'Fewer bits per number: the maths, calibration and training for low bits.', 'Compression'),
    title='Quantisation aware training: teaching a model to live with fewer bits', short='Quantisation aware training', badge='1.3', minutes=50,
    lead='Why PTQ breaks at low bits, fake quantisation in the forward pass, the straight through estimator for gradients through rounding, a practical QAT fine tuning recipe, and very low bit models such as Gemma 3 QAT, Apple’s 2 bit model and BitNet.',
    desc='quantisation aware training, QAT, fake quantisation, straight through estimator, STE, LSQ, learned step size, batch norm freezing, torchao, Gemma 3 QAT, 2 bit, BitNet b1.58',
    summary='Fake quantisation, the straight through estimator and QAT recipes.',
    keywords=['quantisation aware training', 'fake quantisation', 'straight through estimator', 'low bit'],
    recap='<p>QAT lets the model rehearse with rounded numbers: fake quantise in the forward pass, pass gradients straight through, fine tune gently, and low bit models keep their accuracy.</p>',
    added='2026-12-07')
