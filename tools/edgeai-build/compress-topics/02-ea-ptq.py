# Compression 1.2: post training quantisation and calibration. Checked against Krishnamoorthi's quantisation
# whitepaper (2018: per channel weight scales, calibration, batch norm folding), Nagel et al., "Data-Free Quantization
# Through Weight Equalization and Bias Correction" (ICCV 2019), Nagel et al., AdaRound (ICML 2020), Migacz, "8-bit
# Inference with TensorRT" (GTC 2017, entropy calibration), Wu et al., "Integer Quantization for Deep Learning Inference"
# (NVIDIA, 2020: max, percentile 99.99 to 99.999, MSE and entropy calibration), the ONNX Runtime quantization guide
# (quantize_dynamic, quantize_static, CalibrationDataReader, MinMax, Entropy and Percentile methods, per_channel), and
# the LiteRT post training quantization guide (representative_dataset).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-ptq')
K = Kit()

K.code('clip', r'''
# Calibration: which range should the activations get? Compare min max with percentile clipping
import numpy as np

rng = np.random.default_rng(0)
acts = np.abs(rng.normal(0, 1, 20000))          # ReLU style activations seen on calibration data
acts[:5] = [14.0, 11.0, 9.5, 9.0, 8.7]          # a few rare spikes

def mse_for(hi, bits=8):
    s = hi / (2 ** bits - 1)
    q = np.clip(np.round(acts / s), 0, 2 ** bits - 1) * s
    return float(((acts - q) ** 2).mean())

for name, hi in [("min max", acts.max()), ("99.99 percentile", np.percentile(acts, 99.99)),
                 ("99.9 percentile", np.percentile(acts, 99.9))]:
    print(f"{name:18s} range 0 to {hi:6.2f}   mean squared error {mse_for(hi):.2e}")
''')

K.code('perchan', r'''
# Per tensor versus per channel scales for a weight matrix whose output channels have very different sizes
import numpy as np

rng = np.random.default_rng(1)
W = rng.normal(0, 1, size=(4, 64)) * np.array([[0.02], [0.05], [0.5], [2.0]])   # 4 output channels

def quant(w, s):
    return np.clip(np.round(w / s), -127, 127) * s

s_tensor = np.abs(W).max() / 127
e_tensor = np.abs(W - quant(W, s_tensor)).mean(axis=1)
s_chan = np.abs(W).max(axis=1, keepdims=True) / 127
e_chan = np.abs(W - quant(W, s_chan)).mean(axis=1)
for c in range(4):
    print(f"channel {c}: size {np.abs(W[c]).mean():.3f}   per tensor error {e_tensor[c]:.5f}   per channel error {e_chan[c]:.5f}")
''')

K.code('bnfold', r'''
# Fold batch normalisation into the convolution weights before quantising
import numpy as np

w, b = np.array([0.8, -0.3, 0.5]), 0.1                 # one output channel of a tiny layer
gamma, beta, mean, var, eps = 1.5, 0.2, 0.4, 0.09, 1e-5
x = np.array([1.0, 2.0, -1.0])

y_two_steps = gamma * ((w @ x + b) - mean) / np.sqrt(var + eps) + beta
k = gamma / np.sqrt(var + eps)
w_fold, b_fold = w * k, (b - mean) * k + beta
print("conv then batch norm:", round(float(y_two_steps), 5))
print("one folded layer:    ", round(float(w_fold @ x + b_fold), 5))
''')

K.code('ortptq', r'''
# Real post training quantisation with ONNX Runtime: dynamic and static, then compare size and accuracy
import os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.quantization import quantize_dynamic, quantize_static, QuantType, CalibrationDataReader, QuantFormat

rng = np.random.default_rng(0)
X = rng.normal(size=(2000, 32)).astype(np.float32)
W1 = rng.normal(0, 0.3, size=(32, 64)).astype(np.float32); W2 = rng.normal(0, 0.3, size=(64, 4)).astype(np.float32)
y = (np.maximum(X @ W1, 0) @ W2).argmax(1)              # the float model's own answers are the labels
g = helper.make_graph([helper.make_node("MatMul", ["x", "W1"], ["h"]), helper.make_node("Relu", ["h"], ["r"]),
                       helper.make_node("MatMul", ["r", "W2"], ["out"])], "mlp",
                      [helper.make_tensor_value_info("x", TensorProto.FLOAT, ["n", 32])],
                      [helper.make_tensor_value_info("out", TensorProto.FLOAT, ["n", 4])],
                      [numpy_helper.from_array(W1, "W1"), numpy_helper.from_array(W2, "W2")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "fp32.onnx")

class Reader(CalibrationDataReader):                    # feeds a few hundred typical inputs
    def __init__(self): self.it = iter([{"x": X[i:i + 50]} for i in range(0, 300, 50)])
    def get_next(self): return next(self.it, None)

quantize_dynamic("fp32.onnx", "dyn.onnx", weight_type=QuantType.QInt8)
quantize_static("fp32.onnx", "static.onnx", Reader(), quant_format=QuantFormat.QDQ, per_channel=True)
for f in ["fp32.onnx", "dyn.onnx", "static.onnx"]:
    s = ort.InferenceSession(f, providers=["CPUExecutionProvider"])
    agree = (s.run(None, {"x": X})[0].argmax(1) == y).mean()
    print(f"{f:12s} {os.path.getsize(f):6d} bytes   agrees with float32 on {agree:.1%} of 2000 inputs")
''')

K.lesson('what', 'Post training quantisation', f'''
<h3>A suit off the peg</h3>
<p>If you buy a suit, there are two ways. You can have it made for you, which takes weeks. Or you buy it off the peg and have the sleeves shortened. This takes an hour, and with most people it fits.</p>
<p>Post training quantisation, PTQ, is the second way. The model has been trained, and it is good. You do not train it again. You take it as it is, measure it, and round its numbers. For this you need no data centre and no graphics card, only a few hundred typical examples and a cup of tea.</p>
{wwh('Post training quantisation converts a trained float model into a quantised one without retraining, using a little sample data to choose the ranges.',
     'It is fast, cheap and needs no training pipeline, so it is the default first step for every edge model.',
     'Prepare the model (fold batch norm, fuse layers), quantise weights per channel, run calibration data to choose activation ranges, then check accuracy.')}
<p>It is the first thing that every engineer tries, and usually the last as well, because it is enough. With picture and speech models at 8 bits the accuracy nearly always falls by less than one percentage point. Only if this is not the case do you go to the tailor, and that is the next chapter.</p>
{steps('The PTQ recipe', [
    '<b>Prepare</b>: fold batch normalisation into the weights and fuse Conv + ReLU pairs.',
    '<b>Weights</b>: quantise each output channel with its own scale.',
    '<b>Calibrate</b>: run a few hundred typical inputs and record activation ranges with an observer.',
    '<b>Choose ranges</b>: min max, percentile, MSE or entropy.',
    '<b>Convert</b>: write the quantised model, for example with QuantizeLinear and DequantizeLinear nodes.',
    '<b>Evaluate</b>: compare accuracy with the float model on a test set. If the drop is too big, find the layer that hurts.'])}
<p>Read the list as a route, since each of the next lessons is one of these stops. Step two is about the weights, three and four about the visitors, that is the activations. Step six is the one that people like to leave out. A quantised model always gives answers. Whether they are still good is something that you see only if you count.</p>
''', kw=['post training quantisation', 'PTQ', 'calibration', 'representative data', 'recipe'])

K.lesson('calibrate', 'Calibration: choosing activation ranges', f'''
<h3>How many chairs do I put out</h3>
<p>You are organising a lecture in the village hall every week. How many chairs? You look at the last ten evenings: 40, 45, 38, 50, 42, and once, when a famous person was there, 400. Do you now put out 400 chairs every week? Then ordinary visitors sit lost in a huge hall.</p>
<p>With activations you have exactly this question. For each layer you need a range from the smallest to the largest number. You let a few hundred typical examples run through the network and watch what comes. This is called calibration. The part of the program that watches is the observer.</p>
<p>The simplest observer remembers the smallest and the largest value. That is fair, and it has a problem: the famous person. One single outlier stretches the range, the step becomes wide, and all the ordinary numbers share a few drawers.</p>
{viz('eaptq')}
<p>The animation makes it visible. 2,000 numbers, almost all of them between −3 and 3. One is 30. With 4 bits and the full range one step is 4.29 wide. So all the numbers between −2.1 and 2.1 fall into the drawer zero. Practically the entire information of this layer has gone.</p>
<p>Now the percentile observer. It says: I look at where 99.9 per cent of the numbers lie and forget the rest. That is ±4.16. The step is 0.59, seven times finer. The 30 is cut off and becomes 4.16, which is a large mistake for this one number. But the 1,998 others have become much more accurate. In total the error is less than half: 0.41 instead of 0.92.</p>
<h3>And when is cutting off wrong</h3>
<p>Now something that many instructions keep quiet about.</p>
{run('clip')}
<p>This program does it with 8 bits, and look at the last column. The full range has the smallest error, 0.00025. With 99.99 per cent it is five times as large, with 99.9 per cent 55 times. So cutting off has made everything worse here. How does this fit together?</p>
<p>With 8 bits there are 255 steps. Even if the range goes up to 14, a step is only 14 ÷ 255 = 0.055 wide, that is fine enough for everybody. You gain hardly anything from finer steps, and the outliers that were cut off cost a lot. With 4 bits there are only 15 steps, and there every single one is precious.</p>
<p>So the rule is: the fewer bits, the more worthwhile it is to cut off. And do not choose the observer by feeling. Try out three and take the one with the best accuracy on your real task. It costs ten minutes.</p>
{table(['Observer', 'How it picks the range', 'Good for'], [
    ['Min max', 'Smallest and largest value seen', 'Weights, well behaved activations'],
    ['Percentile', 'Clips the top 0.01 to 0.001 percent', 'Activations with rare spikes'],
    ['MSE', 'Tries ranges, keeps the lowest squared error', 'A safe general choice'],
    ['Entropy (KL)', 'Keeps the histogram shape most similar', 'Classic TensorRT int8 calibration']])}
<p>The third in the table, MSE, is the one that does exactly this automatically. It tries many ranges, calculates the error for each and takes the smallest one. If you do not know what to choose, begin with it. In the animation it is the second suggestion.</p>
{gotcha('Calibrating with the wrong data. If you calibrate a night camera model with daytime photos, the ranges will be wrong at night. Calibration data must look like real inputs, and a few hundred varied samples beat thousands of similar ones.')}
<h3>Which examples to take</h3>
<p>200 to 500 examples are usually enough. It is more important that they are the right ones. If your camera will hang in a dark corridor, there must be dark pictures among them. If you calibrate only with sunny ones, the layers will never have seen how small the numbers become in the dark. Take real pictures from the real place, and not the nicest ones from the training.</p>
''', kw=['calibration', 'observer', 'min max', 'percentile', 'MSE', 'entropy calibration', 'KL', 'clipping', 'saturation'])

K.lesson('perchannel', 'Per channel scales and batch norm folding', f'''
<h3>One pair of shoes for the entire family</h3>
<p>A family buys only one size of shoe for everybody, and it has to fit the father. The baby disappears in it. Of course it would be better if each had their own size.</p>
<p>In a layer there are many channels, and they can be of very different sizes. One has weights around 0.01, another around 1.5. If the whole layer has a single step, it is determined by the largest. For the small one this step is wider than all of its numbers.</p>
{run('perchan')}
<p>Look at channel 0. Its numbers are around 0.013. With one common step the average error is 0.0097. That is almost as large as the numbers themselves. This channel says nothing sensible any more. With a step of its own the error is 0.0001, a hundred times less. With channel 3, the largest, nothing changes, since the common step was made for it anyway.</p>
<p>What does it cost? One additional number for each channel. With 256 channels these are 1,024 bytes for a layer with perhaps 600,000. So next to nothing. This is why it is the normal case for weights today. If you ever see a model with excellent accuracy before and terrible accuracy after, first ask whether this switch was set.</p>
<h3>Two steps become one</h3>
<p>In many networks there is a small step after each layer that brings the numbers to a uniform size: subtract something, divide by something. It is called batch normalisation. It is important while learning. Afterwards all these numbers are fixed.</p>
<p>And then you can do what you learned at school. If somebody says, &ldquo;Multiply by 3 and then by 2,&rdquo; you say &ldquo;times 6&rdquo;. Two steps in succession become one.</p>
{fx('Batch norm folding', 'w&#8242; = w &middot; ' + frac('&gamma;', '&radic;(&sigma;<sup>2</sup> + &epsilon;)') + ' , b&#8242; = (b - &mu;) &middot; ' + frac('&gamma;', '&radic;(&sigma;<sup>2</sup> + &epsilon;)') + ' + &beta;', 'Folded weights give the same output in one step.', key=True)}
{run('bnfold')}
<p>The program calculates it with real numbers. The weights are 0.8, −0.3, 0.5, and the input 1, 2, −1. 0.8 − 0.6 − 0.5 + 0.1 = −0.2. Then the normalisation: (−0.2 − 0.4) ÷ 0.3 × 1.5 + 0.2 = −2.8. Folded together into one layer the result is −2.79983 as well, both times to the last digit. Nothing was lost. The network has one step fewer, runs faster, and there is one place fewer at which rounding takes place.</p>
<p>You need not do that by hand, the tools do it for you. But you should know about it, since otherwise you will wonder one day where half of your layers have gone.</p>
''', kw=['per channel quantisation', 'per tensor', 'batch norm folding', 'layer fusion', 'Conv BN ReLU'])

K.lesson('tools', 'PTQ with real tools', f'''
<h3>Three lines instead of three days</h3>
{local('ortptq', 'It needs the onnx and onnxruntime packages from your lab.')}
<p>The program builds a small network, writes it as a file, and quantises it in two ways. Let us read the result.</p>
<p>The original has 9,366 bytes. The dynamic version has 3,445, so a little more than a third. Why not a quarter? Because in such a tiny file the packaging matters too, meaning the names and the plan. With a model of 100 megabytes it would be very close to a quarter. The static one is slightly larger, since for each layer it also contains the ranges of the visitors.</p>
<p>Then the more important column. The dynamic one agrees with the original in 99.1 per cent of 2,000 cases, the static one in 98.5. So in 18 or 30 cases it decides differently. Is this bad? You do not know yet. &ldquo;Differently&rdquo; is not the same as &ldquo;wrong&rdquo;. Those are usually cases in which the original was unsure as well, 51 to 49. Perhaps the original was wrong in half of them. That is why you compare with the true answers and not only with the original.</p>
{table(['Tool', 'Dynamic PTQ', 'Static PTQ'], [
    ['ONNX Runtime', 'quantize_dynamic(model, out, weight_type=QuantType.QInt8)', 'quantize_static(model, out, reader, quant_format=QuantFormat.QDQ, per_channel=True)'],
    ['LiteRT (TensorFlow)', 'converter.optimizations = [tf.lite.Optimize.DEFAULT]', 'plus converter.representative_dataset = gen'],
    ['PyTorch torchao', 'int8 dynamic activation, int8 weight config', 'static configs with observers'],
    ['NVIDIA TensorRT', 'not used', 'int8 builder with a calibrator (entropy, min max, percentile)']])}
<p>The table is for looking things up. All of these tools do the same, only with different names. If they ask for &ldquo;representative data&rdquo;, &ldquo;calibration data&rdquo; or a &ldquo;data reader&rdquo;, then all of them mean your 300 examples.</p>
{see('edge-ai', 'ea-ortquant', 'Quantising with ONNX Runtime', 'ONNX and runtimes 1.3 goes deeper into QDQ versus QOperator formats and debugging accuracy.')}
<h3>Which numbers you should write down</h3>
<p>For every version note four: size of the file, accuracy on the test set, median time on the real device, and memory in use at the peak. I would like to stress the third one. On some computers int8 is slower than float32, because the processor lacks the suitable instructions. If you had only looked at the size of the file, you would have celebrated a success and delivered a slower app.</p>
''', kw=['ONNX Runtime quantization', 'quantize_dynamic', 'quantize_static', 'CalibrationDataReader', 'LiteRT converter', 'representative dataset', 'torchao', 'TensorRT'])

K.lesson('debug', 'When PTQ hurts accuracy', f'''
<h3>Which lamp in the chain is broken</h3>
<p>An old chain of Christmas lights does not light up. You could replace all 50 bulbs. Or you go through them one after another until you find the one.</p>
<p>If a model has become considerably worse after quantising, it is seldom the fault of all the layers. Usually it is one or two. So go through them. Send the same input through the original and through the quantised version, and after each layer compare the numbers. As long as they are similar, everything is fine. At one point the similarity suddenly falls. There it is.</p>
<p>Here is an example. A network with 50 layers falls from 76 to 68 per cent. The ratio of signal to noise is about 35 decibels in almost all layers. In layer 1 it is 14, in layer 31 it is 9. You look at layer 31: a single channel has weights that are 40 times as large as all the others. You let layer 1 and layer 31 calculate with 16 bits and leave the other 48 at 8. The accuracy rises to 75.4. The network has become 3 per cent slower by this. An hour of searching saved a week of training.</p>
{table(['Symptom', 'Likely cause', 'Fix'], [
    ['Big drop, one layer has very low SNR', 'Outliers or a wide range in that layer', 'Better calibration, per channel, or keep it in float16'],
    ['First or last layer hurts most', 'They are sensitive to precision', 'Keep them in float16 or int16'],
    ['Weight ranges differ a lot between channels', 'Unbalanced channels', 'Cross layer equalisation'],
    ['Small steady drop everywhere', 'Rounding bias adds up', 'Bias correction or AdaRound'],
    ['Still too much loss', 'The model is sensitive at 8 bits or below', 'Quantisation aware training']])}
<p>The table is a list of symptoms, as with a doctor. Begin at the top. The last line, training with quantisation in mind, is the most expensive medicine, and it comes only when all the others have not helped.</p>
<h3>Rounding up or down</h3>
<p>There is a pretty idea in it that deserves an explanation. Normally one rounds to the nearest line. 2.4 becomes 2. This is right for each single number. But not necessarily for all of them together.</p>
<p>Suppose that three weights are 0.4, 0.4 and 0.4, and all three are multiplied by the same input. The sum is 1.2. Rounded individually it is 0 + 0 + 0 = 0. If you rounded one of them up, that would be &ldquo;wrong&rdquo; for it, and the sum would be 1, much closer to 1.2. AdaRound tries out for each layer which weights should better be rounded up and which down, so that the output of the layer is right. It needs no labels and takes a few minutes. At 4 bits this often saves several percentage points.</p>
{note('Mixed precision is normal. Keeping 2 of 50 layers in float16 costs little speed and can save several points of accuracy.', 'tip')}
''', kw=['accuracy drop', 'layer wise SNR', 'mixed precision', 'cross layer equalisation', 'AdaRound', 'bias correction', 'sensitivity analysis'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Shrink a finished model in minutes using a few example inputs.</p>',
    '<p>Observers, min max versus percentile, per channel scales, batch norm folding.</p>',
    '<p>Static QDQ models with ONNX Runtime or LiteRT, layer wise SNR, mixed precision.</p>',
    '<p>Equalisation, bias correction, AdaRound and other learned rounding methods.</p>')}
{grow('Run a PTQ tool.', 'Calibrate and debug.', 'Invent rounding methods.')}
{deep('why clipping can lower error', '<p>Clipping a range adds a big error to the few values above it, but it shrinks the step for every other value. Because the rare values are so rare, the total squared error often falls. The MSE observer simply searches for the clip point where the two effects balance.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The model has 8 bits now, so it is faster.&rdquo; Smaller, yes. Faster only if the chip can handle int8 well and no layer falls back to the CPU. Three people from different teams will report three different results to you. They are all right, because they have different devices.</p>
''', kw=['beginner', 'expert', 'clipping error', 'rounding error'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take ten numbers: nine lie between 0 and 1, and one is 20. With 4 bits, how wide is the step with the full range (20 ÷ 15 = 1.33), and how wide is it if you cut off at 1 (0.067)? Which drawers do the nine small ones get in the first case? Practically only 0 and 1. With this small example you can explain to anybody what calibration is for.</p>
{recap([
    '<b>PTQ</b>: quantise a trained model without retraining, using a few hundred typical inputs.',
    '<b>Calibration</b>: observers record activation ranges. Min max, percentile, MSE, entropy.',
    '<b>Per channel</b> weight scales and <b>batch norm folding</b> are defaults.',
    '<b>Tools</b>: ONNX Runtime quantize_dynamic and quantize_static, LiteRT representative dataset, torchao, TensorRT.',
    '<b>Debug</b>: find the bad layer with layer wise SNR, then mixed precision, equalisation, AdaRound or QAT.'],
    'Compression 1.3: quantisation aware training.')}
{files('Two tasks: percentile ranges and batch norm folding.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Post training quantisation needs', ['A full retraining', 'A trained model and a little sample data', 'A new dataset of millions', 'No model'], 1, 'After training.', 'A few hundred inputs for calibration.')
K.quiz('e', 'Calibration chooses', ['The learning rate', 'The ranges of activations', 'The labels', 'The model name'], 1, 'Ranges.', 'Observers watch real values.')
K.quiz('e', 'Per channel quantisation gives', ['One scale for the whole model', 'Each output channel its own scale', 'No scale', 'Random scales'], 1, 'Per channel.', 'Default for weights.')
K.quiz('m', 'Why clip with a percentile instead of min max?', ['It is faster', 'A rare spike would stretch the range and waste precision for normal values', 'It adds bits', 'It removes layers'], 1, 'Outliers.', 'Rare values saturate.')
K.quiz('m', 'Batch norm folding', ['Deletes the layer’s effect', 'Merges the batch norm multiply and add into the previous layer’s weights and bias', 'Adds a layer', 'Is only for training'], 1, 'Merge.', 'Same output, one layer.')
K.quiz('m', 'quantize_dynamic in ONNX Runtime', ['Needs calibration data', 'Quantises weights offline and activations on the fly', 'Trains the model', 'Needs a GPU'], 1, 'No data needed.', 'Good for CPUs.')
K.quiz('m', 'Bad calibration data for a night camera would be', ['Night photos', 'Daytime photos only', 'Varied real photos', 'Photos from the device'], 1, 'Mismatch.', 'Calibration data must look like real inputs.')
K.quiz('h', 'Entropy calibration picks the range that', ['Is largest', 'Keeps the value histogram most similar, by KL divergence', 'Is smallest', 'Uses no data'], 1, 'TensorRT, 2017.', 'Migacz, GTC 2017.')
K.quiz('h', 'AdaRound learns', ['New weights', 'Whether to round each weight up or down', 'The batch size', 'The bit width'], 1, 'Learned rounding.', 'Nagel et al., 2020.')
K.quiz('h', 'PTQ drops accuracy 4 points. First step?', ['Retrain from scratch', 'Measure per layer SNR between float and quantised outputs to find the culprit layers', 'Add bits everywhere', 'Ship anyway'], 1, 'Find the layer.', 'Then fix it.')
K.quiz('x', 'Interview: an int8 detector misses small objects after PTQ. What do you try?', ['Bigger screen', 'Check calibration data covers small objects, run layer wise SNR, keep the head and first layer in float16, try percentile or MSE ranges and per channel, then QAT if still short', 'Use int2', 'Remove the head'], 1, 'Data, layers, precision.', 'Detection heads are often sensitive.')

K.calc('e', 'A ReLU layer: calibration max is 12.0. Using min max into uint8, what is the scale? (4 decimals)', '0.0471', '12 / 255.', ['Range 0 to 12.', '255 steps.', eq('12 / 255 &asymp; 0.0471')], check=0.04706, tol=0.0001)
K.calc('e', 'Percentile clipping sets the max at 4.0 instead. New scale? (4 decimals)', '0.0157', '4 / 255.', ['Range 0 to 4.', '255 steps.', eq('4 / 255 &asymp; 0.0157')], check=0.015686, tol=0.0001)
K.calc('m', 'How many times finer is the clipped step? (2 decimals)', '3', '12 / 4.', ['0.0471 / 0.0157.', 'Same as 12 / 4.', eq('3 times finer')], check=3)
K.calc('m', 'Batch norm: gamma 1.5, variance 0.09, epsilon 0. What is the multiplier k = gamma / sqrt(variance)?', '5', '1.5 / 0.3.', ['&radic;0.09 = 0.3.', '1.5 / 0.3.', eq('k = 5')], check=5)
K.calc('h', 'With k = 5, b = 0.1, mean 0.4, beta 0.2: folded bias b&#8242; = (b - mean) k + beta?', '-1.3', 'Plug in.', ['b - mean = -0.3.', '-0.3 &times; 5 = -1.5.', eq('-1.5 + 0.2 = -1.3')], check=-1.3)
K.calc('h', 'A layer has 256 output channels. Per channel int8 adds one float32 scale per channel. How many extra bytes?', '1024', '256 &times; 4.', ['One scale per channel.', '4 bytes per float32.', eq('256 &times; 4 = 1,024 bytes')], check=1024)

K.assign('pctrange', 'e', 'A percentile range',
         '<p>Write <code>pct_max(values, keep)</code> that sorts the values and returns the value at index int(keep &times; (n - 1)), where keep is a share such as 0.99. This is a simple percentile.</p>',
         '''
def pct_max(values, keep):
    # your code here
    pass
''', [('pct_max([1, 2, 3, 4, 100], 0.75)', 4), ('pct_max(list(range(101)), 0.99)', 99), ('pct_max([5], 0.5)', 5)],
         '''
def pct_max(values, keep):
    v = sorted(values)
    return v[int(keep * (len(v) - 1))]
''', 'Sort, then index.', '<p>Real tools interpolate between values, but the idea is the same.</p>')
K.assign('fold', 'm', 'Fold batch norm',
         '<p>Write <code>fold(w, b, gamma, beta, mean, var, eps)</code> for a list of weights w of one channel. Return [folded weights, folded bias], each number rounded to 4 decimals, with k = gamma / sqrt(var + eps), w&#8242; = w k, b&#8242; = (b - mean) k + beta.</p>',
         '''
import math

def fold(w, b, gamma, beta, mean, var, eps):
    # your code here
    pass
''', [('fold([0.8, -0.3], 0.1, 1.5, 0.2, 0.4, 0.09, 0)', [[4.0, -1.5], -1.3]), ('fold([1.0], 0.0, 1.0, 0.0, 0.0, 1.0, 0)', [[1.0], 0.0])],
         '''
import math

def fold(w, b, gamma, beta, mean, var, eps):
    k = gamma / math.sqrt(var + eps)
    return [[round(x * k, 4) for x in w], round((b - mean) * k + beta, 4)]
''', 'Compute k once.', '<p>Exporters and converters do this for every Conv plus BatchNorm pair.</p>')

K.must('PTQ', 'Quantise a trained model without retraining, with a few hundred typical calibration inputs. First thing to try.')
K.must('Calibration', 'Observers record activation ranges: min max, percentile (99.99), MSE, entropy (KL, TensorRT). Data must match real inputs.')
K.must('Per channel', 'Each output channel gets its own weight scale. Fold batch norm: w&#8242; = w &gamma;/&radic;(&sigma;&sup2;+&epsilon;), b&#8242; = (b - &mu;)&gamma;/&radic;(&sigma;&sup2;+&epsilon;) + &beta;.')
K.must('Tools', 'ONNX Runtime quantize_dynamic and quantize_static (QDQ, per_channel), LiteRT representative_dataset, torchao, TensorRT calibrators.')
K.must('Debug', 'Layer wise SNR finds culprits. Fix with mixed precision, better ranges, equalisation, bias correction, AdaRound, or QAT.')

T = K.topic(
    slug='ea-ptq', topic='ea-ptq', step=(1, 'Quantisation', 'ea-c1', 'Fewer bits per number: the maths, calibration and training for low bits.', 'Compression'),
    title='Post training quantisation: calibration, per channel scales and debugging', short='Post training quantisation', badge='1.2', minutes=55,
    lead='Quantise a trained model without retraining: the PTQ recipe, calibration observers from min max to entropy, per channel scales and batch norm folding, real dynamic and static quantisation with ONNX Runtime, and how to find and fix the layers that lose accuracy.',
    desc='post training quantisation, PTQ, calibration, observer, min max, percentile, entropy calibration, per channel quantisation, batch norm folding, quantize_dynamic, quantize_static, QDQ, mixed precision, AdaRound, cross layer equalisation',
    summary='Calibration, per channel scales, BN folding and PTQ with ONNX Runtime.',
    keywords=['post training quantisation', 'calibration', 'per channel', 'ONNX Runtime quantization'],
    recap='<p>PTQ is fast: fold, quantise weights per channel, calibrate activation ranges with real looking data, and check accuracy. When it drops, find the layer and fix it.</p>',
    added='2026-12-07')
