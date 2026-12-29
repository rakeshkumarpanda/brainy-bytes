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
<h3>A ruler with fewer lines</h3>
<p>Take a ruler with a line for every tenth of a millimetre and measure your table: 74.23 centimetres. Take another one that has a line only every half centimetre: 74.0. Is the table now wrong? For a carpenter perhaps. For the question whether it fits through the door, not at all.</p>
<p>A trained network consists of millions of numbers such as 0.73218654. Each is stored with 32 bits, which is a very fine ruler. Quantisation means taking a coarser one. 0.73218654 becomes 0.73, stored with 8 bits. You need a quarter of the space, and surprisingly often the network recognises the cat just as before.</p>
<p>Why does this work? For the same reason as with a photo that you send as a JPEG. Most of the exact detail was never seen by anybody. A network adds up thousands of products. If each is slightly wrong, one a little too large, the other a little too small, the mistakes largely cancel each other out. And in the end it is only a matter of whether &ldquo;cat&rdquo; is larger than &ldquo;dog&rdquo;, not of whether it is 7.31 or 7.29.</p>
{wwh('Quantisation maps real numbers to a small set of integer levels, using a scale and a zero point, so weights and activations can be stored and computed with 8, 4 or fewer bits.',
     'Fewer bits means a model four to eight times smaller, less memory traffic, and integer maths that NPUs run far faster and with much less energy.',
     'Pick a range of real values, divide it into 2<sup>bits</sup> evenly spaced levels, round each number to the nearest level, and remember how to map back.')}
<h3>What bits are</h3>
<p>A bit is a switch, on or off. With 1 bit you can tell 2 things apart, with 2 bits 4, with 3 bits 8. Each additional bit doubles it. 8 bits are 256 different values, 4 bits are 16.</p>
<p>So an int8 number is simply a choice among 256 drawers. An int4 number is a choice among 16. All the weights of a layer, perhaps a million different numbers, have to be put into these few drawers. The whole art of this chapter is to divide up the drawers sensibly.</p>
{table(['Format', 'Bits', 'What it is', 'Used for'], [
    ['FP32', '32', 'Normal float: 8 exponent bits, 23 fraction bits', 'Training, reference results'],
    ['FP16', '16', 'Half float: 5 exponent bits, 10 fraction bits', 'GPU inference'],
    ['BF16', '16', 'Brain float: the FP32 range with 7 fraction bits', 'Training and inference on modern chips'],
    ['FP8 (E4M3, E5M2)', '8', 'Tiny floats, defined in 2022', 'Data centre GPUs'],
    ['INT8', '8', '256 integer levels', 'Phones, NPUs, CPUs, the edge workhorse'],
    ['INT4', '4', '16 levels', 'LLM weights on phones and laptops'],
    ['2 bit and 1.58 bit', '2 or less', '4 or 3 levels', 'Research, and models trained for it']])}
<p>Do not worry about the words exponent and fraction in the table. With floating point numbers a part of the bits says how large a number is roughly, and the rest says how exact it is. FP16 and BF16 both have 16 bits, but BF16 uses more of them for the size. So it can show very large and very tiny numbers, and it is less exact. For training this is the better mixture.</p>
<p>The line with INT8 is the one that you will work with most. On telephones, cameras and small boards it is the everyday format.</p>
''', kw=['quantisation', 'quantization', 'INT8', 'INT4', 'FP16', 'BF16', 'FP8', 'bits', 'number formats'])

K.lesson('affine', 'Scale and zero point', f'''
<h3>Dividing up the drawers</h3>
<p>You have numbers between −0.62 and 1.20, and 256 drawers with the numbers 0 to 255. How do you put one into the other?</p>
<p>First you ask how wide a drawer is. The whole range is 1.20 − (−0.62) = 1.82. With 256 drawers there are 255 steps from the first to the last. 1.82 ÷ 255 = 0.00714. This step is called scale. Everything that lies within one step ends up in the same drawer.</p>
<p>Then you ask: which drawer does zero go into? From the lower end to zero it is 0.62 ÷ 0.00714 = 86.9, rounded 87. This number is called the zero point. The drawer 87 means zero.</p>
{fx('Scale and zero point from a range', 's = ' + frac('max - min', 'q<sub>max</sub> - q<sub>min</sub>') + ' , z = q<sub>min</sub> - round( ' + frac('min', 's') + ' )', 'For uint8, q<sub>min</sub> = 0 and q<sub>max</sub> = 255.')}
<p>Why all this trouble with zero? Because zero occurs more often than any other number in a network. The edge of a picture is filled up with zeros, and one of the most common activations turns everything negative into zero. If zero were shown as 0.003, then millions of tiny mistakes would add up, all in the same direction. So zero gets a drawer that it fits into exactly.</p>
{fx('Quantise', 'q = clamp( round( ' + frac('x', 's') + ' ) + z, q<sub>min</sub>, q<sub>max</sub> )', 'Divide, round, shift, clip.', key=True)}
{fx('Dequantise', 'x&#770; = s &middot; ( q - z )', 'x hat is the value the model really uses.', key=True)}
<p>These two formulas are the way there and the way back. There: divide, round, shift, and cut off at the edge if necessary. Back: shift, multiply. Let us do it for 0.31. 0.31 ÷ 0.007137 = 43.4, rounded 43, plus 87 is 130. Back: (130 − 87) × 0.007137 = 0.3069. We started with 0.31. The error is 0.0031. The value with the little hat on it, x&#770;, is what the network really calculates with from now on.</p>
{run('affine')}
<p>The program does this for six numbers. In the row &ldquo;integers&rdquo; you find the 130. In the last row it says that the largest error is 0.0031 and that half a step is 0.0036. This is always so. When rounding, one goes to the nearest line, and that is never further away than half a step.</p>
{viz('eaquant')}
<p>The animation takes only 4 bits, so 16 drawers. Now you can see it with the naked eye. The range is from −1.8 to 2.9, the step is 0.3133, the zero point 6. From 0.35 comes drawer 7, and back again it is 0.313. From −1.8 comes −1.88. Change the list of values yourself. Put in a single 50 and watch: the step becomes huge, and all the small numbers fall into the same two drawers. This one large number has pushed all the others aside. Keep this in mind, since the next chapter is mostly about that.</p>
<p>Then take 8 bits, and the errors disappear almost completely. After that symmetric with 3 bits, which leads to the next lesson.</p>
''', kw=['affine quantisation', 'asymmetric', 'scale', 'zero point', 'quantise', 'dequantise', 'rounding error', 'clamp'])

K.lesson('symmetric', 'Symmetric quantisation and how error grows', f'''
<h3>When zero is in the middle</h3>
<p>The weights of a trained network usually lie in the form of a hill around zero, about as many on the left as on the right. For such numbers you can make it easier for yourself. Zero simply gets the drawer 0, and to both sides there are 127.</p>
{fx('Symmetric int8', 's = ' + frac('max |x|', '127') + ' , z = 0 , q = clamp( round(x / s), -127, 127 )', 'Uses 255 of the 256 levels so the range is balanced.')}
<p>So no more shifting. The step is the largest number without its sign, divided by 127. If the largest weight is 0.9, then 0.9 ÷ 127 = 0.0071.</p>
<p>Why does one like it so much? Because the shifting costs something. If you multiply (q₁ − z₁) by (q₂ − z₂), you get four parts, and with billions of multiplications one notices that. If z is 0, only one part remains. This is why weights are nearly always stored symmetrically.</p>
<p>For activations it often does not fit. After ReLU there are no negative numbers. Symmetrically, half of the drawers would remain empty for ever. That is as if you had a wardrobe and never opened the left door. So the usual mixture is: weights symmetric, activations with a zero point.</p>
{gotcha('Letting one huge value set the scale. A single outlier weight of 3.0 among weights near 0.05 makes the step so big that almost every normal weight rounds to zero. The next chapter shows how calibration and per channel scales fix this.')}
<h3>What a bit is worth</h3>
<p>Each bit less means half as many drawers and twice as wide a step. How bad is this? There is a measure for it from sound technology, the ratio of signal to noise in decibels. Music from an old cassette hisses, and from a CD it does not. The higher the number, the less hissing.</p>
{fx('Signal to quantisation noise', 'SQNR &asymp; 6.02 &middot; b + 1.76 dB', 'For a full scale uniform signal. Each extra bit adds about 6 dB.')}
{run('sym')}
<p>Here is a rule of thumb: each bit is worth about 6 decibels. Check it with the output. From 8 to 6 bits it falls from 40.8 to 28.7, that is 12 for two bits. From 6 to 4 another 13. From 4 to 2 almost 15. At 2 bits it is only 0.8, and that means the noise is as loud as the music.</p>
<p>Why are the values lower than the formula says? For 8 bits it gives 6.02 × 8 + 1.76 = 49.9 and not 40.8. The formula applies to numbers that are evenly spread over the entire range. Weights lie mostly near zero, and only a few are far out. So the outer drawers are nearly empty, and the inner ones are crowded. This wastes about 9 decibels. And from this comes the idea of later methods: give each small group of weights a step of its own, so that none of the drawers stay empty.</p>
''', kw=['symmetric quantisation', 'signed int8', 'SQNR', 'decibels', 'outlier', 'step size'])

K.lesson('integer', 'Integer only inference', f'''
<h3>Where the speed comes from</h3>
<p>So far we have saved space. The real gain comes when the chip calculates with the small numbers too. Multiplying two whole numbers up to 127 is something that a child can do. Multiplying 0.73218654 by 1.4471203 is a different matter. For the chip it is the same.</p>
{table(['Operation (45 nm chip, Horowitz 2014)', 'Energy'], [
    ['8 bit integer add', '0.03 pJ'], ['32 bit float add', '0.9 pJ'], ['8 bit integer multiply', '0.2 pJ'], ['32 bit float multiply', '3.7 pJ'],
    ['Reading 32 bits from DRAM', 'about 640 pJ']])}
<p>The unit is a picojoule, a tiny amount of energy. Divide: a normal multiplication costs 3.7, one with int8 0.2. That is 18 times less. With adding it is 30 times. And now look at the last line. Fetching 32 bits from the main memory costs 640. That is as much as 3,200 small multiplications. So calculating is almost free, and carrying is expensive.</p>
{note('Reading from main memory costs far more energy than any arithmetic. Quantisation saves energy mostly by moving fewer bytes.', 'tip')}
<p>This also explains why quantisation saves twice. The numbers are a quarter of the size, so you carry only a quarter. And what has been carried can be calculated more cheaply.</p>
<h3>A whole layer in whole numbers</h3>
<p>How does one multiply with drawers instead of numbers? Suppose that an input is 0.5 with a step of 0.01, so drawer 50. A weight is −0.3 with a step of 0.005, so drawer −60. 50 × (−60) = −3,000. In order to know what that means, you multiply it by both steps: −3,000 × 0.01 × 0.005 = −0.15. And 0.5 × (−0.3) is also −0.15.</p>
{fx('Integer matrix multiply', 'y &asymp; s<sub>x</sub> s<sub>w</sub> &middot; &Sigma; q<sub>x</sub> q<sub>w</sub>', 'int8 times int8 summed in int32, then one rescale.', key=True)}
<p>The clever part is that the two steps are the same for all the products of a layer. So you add up all the whole numbers first and multiply by the steps once at the end. Thousands of cheap calculations and a single expensive one.</p>
<p>While adding up, the sum becomes larger than 127, of course. So it gets a larger vessel with 32 bits, the accumulator. This is roomy: 127 × 127 = 16,129 is the largest single product, and more than 130,000 of these fit in before it overflows.</p>
{run('intmm')}
<p>The program does it with 16 inputs and 4 outputs. −0.0516 becomes −0.0492, 0.4072 becomes 0.4049. The differences are about 0.003. The order of the four outputs is the same. So a network that wants to choose the largest would decide in the same way in both cases.</p>
''', kw=['integer arithmetic', 'int32 accumulator', 'requantisation', 'fixed point', 'energy per operation', 'Horowitz'])

K.lesson('where', 'What gets quantised, and where', f'''
<h3>Two kinds of numbers</h3>
<p>In a network there are two kinds of numbers, and they have to be treated differently.</p>
<p>The weights are like the furniture in a flat. They have been standing there since the training and do not move. You can measure each one in peace, once, and never again.</p>
<p>The activations are like the visitors. With every picture different ones come. You do not know in advance how large they will be. Either you look at each group at the door, that takes time each time. Or you observe for a few days who usually comes, and from then on assume that it will go on like that.</p>
{table(['Scheme', 'Weights', 'Activations', 'Main win'], [
    ['Weight only (W8A16, W4A16)', 'int8 or int4', 'float16', 'Size and memory traffic, ideal for LLM decoding'],
    ['Dynamic (W8A8 dynamic)', 'int8, offline', 'int8, range measured per input at run time', 'Easy, no calibration data, good for CPUs'],
    ['Static (W8A8 static)', 'int8, offline', 'int8, range fixed from calibration data', 'Fastest, what NPUs want'],
    ['Quantisation aware training', 'int8 or lower', 'int8 or lower', 'Best accuracy at low bits']])}
<p>These are the rows of the table. Weight only: you compress only the furniture. That is enough for language models, since with them the problem is carrying the weights. Dynamic: the furniture in advance, the visitors are measured each time. This is convenient and needs no examples. Static: everything is fixed in advance. It is the fastest, and most NPUs accept nothing else. It needs examples beforehand, which is called calibration. And the last one, training with quantisation in mind, brings the best quality and the most work. It has the chapter after next to itself.</p>
<h3>Which one for me</h3>
<p>A short guide. A language model on a telephone or laptop: weights only, 4 bits. A small text model on an ordinary processor: dynamic, 8 bits. That is one line of code. A picture model for the NPU of a telephone: static, 8 bits. If static loses too much accuracy: training with it in mind.</p>
<p>Begin with the simplest one that your device accepts, and measure. In most cases you are finished on the first afternoon.</p>
<h3>What you see in the file</h3>
<p>If you open a quantised model in Netron, there are small boxes between the layers called QuantizeLinear and DequantizeLinear. In each of them there are two numbers, the scale and the zero point. Now you can read them. Click on one, and see the scale 0.0235 and the zero point 128. The range is then (0 − 128) × 0.0235 = −3.0 to (255 − 128) × 0.0235 = 2.98. So this layer expects numbers between about −3 and 3. You have looked into the inside of a model and understood what stands there.</p>
{see('cuda', 'number-formats', 'Low precision numbers and quantisation', 'The GPU Programming subject shows how FP16, BF16 and FP8 are laid out in bits and used on GPUs.')}
''', kw=['weights', 'activations', 'weight only', 'W8A8', 'dynamic quantisation', 'static quantisation', 'QuantizeLinear', 'DequantizeLinear'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Store numbers with fewer marks on the ruler. The model gets four times smaller and faster, and stays almost as good.</p>',
    '<p>q = round(x/s) + z, x&#770; = s(q - z), symmetric versus affine, error at most s/2.</p>',
    '<p>Weight only versus W8A8, dynamic versus static, int32 accumulators, QDQ nodes in ONNX.</p>',
    '<p>Requantisation with fixed point multipliers, new formats such as FP8, MXFP4 and NF4, kernel design.</p>')}
{grow('Know what fewer bits means.', 'Quantise by hand.', 'Design formats and kernels.')}
{deep('why rounding error behaves like noise', '<p>If values fall anywhere inside a step, the rounding error is spread evenly between -s/2 and s/2. Its average square is s<sup>2</sup>/12. Many small independent errors in a layer add up like random noise, and networks trained with noise, dropout and augmentation are naturally robust to it. That is the deep reason 8 bit quantisation usually costs so little accuracy.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;With 8 bits it has only a quarter of the accuracy.&rdquo; The accuracy of a single number becomes coarser. What the network can do hardly changes. In most picture models it falls by less than one percentage point. You do not count worse if you round off the prices when shopping, and you still know which basket is dearer.</p>
''', kw=['beginner', 'expert', 'noise model', 'MXFP4', 'NF4'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the numbers −1, 0, 0.4 and 2 and put them into 3 bits, so drawers 0 to 7. Calculate the step (3 ÷ 7 = 0.4286) and the zero point (2). Then the four drawers: 0, 2, 3, 7. And back: −0.857, 0, 0.429, 2.143. Check it in the animation. If it is right, then you can now do by hand what a compiler for NPUs does.</p>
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
