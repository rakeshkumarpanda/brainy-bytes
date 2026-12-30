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
base = rng.normal(size=(500, 2))
X = np.column_stack([base[:, 0], base[:, 0] + rng.normal(0, 0.1, 500), base[:, 1]])   # inputs 1 and 2 are almost the same
w_true = np.array([0.14, 0.14, 0.3])
y = X @ w_true + rng.normal(0, 0.02, 500)

def q(w, s=0.3):                               # 2 bits: only the levels -s, 0, +s
    return np.clip(np.round(w / s), -1, 1) * s

def loss(w):
    return ((X @ w - y) ** 2).mean()

def train(qat, steps=300, lr=0.05):
    w = np.zeros(3)
    best = w
    for _ in range(steps):
        used = q(w) if qat else w              # QAT: the forward pass uses the rounded weights
        w = w - lr * X.T @ (X @ used - y) / len(X)     # straight through: the gradient moves the hidden float weights
        if loss(q(w)) < loss(q(best)):         # keep the hidden weights that work best after rounding
            best = w
    return best if qat else w

for name, flag in [("float training, then round (PTQ)", False), ("quantisation aware training", True)]:
    w = train(flag)
    print(f"{name:34s} hidden {np.round(w, 3)}  used {q(w)}  error {loss(q(w)):.4f}")
''', long=True)

K.lesson('why', 'Why train with quantisation', f'''
<h3>Practising with the wrong shoes</h3>
<p>A dancer practises for months in soft trainers. On the evening of the performance she gets stiff boots. She knows every step, and she stumbles all the same. If she had practised in the boots, she would have learned to take smaller steps at the difficult places.</p>
<p>A network is trained with fine numbers of 32 bits. Afterwards we put it into 4 bits. At 8 bits that is like a slightly tighter shoe, hardly noticeable. At 4 and below it is the boots. Quantisation aware training, QAT, lets the network practise in the boots.</p>
{wwh('Quantisation aware training simulates quantisation during training or fine tuning, so the model learns weights that still work after rounding.',
     'Below 8 bits, or for sensitive models, PTQ can lose a lot of accuracy. QAT usually recovers most of it.',
     'Insert fake quantisation (quantise then dequantise) in the forward pass, pass gradients straight through the rounding, and fine tune for a short while.')}
<p>What does &ldquo;practise&rdquo; mean? During training all the weights are rounded before they are used, exactly as they will be on the device later. The network makes mistakes because of this, notices it, and adjusts its weights so that they still work well after rounding. It finds places at which rounding does not hurt.</p>
{table(['Who used QAT', 'Result'], [
    ['Google, Gemma 3 QAT models (April 2025)', 'int4 versions with quality close to BF16. The 27B model went from 54 GB to 14.1 GB.'],
    ['Apple on device model (2025 report)', 'About 3 billion parameters trained to work at 2 bits per weight.'],
    ['Google, integer only MobileNets (2018)', 'QAT with frozen batch norm statistics for 8 bit phones.'],
    ['BitNet b1.58 (2024)', 'Models trained from scratch with weights of only -1, 0 and +1.']])}
<p>Look at the first line. A model with 27 billion parameters needs 54 gigabytes in the usual format. With 4 bits it is 14.1, and that fits onto one good graphics card at home. With ordinary rounding afterwards it would have become noticeably worse. Because it had practised, it stayed close to the original. The second line is even more extreme: at Apple a language model works with 2 bits per weight, so with only four different values, on a telephone.</p>
''', kw=['quantisation aware training', 'QAT', 'low bit', 'Gemma 3 QAT', 'BitNet', 'fine tuning'])

K.lesson('fake', 'Fake quantisation', f'''
<h3>A dress rehearsal</h3>
<p>There is a practical problem. While learning, a weight has to be changed in tiny steps: from 0.3100 to 0.3104. But if it is stored with 4 bits, it can only be 0.3 or 0.4. From 0.3 a step of 0.0004 leads nowhere. It would remain at 0.3 for ever.</p>
<p>The solution: each weight gets two forms. In secret there is an exact one with 32 bits, which is changed in tiny steps. Whenever it is needed for calculating, one takes a rounded copy. The network sees only the copy. The hidden one collects the small pushes until at some point it crosses the border, and then the copy jumps to the next value.</p>
{fx('Fake quantisation', 'fq(x) = s &middot; clamp( round( x / s ), q<sub>min</sub>, q<sub>max</sub> )', 'Quantise and dequantise in one step. Output is a float on the grid.', key=True)}
<p>This is called fake quantisation. &ldquo;Fake&rdquo;, because the number is rounded to the grid but is still stored as a normal number with 32 bits. So nothing is saved during training. It is a dress rehearsal: the costume is real, the audience is missing.</p>
{run('fake')}
<p>The program rounds four weights to a grid with a step of 0.1. 0.31 becomes 0.3, −0.07 becomes −0.1, 0.52 becomes 0.5. From now on the next layer sees exactly the values that it will see on the telephone.</p>
{viz('eaqat')}
<p>The animation follows a single weight. It has to hit 0.6, but the grid has only 0.5 and 0.75. The hidden weight starts at −0.9. In the first step it makes a leap to 0.06, then to 0.42, 0.48, 0.54, 0.60. All this time the network uses 0.5, and the loss stays the same. If you looked only at the loss, you would think that nothing was happening. But below the surface the hidden weight is moving. At 0.66 it crosses the border, and the copy jumps to 0.75. Now it is too large, and it is pushed back.</p>
<p>This to and fro at the border is no mistake in the animation. It really happens, and it has a name, oscillation. At the end of the training one therefore holds such weights fast so that they come to rest.</p>
<p>Take the second suggestion, a target that lies exactly on the grid. There the loss becomes zero. Then the coarse grid, and you see how large the remaining error becomes.</p>
''', kw=['fake quantisation', 'simulated quantisation', 'quantise dequantise', 'grid', 'shadow weights'])

K.lesson('ste', 'The straight through estimator', f'''
<h3>A staircase has no slope</h3>
<p>A network learns by asking: if I make this weight slightly larger, does the error become smaller? It feels which way is downhill, like somebody walking down a mountain in the fog. This feeling for the slope is called the gradient.</p>
<p>But rounding is a staircase. If you are standing in the middle of a step and move your foot a little, you do not get any lower. The slope is zero. And right at the edge it suddenly goes down vertically. If you ask honestly, the answer is nearly always: &ldquo;It makes no difference in which direction you go.&rdquo; Then nobody learns anything.</p>
<h3>A useful white lie</h3>
<p>The solution of 2013 is so simple that one hardly dares to believe it. When calculating forwards one rounds. When going backwards, when asking about the slope, one pretends that there had been no rounding. Instead of the staircase one imagines the smooth ramp that runs along it. A staircase does lead downwards on the whole, after all.</p>
{fx('Straight through estimator', frac('&part; fq(x)', '&part; x') + ' &asymp; 1 if q<sub>min</sub> &le; x / s &le; q<sub>max</sub>, else 0', 'Treat rounding as the identity inside the range.', key=True)}
<p>This is called the straight through estimator, STE. The gradient is simply passed straight through the rounding. There is one exception: if the weight is already beyond the last drawer, one stops pushing it even further out.</p>
{run('ste')}
<p>The output shows six places. Everywhere the true slope is 0, and with the trick it is 1. With 1 one can learn.</p>
<p>Is that allowed? Strictly speaking it is wrong. But look at the animation again: the hidden weight moved in the right direction every time, and in the end it was where it belonged. In mathematics one would like to have a proof. In engineering people often take what has worked for more than ten years.</p>
{note('Learned Step Size Quantization (LSQ, Esser et al., ICLR 2020) also learns the scale s itself by gradient descent, which helps a lot at 2 to 4 bits.', 'tip')}
<p>What does this note mean? So far the step width was fixed. With LSQ the network learns it too. So it may choose the size of its own boots. With 8 bits it hardly matters, and with 2 or 3 it makes a clear difference.</p>
''', kw=['straight through estimator', 'STE', 'gradient', 'rounding', 'LSQ', 'learned step size'])

K.lesson('practice', 'QAT in practice', f'''
<h3>Not from the beginning</h3>
<p>You do not have to train the model again from the start. It already knows everything. It only needs a few rehearsals in the boots. Usually a few per cent of the original training time are enough.</p>
{steps('A QAT fine tuning recipe', [
    'Start from the trained float model and its PTQ ranges.',
    'Insert fake quantisation for weights and activations (torchao QAT prepare, or TF Model Optimization quantize_model).',
    'Fine tune with about one tenth of the original learning rate for a few percent of the original epochs.',
    'Freeze batch norm statistics and observers for the last part.',
    'Convert to a real quantised model and export it.',
    'Compare accuracy against the float model and the PTQ model on the same test set.'])}
<p>Two of these steps deserve a reason. Step three, the small learning rate: the network is almost right. If you give it large pushes now, it will forget what it knew. You do not repair a watch with a hammer. Step four, freezing: batch normalisation keeps recalculating averages. As these are folded into the weights, the weights would twitch with every step and jump from one drawer to another. So after some time one holds them fast, and everything becomes calm.</p>
<h3>Why rehearsing beats rounding</h3>
{run('qat')}
<p>This program shows the core of the matter with three weights, and it is worth going through slowly. There are only three permitted values: −0.3, 0 and 0.3. The first two inputs are almost the same, as with two thermometers that hang side by side. The right weights would be 0.14, 0.14 and 0.3.</p>
<p>First the ordinary way. The training finds 0.14, 0.14 and 0.3, perfect. Then rounding. 0.14 is nearer to 0 than to 0.3, so 0. Twice. Now both thermometers are switched off, and the network has lost this information completely. The error is 0.0779.</p>
<p>Now the rehearsal. During training the network notices: if both are rounded to 0, the result is wrong. So it tries out other things and finds that one of the two may be 0 if the other is 0.3. 0.3 in place of 0.14 + 0.14 = 0.28, that is almost the same, since both show the same thing. The error is 0.0011, about 70 times smaller. And with the same three permitted values.</p>
<p>No rounding rule in the world would have found that, since it looks at each weight by itself. The network looks at the result. This is precisely the difference between shortening the sleeves and learning to move in the suit.</p>
{tradeoff([
    ['PTQ', 'Minutes, no training pipeline, a little data', 'May lose accuracy at low bits'],
    ['QAT', 'Best accuracy at 4 bits and below', 'Needs the training data, code and GPU time'],
    ['QAT plus distillation', 'Even better: the float model teaches the quantised one', 'More engineering']])}
<h3>What it costs, honestly</h3>
<p>You need the training data, the code of the training, and computing time. If you downloaded the model from the internet, you often have none of these. A picture model takes hours to a day, a language model with a few billion parameters several days on expensive machines.</p>
<p>This is why the order is always: first round afterwards. Measure. If it loses less than you can put up with, you are finished. Only otherwise comes the rehearsal. In practice at 8 bits it is needed in perhaps one of ten cases, at 4 bits often, and at 2 bits always.</p>
''', kw=['QAT recipe', 'fine tuning', 'learning rate', 'freeze batch norm', 'torchao', 'TensorFlow Model Optimization'])

K.lesson('lowbit', 'Very low bits', f'''
<h3>With three words</h3>
<p>Can one write a novel if one knows only the words &ldquo;yes&rdquo;, &ldquo;no&rdquo; and &ldquo;does not matter&rdquo;? With a network it nearly works. In 2024 a team at Microsoft Research trained language models whose weights can only be −1, 0 or 1.</p>
{fx('Bits for 3 levels', 'log<sub>2</sub> 3 &asymp; 1.58 bits', 'Weights in -1, 0, +1.')}
<p>Where does 1.58 come from? With 1 bit you can store 2 values and with 2 bits 4. For 3 values one needs something in between. If you pack five such weights together, there are 3⁵ = 243 combinations, and these fit into 8 bits with their 256 values. 8 ÷ 5 = 1.6 bits for each. So you get very close to the theoretical limit.</p>
<p>The most beautiful thing about it is the calculating. Times 1 means leaving it as it is. Times −1 means turning the sign round. Times 0 means leaving it out. So the chip does not have to multiply at all any more. It only adds and subtracts.</p>
<h3>The catch</h3>
<p>You cannot convert a finished model to it afterwards. If you round 0.14 to 0 and 0.6 to 1, hardly anything is left. It has to learn with it from the start. And it needs more weights for the same ability. Three words are few, so one needs more sentences. A model with 1.58 bits and 3 billion weights takes up about as much space as one with 4 bits and 1.2 billion. Which of the two is the better one has not been decided for good. It depends on which chips are built in the next few years.</p>
<p>For you this means: keep it in mind, try one out if you are curious, and for your next product take 4 or 8 bits.</p>
{see('edge-ai', 'ea-llmquant', 'LLM quantisation: GPTQ, AWQ and GGUF', 'Compression 2.1 covers the 4 bit methods used for language models without retraining.')}
''', kw=['2 bit', 'ternary', 'BitNet b1.58', '1.58 bit', 'low bit training'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Let the model practise with rounded numbers, so it is not surprised on the phone.</p>',
    '<p>fq(x) = s round(x/s), STE gradient of 1 inside the range.</p>',
    '<p>QAT fine tuning recipes, freezing batch norm, torchao and TF Model Optimization, QAT plus distillation.</p>',
    '<p>LSQ, mixed precision search, 2 bit and ternary training, quantised training of LLMs.</p>')}
{grow('Know why QAT helps.', 'Write fake quant and STE.', 'Train at very low bits.')}
{deep('why STE works', '<p>The rounded value is never more than s/2 from the float value, so the float weights and the rounded weights are close neighbours. Following the gradient of the loss with respect to the rounded weights, and applying it to the float weights, moves both in roughly the right direction. Over many steps the float weights cross rounding boundaries when it helps.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;During QAT the network is trained with 4 bits, so the training is faster.&rdquo; It is slower. The hidden weights still have 32 bits, and in addition there is the rounding in each step. The gain comes later, on the device, a billion times.</p>
''', kw=['beginner', 'expert', 'STE intuition'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the hidden weight 0.36 with a grid of 0.25. What is used? 0.25, since 0.36 is nearer to it than to 0.5. Now it is pushed up by 0.01 in every step. After how many steps does the used value jump? The border is at 0.375, so after two. And what would you see from outside in the first step? Nothing. If you can explain this to somebody, you have understood fake quantisation.</p>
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
