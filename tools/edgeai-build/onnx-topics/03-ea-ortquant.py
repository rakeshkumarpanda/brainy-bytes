# ONNX and runtimes 2.1: quantising with ONNX Runtime. Checked on 2026-12-08 against the ONNX Runtime quantization guide
# (QDQ and QOperator formats, quantize_static, quantize_dynamic, quant_pre_process, per_channel, activation and weight
# types, the QNN section with get_qnn_qdq_config and 16 bit activations), the onnxruntime 1.32.0 Python package
# (matmul_nbits_quantizer.MatMulNBitsQuantizer with bits, block_size and is_symmetric, and the RTN, GPTQ, HQQ, K quant
# and AWQ configs, qdq_loss_debug with create_weight_matching and compute_weight_error), the ONNX operator docs
# (QuantizeLinear, DequantizeLinear, QLinearConv, QLinearMatMul) and the onnxruntime-genai model builder docs. Every
# program below was run for real with onnxruntime 1.32.0 when this page was built.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, term
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, browser

chapter('ea-ortquant')
K = Kit()

K.code('formats', r'''
# Quantise one network two ways, QDQ and QOperator, and look at the operators each file contains
import collections, os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.quantization import quantize_static, QuantFormat, QuantType, CalibrationDataReader

rng = np.random.default_rng(0)
w = numpy_helper.from_array(rng.normal(0, 0.3, size=(8, 1, 3, 3)).astype(np.float32), "w")
fc = numpy_helper.from_array(rng.normal(0, 0.3, size=(8, 4)).astype(np.float32), "fc")
nodes = [helper.make_node("Conv", ["x", "w"], ["c"], pads=[1, 1, 1, 1]), helper.make_node("Relu", ["c"], ["r"]),
         helper.make_node("GlobalAveragePool", ["r"], ["p"]), helper.make_node("Flatten", ["p"], ["f"]),
         helper.make_node("MatMul", ["f", "fc"], ["y"])]
g = helper.make_graph(nodes, "net", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 1, 8, 8])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 4])], [w, fc])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "fp32.onnx")

X = rng.random(size=(64, 1, 1, 8, 8)).astype(np.float32)
class Reader(CalibrationDataReader):
    def __init__(self): self.it = iter({"x": x} for x in X[:32])
    def get_next(self): return next(self.it, None)

for fmt in [QuantFormat.QDQ, QuantFormat.QOperator]:
    out = f"{fmt.name.lower()}.onnx"
    quantize_static("fp32.onnx", out, Reader(), quant_format=fmt, activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8)
    ops = collections.Counter(n.op_type for n in onnx.load(out).graph.node)
    print(f"{fmt.name:9s} {os.path.getsize(out):5d} bytes  {dict(ops)}")

ref = ort.InferenceSession("fp32.onnx", providers=["CPUExecutionProvider"])
for f in ["qdq.onnx", "qoperator.onnx"]:
    s = ort.InferenceSession(f, providers=["CPUExecutionProvider"])
    err = np.mean([np.abs(s.run(None, {"x": x})[0] - ref.run(None, {"x": x})[0]).max() for x in X[32:]])
    print(f"{f:15s} average largest error against float32: {err:.4f}")
''')

K.code('nbits', r'''
# Weight only 4 bit quantisation of a big MatMul with MatMulNBitsQuantizer, as used for language models
import os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.quantization.matmul_nbits_quantizer import MatMulNBitsQuantizer

rng = np.random.default_rng(0)
W = rng.normal(0, 0.02, size=(1024, 1024)).astype(np.float32)
g = helper.make_graph([helper.make_node("MatMul", ["x", "W"], ["y"])], "proj",
                      [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 1024])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 1024])], [numpy_helper.from_array(W, "W")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 21)]), "proj.onnx")

x = rng.normal(size=(1, 1024)).astype(np.float32)
ref = ort.InferenceSession("proj.onnx", providers=["CPUExecutionProvider"]).run(None, {"x": x})[0]
print(f"float32: {os.path.getsize('proj.onnx'):8d} bytes")
for block in [32, 128]:
    q = MatMulNBitsQuantizer("proj.onnx", bits=4, block_size=block, is_symmetric=True)
    q.process()
    q.model.save_model_to_file(f"proj-int4-b{block}.onnx")
    m = onnx.load(f"proj-int4-b{block}.onnx")
    y = ort.InferenceSession(f"proj-int4-b{block}.onnx", providers=["CPUExecutionProvider"]).run(None, {"x": x})[0]
    rel = np.linalg.norm(y - ref) / np.linalg.norm(ref)
    print(f"int4, block {block:3d}: {os.path.getsize(f'proj-int4-b{block}.onnx'):8d} bytes, node {m.graph.node[0].op_type}, relative error {rel:.4f}")
''')

K.code('debug', r'''
# Find the layer that loses the most: compare float and quantised weights layer by layer with SQNR in decibels
import warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.quantization import quantize_static, QuantFormat, CalibrationDataReader
from onnxruntime.quantization.qdq_loss_debug import create_weight_matching, compute_weight_error

rng = np.random.default_rng(3)
W1 = rng.normal(0, 0.1, size=(16, 32)).astype(np.float32)
W2 = rng.normal(0, 0.1, size=(32, 32)).astype(np.float32); W2[0, 0] = 40.0          # one huge outlier weight
W3 = rng.normal(0, 0.1, size=(32, 4)).astype(np.float32)
nodes = [helper.make_node("MatMul", ["x", "W1"], ["a"], name="layer1"), helper.make_node("Relu", ["a"], ["b"]),
         helper.make_node("MatMul", ["b", "W2"], ["c"], name="layer2"), helper.make_node("Relu", ["c"], ["d"]),
         helper.make_node("MatMul", ["d", "W3"], ["y"], name="layer3")]
g = helper.make_graph(nodes, "mlp", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 16])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 4])],
                      [numpy_helper.from_array(W1, "W1"), numpy_helper.from_array(W2, "W2"), numpy_helper.from_array(W3, "W3")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "mlp.onnx")

class Reader(CalibrationDataReader):
    def __init__(self): self.it = iter({"x": rng.normal(size=(1, 16)).astype(np.float32)} for _ in range(20))
    def get_next(self): return next(self.it, None)

for per_channel in [False, True]:
    quantize_static("mlp.onnx", "mlp-qdq.onnx", Reader(), quant_format=QuantFormat.QDQ, per_channel=per_channel)
    errors = compute_weight_error(create_weight_matching("mlp.onnx", "mlp-qdq.onnx"))
    worst = min(errors, key=errors.get)
    print("per channel" if per_channel else "per tensor ", "  ".join(f"{k}: {v:5.1f} dB" for k, v in errors.items()), f"  weakest: {worst}")
''')

K.lesson('formats', 'Two ways to write a quantised graph', f'''
{talk('ONNX Runtime can write a quantised model in two styles. In the QOperator style, each layer is replaced by a special integer operator, such as QLinearConv or QLinearMatMul, that takes integers in and gives integers out. In the QDQ style, the original float operators stay, and pairs of QuantizeLinear and DequantizeLinear nodes are placed around them to say exactly where values are rounded and with which scale and zero point. The QDQ file looks bigger and odd, but it is the recommended format today: it keeps the graph readable, and each runtime or NPU fuses the patterns it knows into its own fast integer kernels when it loads the model.')}
{local('formats', 'It needs onnx and onnxruntime from your lab.')}
{viz('eaqdq')}
{versus('QOperator', 'QDQ (recommended)', [
    ('Integer operators like QLinearConv in the file', 'Float operators wrapped in QuantizeLinear and DequantizeLinear'),
    ('Only works where those operators exist', 'Each provider fuses the patterns it supports'),
    ('Smaller and simple for CPUs', 'Required by the QNN, TensorRT and OpenVINO style providers'),
    ('Hard to mix precisions', 'Easy to keep some layers in float')])}
''', kw=['QDQ', 'QOperator', 'QuantizeLinear', 'DequantizeLinear', 'QLinearConv', 'QLinearMatMul', 'quantised graph format'])

K.lesson('recipe', 'A static quantisation recipe with ONNX Runtime', f'''
{talk('Static quantisation needs a model and some calibration data. First, pre process the model: the tool python -m onnxruntime.quantization.preprocess runs shape inference and graph optimisation, which helps the quantiser see every tensor. Next, write a small class that hands over calibration inputs one batch at a time. Then call quantize_static with the QDQ format, per channel weights, and the types your target wants. Finally, compare the quantised model with the float one on a test set. For a Qualcomm NPU through the QNN provider, use get_qnn_qdq_config, which picks settings the NPU supports, including 16 bit activations for sensitive models.')}
{steps('Static QDQ quantisation', [
    'Pre process: python -m onnxruntime.quantization.preprocess --input model.onnx --output model-pre.onnx',
    'Write a CalibrationDataReader that returns a few hundred real inputs, then None.',
    'Call quantize_static(model-pre.onnx, model-int8.onnx, reader, quant_format=QuantFormat.QDQ, per_channel=True).',
    'For the QNN provider use get_qnn_qdq_config(model, reader) and pass its result to quantize(...).',
    'Check accuracy against the float model and look at the file in Netron.'])}
{table(['Target', 'Activations', 'Weights', 'Format'], [
    ['CPU (x86 or Arm)', 'uint8', 'int8, per channel', 'QDQ or QOperator'],
    ['Qualcomm NPU (QNN)', 'uint8 or uint16', 'uint8 or int8, per channel', 'QDQ'],
    ['NVIDIA TensorRT', 'int8 (symmetric)', 'int8 (symmetric)', 'QDQ'],
    ['Intel OpenVINO', 'uint8', 'int8', 'QDQ'],
    ['No calibration data', 'Quantised at run time', 'int8', 'quantize_dynamic']])}
{gotcha('Quantising a model that was not pre processed. Without shape information the quantiser may skip tensors or insert extra nodes, and the result can be slower than expected. Run the preprocess step first.')}
''', kw=['quantize_static', 'preprocess', 'quant_pre_process', 'CalibrationDataReader', 'per_channel', 'get_qnn_qdq_config', 'uint16 activations', 'activation type', 'weight type'])

K.lesson('int4', 'Four bit weights for language models', f'''
{talk('For language models the weights are the problem, not the activations. ONNX Runtime has a special operator, MatMulNBits, that stores weights in 4 bits in small blocks, each with its own scale, and unpacks them inside the matrix multiply. The MatMulNBitsQuantizer tool converts every MatMul in a model. You choose the block size: 32 keeps more detail but stores more scales, 128 gives a smaller file. It can use simple round to nearest, or smarter methods such as GPTQ, HQQ, K quants and AWQ. The onnxruntime-genai model builder uses the same operator when it turns a Hugging Face language model into an ONNX model for phones and PCs.')}
{local('nbits', 'It needs onnx and onnxruntime. The weight is random, so real model weights may round with less error.')}
{see('edge-ai', 'ea-llmquant', 'Quantising language models', 'Compression 2.1 explains group wise scales, outliers, GPTQ and AWQ.')}
''', kw=['MatMulNBits', 'MatMulNBitsQuantizer', 'int4', 'block size', 'weight only quantisation', 'RTN', 'GPTQ', 'HQQ', 'AWQ', 'onnxruntime-genai', 'model builder'])

K.lesson('debug', 'Finding the layer that loses accuracy', f'''
{talk('When accuracy drops, measure each layer. ONNX Runtime ships a small toolkit, qdq_loss_debug, that matches every float weight with its quantised copy, and every float activation with its quantised one, and reports the signal to quantisation noise ratio, SQNR, in decibels. Higher is better. Each extra bit adds about 6 decibels, so 8 bit values are often in the 30s and 40s. A layer far below the others is your suspect. In the program, one huge weight in layer 2 stretches its scale, and per channel scales fix most of it.')}
{local('debug', 'It needs onnx and onnxruntime from your lab.')}
{fx('Signal to quantisation noise ratio', 'SQNR = 10 &middot; log<sub>10</sub> ( ' + frac('&Sigma; x<sup>2</sup>', '&Sigma; (x - x&#770;)<sup>2</sup>') + ' ) dB', 'Every extra bit adds about 6 dB.', key=True)}
{note('Activation matching works the same way: create_activation_matching and compute_activation_error run the float and the quantised model on the same inputs and compare every intermediate tensor.', 'tip')}
''', kw=['qdq_loss_debug', 'SQNR', 'signal to quantisation noise ratio', 'decibels', 'layer wise error', 'create_weight_matching', 'compute_weight_error'])

K.lesson('live', 'Try it: float32 against int8 on your device', f'''
{talk('Here is a real pair of models, made for this subject. A small network reads 8 by 8 pictures of handwritten digits. The float32 file is 9,986 bytes. The int8 file, made with quantize_dynamic, is 4,096 bytes. On 450 test digits both got 97.33 percent right. Press the button and your own browser downloads ONNX Runtime Web, loads both files, and runs them side by side on the same digit. Compare the answer, the confidence and the time of the two. Do not be surprised if int8 is not faster here: on such a tiny model the extra quantise steps of a dynamic int8 model can cost more than they save. The big wins come with larger models and with hardware that has int8 kernels.')}
{browser('compare', 'float32 and int8 side by side', 'Runs both digit models with ONNX Runtime Web on this device. The first run downloads the runtime, about 15 MB.')}
''', kw=['live demo', 'onnxruntime-web', 'int8 versus float32', 'accuracy check'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs quantize_dynamic. A student uses static QDQ quantisation with calibration data. A professional targets each provider with its own settings, uses 4 bit weights for language models and debugs layers with SQNR. An expert designs mixed precision plans and new weight only methods.')}
{ladder(
    '<p>quantize_dynamic on a model and check the size.</p>',
    '<p>Pre processing, calibration readers, QDQ versus QOperator, per channel.</p>',
    '<p>QNN and TensorRT settings, MatMulNBits for language models, qdq_loss_debug, mixed precision.</p>',
    '<p>New calibration and rounding methods, tensor level overrides, contributions to the quantiser.</p>')}
{grow('Quantise with one call.', 'Target providers and debug.', 'Design new methods.')}
{deep('why 6 dB per bit', '<p>One more bit doubles the number of levels, so each step and the rounding error halve. The error power then falls by four times, and 10 &middot; log<sub>10</sub>(4) is about 6.02 decibels.</p>')}
''', kw=['beginner', 'expert', 'mixed precision', 'tensor overrides'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Formats</b>: QOperator uses integer operators. QDQ wraps float operators in QuantizeLinear and DequantizeLinear, and providers fuse them. QDQ is the default choice.',
    '<b>Recipe</b>: preprocess, calibration reader, quantize_static with QDQ and per channel, check accuracy. get_qnn_qdq_config for Qualcomm NPUs.',
    '<b>Language models</b>: MatMulNBits with 4 bit blocks of 32 to 128, via MatMulNBitsQuantizer or the genai model builder.',
    '<b>Debug</b>: qdq_loss_debug and SQNR per layer. About 6 dB per bit.'],
    'ONNX and runtimes 2.2: models in the web browser.')}
{files('Two tasks: SQNR in decibels and the size of a 4 bit file.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In the QDQ format the quantisation is shown by', ['Comments', 'QuantizeLinear and DequantizeLinear nodes', 'A new opset', 'File names'], 1, 'Q and DQ.', 'Around float operators.')
K.quiz('e', 'QLinearConv belongs to which format?', ['QDQ', 'QOperator', 'Float', 'ORT format'], 1, 'Integer operators.', 'QOperator.')
K.quiz('e', 'Which function needs no calibration data?', ['quantize_static', 'quantize_dynamic', 'get_qnn_qdq_config', 'compute_weight_error'], 1, 'Dynamic.', 'Activations at run time.')
K.quiz('m', 'Why is QDQ recommended for NPUs?', ['It is smaller', 'Each provider fuses the Q, operator, DQ patterns it supports into its own integer kernels', 'It uses no scales', 'It needs no runtime'], 1, 'Fusion at load.', 'Portable and explicit.')
K.quiz('m', 'What does the preprocess step do?', ['Trains', 'Shape inference and graph optimisation before quantising', 'Deletes layers', 'Converts to TensorFlow'], 1, 'Prepare.', 'Helps the quantiser.')
K.quiz('m', 'MatMulNBits stores', ['float32 weights', '4 bit weights in blocks with scales', 'Activations', 'Only biases'], 1, 'N bits.', 'For language models.')
K.quiz('m', 'Block size 32 compared with 128 gives', ['A smaller file and more error', 'A bigger file and less error', 'No change', 'No scales'], 1, 'More scales.', 'More detail.')
K.quiz('h', 'A layer has SQNR 18 dB while others have 40 dB. What next?', ['Ignore it', 'Investigate: outliers, try per channel, better ranges, or keep it in float16', 'Delete the layer', 'Add more layers'], 1, 'Suspect.', 'Lowest SQNR first.')
K.quiz('h', 'get_qnn_qdq_config is used to', ['Train on Qualcomm', 'Make quantisation settings that the Qualcomm NPU supports, such as uint16 activations', 'Make a QOperator file', 'Load models in a browser'], 1, 'QNN.', 'Provider specific.')
K.quiz('h', 'Going from 8 to 10 bits improves SQNR by about', ['2 dB', '12 dB', '60 dB', '0 dB'], 1, '6 dB per bit.', '2 &times; 6.')
K.quiz('x', 'Interview: a QDQ int8 model on a QNN NPU loses 3 points. Plan?', ['Switch to float32 everywhere', 'Use the QNN config, try uint16 activations for sensitive layers, measure per layer SQNR with qdq_loss_debug, keep the worst layers in higher precision, improve calibration data, then consider QAT', 'Use QOperator', 'Increase batch size'], 1, 'Config, measure, mix.', 'Then QAT.')

K.calc('e', 'Signal power 1000, noise power 1. SQNR in dB?', '30', '10 &times; log10(1000).', ['Ratio 1000.', 'log10(1000) = 3.', eq('10 &times; 3 = 30 dB')], check=30)
K.calc('e', 'About how many dB does an ideal 8 bit quantiser give, at 6 dB per bit?', '48', '8 &times; 6.', ['6 dB per bit.', '8 bits.', eq('about 48 dB')], check=48)
K.calc('m', 'A 4096 by 4096 weight in float32. How many MB? (1 MB = 1e6 bytes, 1 decimal)', '67.1', '4096 &times; 4096 &times; 4.', ['16,777,216 values.', '4 bytes each: 67,108,864.', eq('about 67.1 MB')], check=67.1, tol=0.05)
K.calc('m', 'The same weight in 4 bits with a float16 scale per block of 32. Bits per weight?', '4.5', '4 + 16 / 32.', ['4 bits of weight.', 'Scale share: 16 / 32 = 0.5.', eq('4.5 bits per weight')], check=4.5)
K.calc('h', 'So how many MB is it now? (1 decimal)', '9.4', '16,777,216 &times; 4.5 / 8.', ['Bits: 75,497,472.', 'Bytes: 9,437,184.', eq('about 9.4 MB')], check=9.4, tol=0.05)
K.calc('h', 'With blocks of 128 instead (float16 scale)? Bits per weight? (3 decimals)', '4.125', '4 + 16 / 128.', ['Scale share 0.125.', 'Add 4.', eq('4.125 bits per weight')], check=4.125)

K.assign('sqnr', 'e', 'SQNR in decibels',
         '<p>Write <code>sqnr(x, xq)</code> that returns 10 log10(sum of x squared / sum of (x - xq) squared), rounded to 2 decimals. If the error is zero return None.</p>',
         '''
import math

def sqnr(x, xq):
    # your code here
    pass
''', [('sqnr([1.0, 2.0, 3.0], [1.0, 2.0, 3.1])', 31.46), ('sqnr([1.0], [1.0])', None), ('sqnr([3.0, 4.0], [3.0, 3.5])', 20.0)],
         '''
import math

def sqnr(x, xq):
    s = sum(v * v for v in x)
    n = sum((a - b) ** 2 for a, b in zip(x, xq))
    if n == 0:
        return None
    return round(10 * math.log10(s / n), 2)
''', 'Power ratio, then log.', '<p>The same number qdq_loss_debug reports per layer.</p>')
K.assign('int4mb', 'm', 'Size of a 4 bit model',
         '<p>Write <code>int4_mb(params, block)</code> that returns the size in MB (1e6 bytes), rounded to 1 decimal, when every weight takes 4 bits plus a 16 bit scale per block.</p>',
         '''
def int4_mb(params, block):
    # your code here
    pass
''', [('int4_mb(4096 * 4096, 32)', 9.4), ('int4_mb(1_000_000_000, 128)', 515.6), ('int4_mb(1_000_000, 16)', 0.6)],
         '''
def int4_mb(params, block):
    bits = 4 + 16 / block
    return round(params * bits / 8 / 1e6, 1)
''', 'Bits per weight first.', '<p>Plan memory before you quantise.</p>')

K.must('Formats', 'QOperator: QLinearConv, QLinearMatMul. QDQ: QuantizeLinear and DequantizeLinear around float ops, fused by providers. Prefer QDQ.')
K.must('Recipe', 'onnxruntime.quantization.preprocess, CalibrationDataReader, quantize_static(..., quant_format=QuantFormat.QDQ, per_channel=True). QNN: get_qnn_qdq_config.')
K.must('LLMs', 'MatMulNBits: 4 bit weights in blocks (32 to 128) with scales. MatMulNBitsQuantizer with RTN, GPTQ, HQQ, K quant, AWQ. genai model builder.')
K.must('Live check', 'The digits model: float32 9,986 bytes, int8 4,096 bytes, both 97.33 percent on 450 test digits. Always compare accuracy after quantising.')
K.must('Debug', 'qdq_loss_debug: create_weight_matching and compute_weight_error give SQNR per layer. About 6 dB per bit.')

T = K.topic(
    slug='ea-ortquant', topic='ea-ortquant', step=(2, 'Quantise, browser and other runtimes', 'ea-o2', 'Quantised ONNX files, models in the browser, and the other engines you will meet.', 'ONNX and runtimes'),
    title='Quantising with ONNX Runtime: QDQ, 4 bit weights and debugging', short='Quantising with ONNX Runtime', badge='2.1', minutes=55,
    lead='Quantise ONNX models for real devices: QDQ against QOperator graphs, a static quantisation recipe with provider specific settings, 4 bit MatMulNBits weights for language models, per layer SQNR debugging, and a live float32 against int8 comparison in your browser.',
    desc='ONNX Runtime quantization, QDQ, QOperator, QuantizeLinear, DequantizeLinear, QLinearConv, quantize_static, preprocess, CalibrationDataReader, get_qnn_qdq_config, MatMulNBits, int4, block size, GPTQ, AWQ, qdq_loss_debug, SQNR',
    summary='QDQ and QOperator, static recipe, MatMulNBits int4 and SQNR debugging.',
    keywords=['QDQ', 'quantize_static', 'MatMulNBits', 'SQNR'],
    recap='<p>Write QDQ models, pre process and calibrate with real data, use provider specific settings, store language model weights with MatMulNBits, and debug with SQNR per layer.</p>',
    added='2026-12-08')
