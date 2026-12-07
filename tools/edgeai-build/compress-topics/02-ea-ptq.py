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
{talk('Post training quantisation, PTQ, means you take a model that is already trained and quantise it, without training it again. It is the first thing every edge engineer tries, because it takes minutes and needs only a small set of typical inputs, often a few hundred. For most vision and speech models at 8 bits, PTQ loses less than one percent of accuracy. When it loses more, the tricks in this chapter usually fix it, and when they do not, the next chapter, quantisation aware training, does.')}
{wwh('Post training quantisation converts a trained float model into a quantised one without retraining, using a little sample data to choose the ranges.',
     'It is fast, cheap and needs no training pipeline, so it is the default first step for every edge model.',
     'Prepare the model (fold batch norm, fuse layers), quantise weights per channel, run calibration data to choose activation ranges, then check accuracy.')}
{steps('The PTQ recipe', [
    '<b>Prepare</b>: fold batch normalisation into the weights and fuse Conv + ReLU pairs.',
    '<b>Weights</b>: quantise each output channel with its own scale.',
    '<b>Calibrate</b>: run a few hundred typical inputs and record activation ranges with an observer.',
    '<b>Choose ranges</b>: min max, percentile, MSE or entropy.',
    '<b>Convert</b>: write the quantised model, for example with QuantizeLinear and DequantizeLinear nodes.',
    '<b>Evaluate</b>: compare accuracy with the float model on a test set. If the drop is too big, find the layer that hurts.'])}
''', kw=['post training quantisation', 'PTQ', 'calibration', 'representative data', 'recipe'])

K.lesson('calibrate', 'Calibration: choosing activation ranges', f'''
{talk('Weights are known, but activations depend on the input. Calibration runs some typical inputs through the model and records what values each layer produces. A small object called an observer watches them. The simplest observer, min max, uses the smallest and largest value seen. But one rare spike can stretch the range so much that ordinary values lose precision. So many tools clip the range: the percentile method keeps, say, 99.99 percent of the values and lets the rare spikes saturate. The MSE method tries several ranges and picks the one with the smallest error. The entropy method, made popular by NVIDIA TensorRT in 2017, picks the range that keeps the histogram of values most similar, measured with KL divergence.')}
{table(['Observer', 'How it picks the range', 'Good for'], [
    ['Min max', 'Smallest and largest value seen', 'Weights, well behaved activations'],
    ['Percentile', 'Clips the top 0.01 to 0.001 percent', 'Activations with rare spikes'],
    ['MSE', 'Tries ranges, keeps the lowest squared error', 'A safe general choice'],
    ['Entropy (KL)', 'Keeps the histogram shape most similar', 'Classic TensorRT int8 calibration']])}
{viz('eaptq')}
{run('clip')}
{gotcha('Calibrating with the wrong data. If you calibrate a night camera model with daytime photos, the ranges will be wrong at night. Calibration data must look like real inputs, and a few hundred varied samples beat thousands of similar ones.')}
''', kw=['calibration', 'observer', 'min max', 'percentile', 'MSE', 'entropy calibration', 'KL', 'clipping', 'saturation'])

K.lesson('perchannel', 'Per channel scales and batch norm folding', f'''
{talk('Different output channels of a layer can have very different sizes. One channel may hold weights near 0.02 and another near 2. With one scale for the whole tensor, the small channel rounds to almost nothing. Per channel quantisation gives each output channel its own scale. It costs only one extra number per channel and is now the default for weights. Before quantising, tools also fold batch normalisation into the previous layer: batch norm is just a multiply and an add per channel, so it can be merged into the weights and bias. One layer then does the work of two, and there is one less place to lose precision.')}
{fx('Batch norm folding', 'w&#8242; = w &middot; ' + frac('&gamma;', '&radic;(&sigma;<sup>2</sup> + &epsilon;)') + ' , b&#8242; = (b - &mu;) &middot; ' + frac('&gamma;', '&radic;(&sigma;<sup>2</sup> + &epsilon;)') + ' + &beta;', 'Folded weights give the same output in one step.', key=True)}
{run('perchan')}
{run('bnfold')}
''', kw=['per channel quantisation', 'per tensor', 'batch norm folding', 'layer fusion', 'Conv BN ReLU'])

K.lesson('tools', 'PTQ with real tools', f'''
{talk('Every runtime has a PTQ tool. ONNX Runtime has quantize_dynamic, which needs no data and quantises weights now and activations on the fly, and quantize_static, which takes a calibration data reader. LiteRT’s converter takes a representative dataset function. PyTorch has its torchao library, and NVIDIA has TensorRT and Model Optimizer. The program below uses ONNX Runtime for real. It builds a small network, quantises it both ways, and checks how often the quantised versions agree with the float one. The output is from a real run when this page was built.')}
{local('ortptq', 'It needs the onnx and onnxruntime packages from your lab.')}
{table(['Tool', 'Dynamic PTQ', 'Static PTQ'], [
    ['ONNX Runtime', 'quantize_dynamic(model, out, weight_type=QuantType.QInt8)', 'quantize_static(model, out, reader, quant_format=QuantFormat.QDQ, per_channel=True)'],
    ['LiteRT (TensorFlow)', 'converter.optimizations = [tf.lite.Optimize.DEFAULT]', 'plus converter.representative_dataset = gen'],
    ['PyTorch torchao', 'int8 dynamic activation, int8 weight config', 'static configs with observers'],
    ['NVIDIA TensorRT', 'not used', 'int8 builder with a calibrator (entropy, min max, percentile)']])}
{see('edge-ai', 'ea-ortquant', 'Quantising with ONNX Runtime', 'ONNX and runtimes 1.3 goes deeper into QDQ versus QOperator formats and debugging accuracy.')}
''', kw=['ONNX Runtime quantization', 'quantize_dynamic', 'quantize_static', 'CalibrationDataReader', 'LiteRT converter', 'representative dataset', 'torchao', 'TensorRT'])

K.lesson('debug', 'When PTQ hurts accuracy', f'''
{talk('Sometimes PTQ drops accuracy by several points. Do not guess. Find the layer. Tools can compare the float and quantised output of every layer on the same input and report the signal to noise ratio per layer. Usually one or two layers cause most of the loss: often the first layer, the last layer, or a layer with outliers. Common fixes are to keep those layers in float16, which is called mixed precision, to clip their ranges better, to equalise weights across layers as in Nagel’s data free quantisation from 2019, or to use AdaRound, which learns whether to round each weight up or down instead of always rounding to the nearest.')}
{table(['Symptom', 'Likely cause', 'Fix'], [
    ['Big drop, one layer has very low SNR', 'Outliers or a wide range in that layer', 'Better calibration, per channel, or keep it in float16'],
    ['First or last layer hurts most', 'They are sensitive to precision', 'Keep them in float16 or int16'],
    ['Weight ranges differ a lot between channels', 'Unbalanced channels', 'Cross layer equalisation'],
    ['Small steady drop everywhere', 'Rounding bias adds up', 'Bias correction or AdaRound'],
    ['Still too much loss', 'The model is sensitive at 8 bits or below', 'Quantisation aware training']])}
{note('Mixed precision is normal. Keeping 2 of 50 layers in float16 costs little speed and can save several points of accuracy.', 'tip')}
''', kw=['accuracy drop', 'layer wise SNR', 'mixed precision', 'cross layer equalisation', 'AdaRound', 'bias correction', 'sensitivity analysis'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs a PTQ tool and gets a smaller model. A student knows what calibration and observers do. A professional calibrates with the right data, uses per channel scales and debugs accuracy layer by layer. An expert writes new calibration and rounding methods.')}
{ladder(
    '<p>Shrink a finished model in minutes using a few example inputs.</p>',
    '<p>Observers, min max versus percentile, per channel scales, batch norm folding.</p>',
    '<p>Static QDQ models with ONNX Runtime or LiteRT, layer wise SNR, mixed precision.</p>',
    '<p>Equalisation, bias correction, AdaRound and other learned rounding methods.</p>')}
{grow('Run a PTQ tool.', 'Calibrate and debug.', 'Invent rounding methods.')}
{deep('why clipping can lower error', '<p>Clipping a range adds a big error to the few values above it, but it shrinks the step for every other value. Because the rare values are so rare, the total squared error often falls. The MSE observer simply searches for the clip point where the two effects balance.</p>')}
''', kw=['beginner', 'expert', 'clipping error', 'rounding error'])

K.lesson('recap', 'Chapter summary', f'''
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
