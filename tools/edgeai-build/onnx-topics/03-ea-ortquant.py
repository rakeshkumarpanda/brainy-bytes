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
<h3>Two ways of marking a recipe</h3>
<p>You give a cook a recipe in which the amounts are in grams, and you want them to work with spoons. You can do this in two ways. Either you rewrite the recipe: &ldquo;3 spoons of sugar, 2 spoons of flour&rdquo;. Or you leave the recipe as it is and write in the margin: &ldquo;here convert to spoons&rdquo;, &ldquo;here back to grams&rdquo;. The second looks more complicated. But a cook with good scales can ignore the notes, and one with spoons follows them.</p>
<p>There are exactly these two ways for a quantised model in ONNX. You already know the numbers in them, scale and zero point. Here it is only about how they are written down.</p>
<p>The first is called QOperator. The normal step Conv is replaced by a special one, QLinearConv, which takes whole numbers and gives whole numbers. The second is called QDQ. The normal Conv stays. In front of it and behind it come small notes: Q for &ldquo;quantise&rdquo;, DQ for &ldquo;dequantise, so back again&rdquo;.</p>
{local('formats', 'It needs onnx and onnxruntime from your lab.')}
<p>The program makes both from the same network. In the QDQ version there are 7 DequantizeLinear, 5 QuantizeLinear and the old steps in between. It has 2,109 bytes. The QOperator version has 1,248 bytes and hardly any extra nodes. And at the bottom it says that the largest error is on average the same with both, 0.0042. No wonder, since the same rounding is described.</p>
<p>So why does one recommend the longer one?</p>
{viz('eaqdq')}
<p>The animation shows what happens when loading. The runtime sees DQ, Conv, Q in a row. It recognises: aha, whole numbers go in, whole numbers come out. It replaces all three with one fast program for whole numbers. So the notes in the margin disappear before anything is calculated.</p>
<p>Then take the second suggestion, a chip without such a program. It simply follows the notes: convert back, calculate with floating point numbers, convert again. This is slow, but it works, and the result is right. With QOperator such a chip would have had to give up, because it does not know the step QLinearConv.</p>
{versus('QOperator', 'QDQ (recommended)', [
    ('Integer operators like QLinearConv in the file', 'Float operators wrapped in QuantizeLinear and DequantizeLinear'),
    ('Only works where those operators exist', 'Each provider fuses the patterns it supports'),
    ('Smaller and simple for CPUs', 'Required by the QNN, TensorRT and OpenVINO style providers'),
    ('Hard to mix precisions', 'Easy to keep some layers in float')])}
<p>This is why nearly all the tools for NPUs want QDQ today. Each chip looks for the patterns that it knows. And if you want to keep one layer exact, you simply leave out the notes there.</p>
<p>Go through one value in the animation: 0.7 with a step of 0.02. 0.7 ÷ 0.02 = 35. Back: 35 × 0.02 = 0.7. Lucky, it fits exactly. With 0.71 it would be 35.5, rounded 36, back 0.72. The third suggestion has the value 2.0 with a step of 0.02. That would be 100, and it still fits, since int8 goes up to 127. The highest value that fits is 127 × 0.02 = 2.54.</p>
''', kw=['QDQ', 'QOperator', 'QuantizeLinear', 'DequantizeLinear', 'QLinearConv', 'QLinearMatMul', 'quantised graph format'])

K.lesson('recipe', 'A static quantisation recipe with ONNX Runtime', f'''
<h3>From beginning to end</h3>
<p>Now we do it for real, with the complete route. The task: a picture model with 25 megabytes is to become int8, for the NPU of a telephone.</p>
{steps('Static QDQ quantisation', [
    'Pre process: python -m onnxruntime.quantization.preprocess --input model.onnx --output model-pre.onnx',
    'Write a CalibrationDataReader that returns a few hundred real inputs, then None.',
    'Call quantize_static(model-pre.onnx, model-int8.onnx, reader, quant_format=QuantFormat.QDQ, per_channel=True).',
    'For the QNN provider use get_qnn_qdq_config(model, reader) and pass its result to quantize(...).',
    'Check accuracy against the float model and look at the file in Netron.'])}
<p>Step one, preparing. The tool tidies up and fills in the shapes. If you leave this out, it still works, but the quantiser does not see some tables in between and leaves them as floats. Afterwards you wonder why half has stayed large.</p>
<p>Step two, the reader. It is a tiny class with a function that hands out one example at each call and says None at the end. That is all. More important is what it hands out: 300 real pictures, prepared in exactly the same way as later in the app. If the app divides the brightness by 255 and you forget this here, then all the ranges are wrong by a factor of 255, and the model is useless. This is the most frequent mistake of all.</p>
<p>Step three is one line. Per channel should be switched on. You know the reason from the chapter on PTQ: each channel gets its own shoe size.</p>
<p>Step five, checking. Not with the 300 pictures from the calibration but with others. The model has seen the first ones already.</p>
{table(['Target', 'Activations', 'Weights', 'Format'], [
    ['CPU (x86 or Arm)', 'uint8', 'int8, per channel', 'QDQ or QOperator'],
    ['Qualcomm NPU (QNN)', 'uint8 or uint16', 'uint8 or int8, per channel', 'QDQ'],
    ['NVIDIA TensorRT', 'int8 (symmetric)', 'int8 (symmetric)', 'QDQ'],
    ['Intel OpenVINO', 'uint8', 'int8', 'QDQ'],
    ['No calibration data', 'Quantised at run time', 'int8', 'quantize_dynamic']])}
<h3>Why each chip wants something different</h3>
<p>Look at the table. It says uint8 for one, int8 for the other, symmetric here, not there. This is not malice. Every chip was built for certain numbers. With int8 without a zero point it saves a subtraction. With 16 bits for activations it is slower but more exact.</p>
<p>If you give it the wrong kind, one of two things happens. Either it refuses, that is the good case. Or it lets the layer run on the CPU, and you only notice because it is slow. So before you quantise, look up what your target wants. For Qualcomm there is a function that chooses the settings for you.</p>
{gotcha('Quantising a model that was not pre processed. Without shape information the quantiser may skip tensors or insert extra nodes, and the result can be slower than expected. Run the preprocess step first.')}
''', kw=['quantize_static', 'preprocess', 'quant_pre_process', 'CalibrationDataReader', 'per_channel', 'get_qnn_qdq_config', 'uint16 activations', 'activation type', 'weight type'])

K.lesson('int4', 'Four bit weights for language models', f'''
<h3>Books in boxes</h3>
<p>In a language model nearly everything is in large multiplications of tables, MatMul. The activations are small in comparison. So one leaves these exact and packs only the weights, with 4 bits each.</p>
<p>For this ONNX has a special step, MatMulNBits. The weights lie in small blocks, each with its own scale. When multiplying, a block is unpacked, used and forgotten again. So in the memory there is always only the small form.</p>
<p>You decide the size of the block. You know the trade from the chapter on language models: small blocks are more exact and need more space for the scales.</p>
{local('nbits', 'It needs onnx and onnxruntime. The weight is random, so real model weights may round with less error.')}
<p>Let us check the output. The original: 1,024 by 1,024 weights with 4 bytes each are 4,194,304 bytes, plus a little packaging. With 4 bits it would be an eighth, 524,288. In the output it says 655,595 for blocks of 32. The difference is about 131,000 bytes, and that is exactly 32,768 blocks with 4 bytes each for the scale. With blocks of 128 it is only a quarter of that, 32,768 bytes, and the file has 557,292.</p>
<p>And the error: 8.9 per cent with 32, 10.6 with 128. So four times larger blocks save 15 per cent of the space and cost a fifth more error. In the output the weights are random. With real ones the difference is usually larger, since outliers occur there.</p>
<h3>The easier way</h3>
<p>For a language model from Hugging Face you do not have to do any of this by hand. The package onnxruntime-genai has a model builder. You tell it the name of the model, the number of bits and the target, and it writes a finished folder with everything that is needed. It uses the same step inside. But now you know what is happening behind the button, and if the result is bad, you know which screws there are: the size of the blocks, the method, and which layers are left out.</p>
{see('edge-ai', 'ea-llmquant', 'Quantising language models', 'Compression 2.1 explains group wise scales, outliers, GPTQ and AWQ.')}
''', kw=['MatMulNBits', 'MatMulNBitsQuantizer', 'int4', 'block size', 'weight only quantisation', 'RTN', 'GPTQ', 'HQQ', 'AWQ', 'onnxruntime-genai', 'model builder'])

K.lesson('debug', 'Finding the layer that loses accuracy', f'''
<h3>The doctor with a stethoscope</h3>
<p>The quantised model is worse than expected. You could now try things at random. Or you listen to one layer after another.</p>
<p>For this there is a small tool in ONNX Runtime. It takes the original and the quantised version, compares every weight table and says how large the noise is in proportion to the music. You know the unit, decibels.</p>
{fx('Signal to quantisation noise ratio', 'SQNR = 10 &middot; log<sub>10</sub> ( ' + frac('&Sigma; x<sup>2</sup>', '&Sigma; (x - x&#770;)<sup>2</sup>') + ' ) dB', 'Every extra bit adds about 6 dB.', key=True)}
<p>Read the formula in words: the sum of the squares of the real values divided by the sum of the squares of the errors. Then the logarithm times 10. If the errors are a hundredth of the size, the squares are a ten-thousandth, and this gives 40 decibels. With errors of a tenth, 20.</p>
{local('debug', 'It needs onnx and onnxruntime from your lab.')}
<p>In the first line of the output there are three layers with 42.5, 23.6 and 45.0. You do not need to be a doctor to see who is ill. W2 is about 20 decibels below the others. So its errors are about ten times as large. In the program there is one single huge weight in this layer, which has stretched the step for all.</p>
<p>The second line shows the treatment, one scale per channel. W2 climbs to 38.8. The outlier now only spoils its own channel. The other two improve a little too.</p>
<h3>How to proceed</h3>
<p>First compare the weights. This takes seconds and needs no pictures. If one is far below the others, you have found it. If all are good, compare the activations, as described in the note. There the error may come from a range that was chosen badly during calibration.</p>
{note('Activation matching works the same way: create_activation_matching and compute_activation_error run the float and the quantised model on the same inputs and compare every intermediate tensor.', 'tip')}
<p>Then a remedy for the layer that you have found, in this order: per channel, another method for the range, 16 bits for this one layer, leaving it out completely. After each one measure the accuracy and stop as soon as it is good enough.</p>
<p>One more warning. A low value does not automatically mean harm. Some layers are robust. A layer with 25 decibels right at the beginning can ruin everything, and one with 20 in the middle may not matter. So always look at the final accuracy as well. The decibels tell you where to look, not what is true.</p>
''', kw=['qdq_loss_debug', 'SQNR', 'signal to quantisation noise ratio', 'decibels', 'layer wise error', 'create_weight_matching', 'compute_weight_error'])

K.lesson('live', 'Try it: float32 against int8 on your device', f'''
<h3>Now you do it yourself</h3>
<p>Until now it was theory and the output of programs that ran somewhere else. Here two real models are waiting for you, both made for this subject. They read handwritten digits, pictures of 8 by 8 dots.</p>
{browser('compare', 'float32 and int8 side by side', 'Runs both digit models with ONNX Runtime Web on this device. The first run downloads the runtime, about 15 MB.')}
<p>The first is the original with 9,986 bytes. The second is the int8 version with 4,096 bytes. When you press the button, your browser fetches the runtime, about 15 megabytes, and then both models. Everything is calculated on your device. You can switch off the internet afterwards, and it will still work.</p>
<h3>What you should look for</h3>
<p>First: do both give the same answer? With 450 test pictures both were right in 97.33 per cent of cases. So 438 out of 450. Second: how sure are they? You will see small differences, for instance 0.982 and 0.979. This is the rounding, visible to the naked eye. Third: the time.</p>
<p>And here a surprise awaits you. The int8 version will probably not be faster. It may even be slower. After everything that you have read, this seems wrong. But think about it. The model is so tiny that calculating takes almost no time. The conversion into whole numbers and back takes about as long. It is as if you took the lift for a single floor: waiting takes longer than walking.</p>
<p>With a model that is a thousand times larger, the conversion stays small, and the calculating dominates. There int8 wins clearly. So the lesson is: whether something is faster depends on the size. Rules of thumb apply to the usual case, and your own case may be a different one. This is why one measures.</p>
''', kw=['live demo', 'onnxruntime-web', 'int8 versus float32', 'accuracy check'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>quantize_dynamic on a model and check the size.</p>',
    '<p>Pre processing, calibration readers, QDQ versus QOperator, per channel.</p>',
    '<p>QNN and TensorRT settings, MatMulNBits for language models, qdq_loss_debug, mixed precision.</p>',
    '<p>New calibration and rounding methods, tensor level overrides, contributions to the quantiser.</p>')}
{grow('Quantise with one call.', 'Target providers and debug.', 'Design new methods.')}
{deep('why 6 dB per bit', '<p>One more bit doubles the number of levels, so each step and the rounding error halve. The error power then falls by four times, and 10 &middot; log<sub>10</sub>(4) is about 6.02 decibels.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The QDQ file has more nodes, so it must be slower.&rdquo; The nodes are notes for the runtime. When loading they are fused and disappear. What counts is what remains after loading. You can store the tidied graph and look at it.</p>
''', kw=['beginner', 'expert', 'mixed precision', 'tensor overrides'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the step 0.05 and the value 1.33. What does Q make of it? 1.33 ÷ 0.05 = 26.6, so 27. And DQ? 1.35. What is the largest value that int8 can store with this step? 127 × 0.05 = 6.35. Then use the live demo above, draw or choose five digits, and note down both confidences. If you find one in which the two models disagree, look at the picture. It will be one with which you hesitate as well.</p>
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
