# Compression 1.1: quantisation from first principles. Checked against Jacob et al., "Quantization and Training of
# Neural Networks for Efficient Integer-Arithmetic-Only Inference" (Google, CVPR 2018), Krishnamoorthi, "Quantizing
# deep convolutional networks for efficient inference: A whitepaper" (2018), Nagel et al., "A White Paper on Neural
# Network Quantization" (Qualcomm, 2021), Gholami et al., "A Survey of Quantization Methods for Efficient Neural Network
# Inference" (2021), the IEEE 754 formats, Google's bfloat16 description, Micikevicius et al., "FP8 Formats for Deep
# Learning" (2022, E4M3 and E5M2), Horowitz, "Computing's energy problem" (ISSCC 2014, energy per operation at 45 nm),
# and the ONNX QuantizeLinear and DequantizeLinear operator specs.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-quant')
K = Kit()

K.code('affine', r'''
# Affine (asymmetric) quantisation of a few weights to unsigned 8 bit integers, and back
import numpy as np

x = np.array([-0.62, -0.10, 0.0, 0.31, 0.75, 1.20], dtype=np.float32)
qmin, qmax = 0, 255
lo, hi = min(x.min(), 0.0), max(x.max(), 0.0)          # the range must contain 0 so that 0 is exact
scale = (hi - lo) / (qmax - qmin)
zero_point = int(round(qmin - lo / scale))

q = np.clip(np.round(x / scale) + zero_point, qmin, qmax).astype(np.uint8)
back = scale * (q.astype(np.float32) - zero_point)
print("scale", round(float(scale), 6), " zero point", zero_point)
print("integers:", q)
print("back    :", np.round(back, 4))
print("error   :", np.round(back - x, 4), " largest", round(float(np.abs(back - x).max()), 4), "<= scale/2 =", round(float(scale / 2), 4))
''')

K.code('sym', r'''
# Symmetric quantisation to signed int8: zero point is 0, the scale comes from the largest absolute value
import numpy as np

rng = np.random.default_rng(0)
w = rng.normal(0, 0.05, size=1000).astype(np.float32)
for bits in (8, 6, 4, 2):
    qmax = 2 ** (bits - 1) - 1
    s = np.abs(w).max() / qmax
    wq = np.clip(np.round(w / s), -qmax, qmax) * s
    err = w - wq
    sqnr = 10 * np.log10((w ** 2).mean() / (err ** 2).mean())
    print(f"{bits} bits: {2 * qmax + 1:3d} levels, mean abs error {np.abs(err).mean():.5f}, SQNR {sqnr:5.1f} dB")
''')

K.code('intmm', r'''
# Integer only inference: multiply int8 numbers, add in int32, then rescale once
import numpy as np

rng = np.random.default_rng(1)
x = rng.uniform(-1, 1, size=(1, 16)).astype(np.float32)
W = rng.uniform(-0.5, 0.5, size=(16, 4)).astype(np.float32)

sx, sw = np.abs(x).max() / 127, np.abs(W).max() / 127
xq = np.round(x / sx).astype(np.int8)
Wq = np.round(W / sw).astype(np.int8)
acc = xq.astype(np.int32) @ Wq.astype(np.int32)        # what the NPU does: int8 times int8, summed in int32
y_int = acc * (sx * sw)                                 # one rescale at the end
print("float result:", np.round(x @ W, 4))
print("int8 result: ", np.round(y_int, 4))
print("largest int32 sum:", int(np.abs(acc).max()), "(fits easily in 32 bits)")
''')

K.lesson('what', 'What quantisation is', f'''
{talk('A trained model stores its weights as 32 bit floating point numbers, each taking four bytes. Quantisation means storing and computing with fewer bits, most often 8 bit integers, sometimes 4 bits or less. It is like a ruler with fewer marks: you can still measure, just less finely. A photo saved as a JPEG works the same way: most of the detail you cannot see is thrown away, and the file is ten times smaller. For neural networks the surprise is how little is lost. Most models keep almost all their accuracy at 8 bits, and many language models work well at 4 bits.')}
{wwh('Quantisation maps real numbers to a small set of integer levels, using a scale and a zero point, so weights and activations can be stored and computed with 8, 4 or fewer bits.',
     'Fewer bits means a model four to eight times smaller, less memory traffic, and integer maths that NPUs run far faster and with much less energy.',
     'Pick a range of real values, divide it into 2<sup>bits</sup> evenly spaced levels, round each number to the nearest level, and remember how to map back.')}
{table(['Format', 'Bits', 'What it is', 'Used for'], [
    ['FP32', '32', 'Normal float: 8 exponent bits, 23 fraction bits', 'Training, reference results'],
    ['FP16', '16', 'Half float: 5 exponent bits, 10 fraction bits', 'GPU inference'],
    ['BF16', '16', 'Brain float: the FP32 range with 7 fraction bits', 'Training and inference on modern chips'],
    ['FP8 (E4M3, E5M2)', '8', 'Tiny floats, defined in 2022', 'Data centre GPUs'],
    ['INT8', '8', '256 integer levels', 'Phones, NPUs, CPUs, the edge workhorse'],
    ['INT4', '4', '16 levels', 'LLM weights on phones and laptops'],
    ['2 bit and 1.58 bit', '2 or less', '4 or 3 levels', 'Research, and models trained for it']])}
''', kw=['quantisation', 'quantization', 'INT8', 'INT4', 'FP16', 'BF16', 'FP8', 'bits', 'number formats'])

K.lesson('affine', 'Scale and zero point', f'''
{talk('The most common recipe is called affine, or asymmetric, quantisation. You choose the smallest and largest value you want to cover. The scale is the size of one step: the range divided by the number of steps. The zero point is the integer that stands for the real value zero, so that zero, which appears everywhere in networks because of padding and ReLU, is stored exactly. To quantise, divide by the scale, round, add the zero point, and clip to the allowed integers. To dequantise, subtract the zero point and multiply by the scale. The rounding error is never more than half a step.')}
{fx('Quantise', 'q = clamp( round( ' + frac('x', 's') + ' ) + z, q<sub>min</sub>, q<sub>max</sub> )', 'Divide, round, shift, clip.', key=True)}
{fx('Dequantise', 'x&#770; = s &middot; ( q - z )', 'x hat is the value the model really uses.', key=True)}
{fx('Scale and zero point from a range', 's = ' + frac('max - min', 'q<sub>max</sub> - q<sub>min</sub>') + ' , z = q<sub>min</sub> - round( ' + frac('min', 's') + ' )', 'For uint8, q<sub>min</sub> = 0 and q<sub>max</sub> = 255.')}
{viz('eaquant')}
{run('affine')}
''', kw=['affine quantisation', 'asymmetric', 'scale', 'zero point', 'quantise', 'dequantise', 'rounding error', 'clamp'])

K.lesson('symmetric', 'Symmetric quantisation and how error grows', f'''
{talk('Weights of a trained network are usually spread evenly around zero. So for weights we often use symmetric quantisation: the zero point is simply zero, and the scale is the largest absolute value divided by 127 for int8. This makes the integer maths simpler and faster. Each bit you remove halves the number of levels and doubles the step size. A handy rule says each bit is worth about 6 decibels of signal to noise ratio. Going from 8 to 4 bits costs about 24 decibels, which is why 4 bit models need extra tricks, coming in the LLM chapter.')}
{fx('Symmetric int8', 's = ' + frac('max |x|', '127') + ' , z = 0 , q = clamp( round(x / s), -127, 127 )', 'Uses 255 of the 256 levels so the range is balanced.')}
{fx('Signal to quantisation noise', 'SQNR &asymp; 6.02 &middot; b + 1.76 dB', 'For a full scale uniform signal. Each extra bit adds about 6 dB.')}
{run('sym')}
{gotcha('Letting one huge value set the scale. A single outlier weight of 3.0 among weights near 0.05 makes the step so big that almost every normal weight rounds to zero. The next chapter shows how calibration and per channel scales fix this.')}
''', kw=['symmetric quantisation', 'signed int8', 'SQNR', 'decibels', 'outlier', 'step size'])

K.lesson('integer', 'Integer only inference', f'''
{talk('Smaller files are nice, but the real speed comes from doing the maths in integers. In 2018 Benoit Jacob and colleagues at Google showed how a whole network can run with integer arithmetic only. Two int8 numbers are multiplied, the products are added in a 32 bit integer, called the accumulator, and only at the end is the sum rescaled to the next layer’s scale with one fixed point multiply. A study by Mark Horowitz in 2014 estimated that an 8 bit integer add uses about thirty times less energy than a 32 bit float add, and an 8 bit multiply about eighteen times less than a 32 bit float multiply. That is why NPUs are built around int8.')}
{fx('Integer matrix multiply', 'y &asymp; s<sub>x</sub> s<sub>w</sub> &middot; &Sigma; q<sub>x</sub> q<sub>w</sub>', 'int8 times int8 summed in int32, then one rescale.', key=True)}
{run('intmm')}
{table(['Operation (45 nm chip, Horowitz 2014)', 'Energy'], [
    ['8 bit integer add', '0.03 pJ'], ['32 bit float add', '0.9 pJ'], ['8 bit integer multiply', '0.2 pJ'], ['32 bit float multiply', '3.7 pJ'],
    ['Reading 32 bits from DRAM', 'about 640 pJ']])}
{note('Reading from main memory costs far more energy than any arithmetic. Quantisation saves energy mostly by moving fewer bytes.', 'tip')}
''', kw=['integer arithmetic', 'int32 accumulator', 'requantisation', 'fixed point', 'energy per operation', 'Horowitz'])

K.lesson('where', 'What gets quantised, and where', f'''
{talk('A model has two kinds of numbers. Weights are fixed after training, so you can study them and quantise them once, offline. Activations are the numbers flowing between layers. They change with every input, so their range must be estimated in advance with sample data, or measured on the fly. Weight only quantisation shrinks the file and memory, which is what language models on phones need most. Quantising both weights and activations, written W8A8, also lets the NPU use integer maths. In ONNX models you will see QuantizeLinear and DequantizeLinear nodes, which carry exactly the scale and zero point from this chapter.')}
{table(['Scheme', 'Weights', 'Activations', 'Main win'], [
    ['Weight only (W8A16, W4A16)', 'int8 or int4', 'float16', 'Size and memory traffic, ideal for LLM decoding'],
    ['Dynamic (W8A8 dynamic)', 'int8, offline', 'int8, range measured per input at run time', 'Easy, no calibration data, good for CPUs'],
    ['Static (W8A8 static)', 'int8, offline', 'int8, range fixed from calibration data', 'Fastest, what NPUs want'],
    ['Quantisation aware training', 'int8 or lower', 'int8 or lower', 'Best accuracy at low bits']])}
{see('cuda', 'number-formats', 'Low precision numbers and quantisation', 'The GPU Programming subject shows how FP16, BF16 and FP8 are laid out in bits and used on GPUs.')}
''', kw=['weights', 'activations', 'weight only', 'W8A8', 'dynamic quantisation', 'static quantisation', 'QuantizeLinear', 'DequantizeLinear'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows quantisation means fewer bits per number and a smaller model. A student quantises numbers by hand with a scale and zero point. A professional chooses schemes per layer and measures accuracy. An expert designs number formats and kernels.')}
{ladder(
    '<p>Store numbers with fewer marks on the ruler. The model gets four times smaller and faster, and stays almost as good.</p>',
    '<p>q = round(x/s) + z, x&#770; = s(q - z), symmetric versus affine, error at most s/2.</p>',
    '<p>Weight only versus W8A8, dynamic versus static, int32 accumulators, QDQ nodes in ONNX.</p>',
    '<p>Requantisation with fixed point multipliers, new formats such as FP8, MXFP4 and NF4, kernel design.</p>')}
{grow('Know what fewer bits means.', 'Quantise by hand.', 'Design formats and kernels.')}
{deep('why rounding error behaves like noise', '<p>If values fall anywhere inside a step, the rounding error is spread evenly between -s/2 and s/2. Its average square is s<sup>2</sup>/12. Many small independent errors in a layer add up like random noise, and networks trained with noise, dropout and augmentation are naturally robust to it. That is the deep reason 8 bit quantisation usually costs so little accuracy.</p>')}
''', kw=['beginner', 'expert', 'noise model', 'MXFP4', 'NF4'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Quantisation</b>: store and compute with fewer bits. INT8 is the edge workhorse, INT4 for LLM weights.',
    '<b>Affine</b>: q = clamp(round(x/s) + z), x&#770; = s(q - z), s = (max - min)/(q<sub>max</sub> - q<sub>min</sub>).',
    '<b>Symmetric</b>: z = 0, s = max|x|/127. Each bit is about 6 dB of SQNR. Error is at most s/2.',
    '<b>Integer only</b>: int8 multiplies, int32 accumulators, one rescale. Far less energy (Jacob 2018, Horowitz 2014).',
    '<b>Schemes</b>: weight only, dynamic and static W8A8, QAT. ONNX uses QuantizeLinear and DequantizeLinear.'],
    'Compression 1.2: post training quantisation and calibration.')}
{files('Two tasks: quantise and dequantise with a scale and zero point, and find the scale for a range.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Quantisation means', ['Adding more layers', 'Storing and computing with fewer bits per number', 'Training longer', 'Buying memory'], 1, 'Fewer bits.', 'Usually 8 or 4.')
K.quiz('e', 'From float32 to int8 the weights get about', ['2 times smaller', '4 times smaller', '32 times smaller', 'bigger'], 1, '32 to 8 bits.', 'Four bytes become one.')
K.quiz('e', 'The zero point is', ['Always 128', 'The integer that stands for the real value 0', 'The largest value', 'The scale'], 1, 'Exact zero.', 'Padding and ReLU need an exact zero.')
K.quiz('m', 'The largest rounding error of a value inside the range is', ['s', 's/2', '2s', 'zero'], 1, 'Half a step.', 'Round to the nearest level.')
K.quiz('m', 'Symmetric int8 quantisation sets', ['z = 128', 'z = 0 and s = max|x|/127', 's = 1', 'no scale'], 1, 'Centred.', 'Common for weights.')
K.quiz('m', 'Integer matrix multiply adds the int8 products in', ['int4', 'int8', 'int32', 'float64'], 2, 'Accumulator.', 'Then one rescale.')
K.quiz('m', 'Weight only quantisation mainly saves', ['Training time', 'Memory and memory traffic', 'Screen power', 'Network use'], 1, 'Bytes.', 'Ideal for LLM decoding.')
K.quiz('h', 'Going from 8 to 4 bits lowers SQNR by about', ['6 dB', '24 dB', '0 dB', '100 dB'], 1, '6 dB per bit.', '4 bits fewer.')
K.quiz('h', 'Static W8A8 needs calibration data because', ['Weights change', 'Activation ranges must be estimated before running', 'The file is bigger', 'It trains the model'], 1, 'Activations vary per input.', 'Dynamic measures them at run time.')
K.quiz('h', 'Most energy saving from int8 comes from', ['Prettier code', 'Moving fewer bytes and cheaper integer operations', 'More layers', 'A bigger battery'], 1, 'Data movement.', 'DRAM reads dominate.')
K.quiz('x', 'Interview: after int8 quantisation one layer’s outputs are all near zero. Likely cause?', ['A broken GPU', 'An outlier set a huge scale so normal values round to zero. Inspect the range, use per channel scales or clip the range with calibration', 'Too many bits', 'Wrong file name'], 1, 'Outlier and scale.', 'Check min and max per channel.')

K.calc('e', 'Range -1 to 1 into uint8 (0 to 255). What is the scale? (4 decimals)', '0.0078', 'Range over 255.', ['max - min = 2.', 'q<sub>max</sub> - q<sub>min</sub> = 255.', eq('2 / 255 &asymp; 0.0078')], check=0.007843, tol=0.0001)
K.calc('e', 'Symmetric int8, largest weight 0.635. What is the scale?', '0.005', 'max over 127.', ['127 levels on each side.', '0.635 / 127.', eq('= 0.005')], check=0.005)
K.calc('m', 'With s = 0.005 and z = 0, which integer stores x = 0.123?', '25', 'Round x / s.', ['0.123 / 0.005 = 24.6.', 'Round to the nearest integer.', eq('25')], check=25)
K.calc('m', 'Dequantise q = 25 with s = 0.005, z = 0. What value comes back?', '0.125', 's times q.', ['x&#770; = s (q - z).', '0.005 &times; 25.', eq('= 0.125')], check=0.125)
K.calc('h', 'Range 0 to 6 (ReLU6) into uint8. Scale s and zero point z? Give z.', '0', 'min is 0.', ['s = 6 / 255 &asymp; 0.0235.', 'z = 0 - round(0 / s).', eq('z = 0')], check=0)
K.calc('h', 'SQNR rule: what is it at 8 bits, in dB? (1 decimal)', '49.9', '6.02 b + 1.76.', ['6.02 &times; 8 = 48.16.', 'Add 1.76.', eq('&asymp; 49.9 dB')], check=49.92, tol=0.05)

K.assign('qdq', 'e', 'Quantise and dequantise',
         '<p>Write <code>qdq(x, s, z, qmin, qmax)</code> that quantises the number x with q = clamp(round(x / s) + z, qmin, qmax) and returns [q, x&#770;] with x&#770; = s(q - z) rounded to 4 decimals. Use Python round.</p>',
         '''
def qdq(x, s, z, qmin, qmax):
    # your code here
    pass
''', [('qdq(0.123, 0.005, 0, -127, 127)', [25, 0.125]), ('qdq(10.0, 0.005, 0, -127, 127)', [127, 0.635]), ('qdq(-0.5, 0.01, 128, 0, 255)', [78, -0.5])],
         '''
def qdq(x, s, z, qmin, qmax):
    q = max(qmin, min(qmax, round(x / s) + z))
    return [q, round(s * (q - z), 4)]
''', 'Round, shift, clip, then map back.', '<p>The clip shows why a range that is too small loses large values.</p>')
K.assign('params', 'm', 'Scale and zero point from a range',
         '<p>Write <code>qparams(lo, hi, qmin, qmax)</code>. First widen the range to include 0 (lo = min(lo, 0), hi = max(hi, 0)). Return [s, z] with s = (hi - lo)/(qmax - qmin) rounded to 6 decimals and z = qmin - round(lo / s) using the unrounded s.</p>',
         '''
def qparams(lo, hi, qmin, qmax):
    # your code here
    pass
''', [('qparams(-1.0, 1.0, 0, 255)', [0.007843, 128]), ('qparams(0.0, 6.0, 0, 255)', [0.023529, 0]), ('qparams(0.5, 2.0, 0, 255)', [0.007843, 0])],
         '''
def qparams(lo, hi, qmin, qmax):
    lo, hi = min(lo, 0.0), max(hi, 0.0)
    s = (hi - lo) / (qmax - qmin)
    z = qmin - round(lo / s)
    return [round(s, 6), z]
''', 'Include zero in the range first.', '<p>A range of 0.5 to 2 still starts at 0, so 0 stays exact.</p>')

K.must('What', 'Map real numbers to 2<sup>b</sup> integer levels with a scale s and zero point z. INT8 is standard at the edge, INT4 for LLM weights.')
K.must('Affine', 'q = clamp(round(x/s) + z, q<sub>min</sub>, q<sub>max</sub>), x&#770; = s(q - z), s = (max - min)/(q<sub>max</sub> - q<sub>min</sub>), error at most s/2.')
K.must('Symmetric', 'z = 0, s = max|x|/127 for int8. SQNR about 6.02b + 1.76 dB, so each bit is about 6 dB.')
K.must('Integer only', 'int8 times int8 into int32 accumulators, one rescale (Jacob et al. 2018). Energy savings come mostly from moving fewer bytes.')
K.must('Schemes', 'Weight only (W4A16), dynamic W8A8, static W8A8 with calibration, QAT. ONNX QuantizeLinear and DequantizeLinear.')

T = K.topic(
    slug='ea-quant', topic='ea-quant', step=(1, 'Quantisation', 'ea-c1', 'Fewer bits per number: the maths, calibration and training for low bits.', 'Compression'),
    title='Quantisation from first principles: scale, zero point and integer maths', short='Quantisation basics', badge='1.1', minutes=55,
    lead='What quantisation is and the number formats from FP32 to INT4, affine and symmetric quantisation with scale and zero point, how error grows as bits fall, integer only inference with int32 accumulators, and which numbers get quantised where.',
    desc='quantisation, quantization, INT8, INT4, FP16, BF16, FP8, scale, zero point, affine, symmetric, rounding error, SQNR, integer only inference, int32 accumulator, weight only, W8A8, dynamic, static, QuantizeLinear',
    summary='Number formats, scale and zero point, error and integer only inference.',
    keywords=['quantisation', 'INT8', 'scale and zero point', 'integer inference'],
    recap='<p>Quantisation rounds every number onto a small evenly spaced grid set by a scale and a zero point. Rounding error is at most half a step, and int8 maths saves size, time and energy.</p>',
    added='2026-12-07')
