# Chapter 9.1: taking a vision model out of the notebook. Latency, throughput and FPS maths, ONNX export and ONNX
# Runtime, TensorRT, OpenVINO, Core ML and LiteRT, Jetson and phones, quantization (FP16, INT8, scale and zero point,
# calibration), pruning, distillation, batching, Ultralytics export and a safe release checklist.
# Sources: docs.pytorch.org tutorial "Export a PyTorch model to ONNX" (dynamo=True, onnxruntime InferenceSession),
# onnxruntime.ai quantization docs (scale, zero point, static and dynamic, MinMax, Entropy, Percentile, QDQ),
# pypi.org: onnxruntime 1.32.0 (13 November 2026), openvino 2026.5.1 (9 December 2026, convert_model and compile_model),
# coremltools 9.0, ai-edge-litert 2.5.0 (17 December 2026), ultralytics 8.4.254 (22 December 2026),
# docs.ultralytics.com/modes/export (formats, quantize=8 with data, dynamic, batch), docs.nvidia.com TensorRT release notes
# (11.4.0 listed as latest, October 2026), developers.googleblog.com "TensorFlow Lite is now LiteRT" (4 September 2024),
# developers.google.com/edge/litert/migration, tomshardware.com on the Jetson Orin Nano Super (17 December 2024, 249 dollars,
# 67 sparse TOPS), blog.pypi.org Ultralytics attack analysis (11 December 2024), Hinton, Vinyals and Dean 2015 (distillation).
from cvkit import Kit, fx, fxs, frac, sqrt, mat, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab, local

K = Kit()

K.code('fps', r'''
# Frame budget: does the pipeline keep up with the camera?
camera_fps = int(input("Camera frames per second (try 30): "))
pre, model, post = 6.0, 22.0, 5.0          # milliseconds for resize, model and NMS plus drawing

budget = 1000 / camera_fps
latency = pre + model + post
print(f"budget per frame {budget:.1f} ms, latency {latency:.1f} ms")
print(f"one stage after another: {1000 / latency:.1f} FPS")
slowest = max(pre, model, post)
print(f"as a pipeline: {1000 / slowest:.1f} FPS (set by the slowest stage, {slowest} ms)")

for name, speedup in (("FP16", 2.0), ("INT8", 3.0)):
    m = model / speedup
    total = pre + m + post
    print(f"{name}: model {m:.1f} ms, total {total:.1f} ms, {1000 / total:.1f} FPS")
''', stdin='30\n')

K.code('int8', r'''
# Quantize floats to uint8 with a scale and zero point, then dequantize and measure the error
vals = [float(v) for v in input("Float values (try -1.2 -0.4 0 0.35 0.9 2.6): ").split()]

lo, hi = min(min(vals), 0.0), max(max(vals), 0.0)    # the range must include 0.0
scale = (hi - lo) / 255
zero = round(-lo / scale)
print("scale =", round(scale, 6), " zero point =", zero)

for x in vals:
    q = max(0, min(255, round(x / scale) + zero))
    back = scale * (q - zero)
    print(f"{x:7.3f} -> {q:3d} -> {back:7.4f}  error {abs(back - x):.4f}")
print("half a step is", round(scale / 2, 5), "so no error is larger than that")
''', stdin='-1.2 -0.4 0 0.35 0.9 2.6\n')

K.code('distill', r'''
# Knowledge distillation: soft targets from a teacher, softened by a temperature T
from math import exp, log

def softmax(z, T):
    e = [exp(v / T) for v in z]
    s = sum(e)
    return [v / s for v in e]

teacher = [6.0, 3.5, 1.0]          # logits for cat, dog, car from a big model
student = [4.0, 3.0, 2.0]          # logits from a small model
T = float(input("Temperature T (try 1, then 4): "))

pt, ps = softmax(teacher, T), softmax(student, T)
print("teacher soft targets:", [round(v, 3) for v in pt])
print("student:            ", [round(v, 3) for v in ps])
kl = sum(a * log(a / b) for a, b in zip(pt, ps))
print("KL(teacher || student) =", round(kl, 4), " times T squared =", round(kl * T * T, 4))
''', stdin='4\n')

L_ONNX = r'''
# Export a PyTorch model to ONNX and run it with ONNX Runtime (pip install torch torchvision onnx onnxscript onnxruntime)
import torch, torchvision, onnxruntime, numpy as np

model = torchvision.models.resnet18(weights="DEFAULT").eval()
example_inputs = (torch.randn(1, 3, 224, 224),)
onnx_program = torch.onnx.export(model, example_inputs, dynamo=True)   # the recommended exporter in the PyTorch tutorial
onnx_program.save("resnet18.onnx")

session = onnxruntime.InferenceSession("resnet18.onnx", providers=["CPUExecutionProvider"])
name = session.get_inputs()[0].name
out = session.run(None, {name: example_inputs[0].numpy()})[0]
with torch.no_grad():
    ref = model(example_inputs[0]).numpy()
print("largest difference from PyTorch:", float(np.abs(out - ref).max()))      # should be tiny, around 1e-5
'''

L_YOLO = r'''
# Export a YOLO model to several runtimes with Ultralytics (pip install ultralytics), checked December 2026
from ultralytics import YOLO

model = YOLO("yolo26n.pt")
model.export(format="onnx")                                  # yolo26n.onnx, runs almost anywhere
model.export(format="onnx", quantize=8, data="coco8.yaml")   # INT8, calibrated on a few images from the dataset
model.export(format="openvino")                              # Intel CPUs, GPUs and NPUs
model.export(format="coreml")                                # iPhone, iPad and Mac
model.export(format="litert")                                # Android and small devices (.tflite)
model.export(format="engine", quantize=16)                   # TensorRT FP16, run this on the NVIDIA machine that will serve it

onnx_model = YOLO("yolo26n.onnx")                            # exported models load back into the same API
print(onnx_model("https://ultralytics.com/images/bus.jpg")[0].boxes)
'''

L_RUNTIMES = r'''
# Three runtimes, one ONNX file.

# 1. TensorRT on an NVIDIA GPU or Jetson: build an engine with the trtexec tool that ships with TensorRT
#    trtexec --onnx=resnet18.onnx --saveEngine=resnet18_fp16.engine --fp16

# 2. OpenVINO on an Intel laptop (pip install openvino)
import openvino as ov
import numpy as np
core = ov.Core()
compiled = core.compile_model(ov.convert_model("resnet18.onnx"), "CPU")     # or "GPU" or "NPU" when present
x = np.random.rand(1, 3, 224, 224).astype(np.float32)
print(compiled({0: x})[0].shape)

# 3. LiteRT on Android or a Raspberry Pi (pip install ai-edge-litert), with a .tflite file
from ai_edge_litert.interpreter import Interpreter
it = Interpreter(model_path="yolo26n.tflite")
it.allocate_tensors()
inp, out = it.get_input_details()[0], it.get_output_details()[0]
it.set_tensor(inp["index"], np.zeros(inp["shape"], dtype=inp["dtype"]))
it.invoke()
print(it.get_tensor(out["index"]).shape)
'''

L_QUANT = r'''
# Dynamic INT8 quantization of an ONNX model with ONNX Runtime (from the ONNX Runtime quantization docs)
from onnxruntime.quantization import quantize_dynamic, QuantType

quantize_dynamic("resnet18.onnx", "resnet18.int8.onnx", weight_type=QuantType.QInt8)
# For CNNs the docs recommend static quantization instead: quantize_static with a CalibrationDataReader
# that feeds a few hundred real images, so activation ranges are measured once, ahead of time.
'''

L_TIME = r'''
# Measure latency properly: warm up, synchronise the GPU, and report percentiles, not one number
import time, statistics, torch, torchvision

model = torchvision.models.resnet18(weights="DEFAULT").eval().cuda().half()
x = torch.randn(1, 3, 224, 224, device="cuda").half()
with torch.no_grad():
    for _ in range(20):
        model(x)                                  # warm up: the first runs pick kernels and fill caches
    times = []
    for _ in range(200):
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        model(x)
        torch.cuda.synchronize()                  # GPU work is asynchronous, wait for it to finish
        times.append((time.perf_counter() - t0) * 1000)
times.sort()
print(f"p50 {statistics.median(times):.2f} ms, p95 {times[int(0.95 * len(times))]:.2f} ms, p99 {times[int(0.99 * len(times))]:.2f} ms")
'''

K.lesson('speed', 'Latency, throughput and the frame budget', f'''
<p>A model that scores well in a notebook is only half done. In a shop camera, a phone app or a factory line, it must also be fast, small, cheap to run and safe to update. This chapter is about that last mile. It starts with the numbers everyone argues about: how fast is fast?</p>
{table(['Word', 'Meaning', 'Example'], [
    ['Latency', 'Time for one input to go through, from start to finish', 'A selfie filter takes 12 ms per frame'],
    ['Throughput', 'How many inputs are finished per second', 'A server checks 900 product photos per second'],
    ['FPS', 'Frames per second, throughput for video', 'A 30 FPS camera sends a new frame every 33.3 ms'],
    ['Frame budget', 'The time you have before the next frame arrives', '1000 ÷ 30 = 33.3 ms, 1000 ÷ 60 = 16.7 ms'],
    ['p50, p95, p99', 'The latency that half, 95% or 99% of requests stay under', 'p50 of 20 ms but p99 of 90 ms means some users see a stutter']])}
{fxs(
    fx('Frames per second', 'FPS = ' + frac('1000', 'latency in ms'), 'For stages that run one after another. 25 ms per frame gives 40 FPS.', key=True),
    fx('Pipelined stages', 'FPS = ' + frac('1000', 'max(stage times)'), 'When decode, model and post processing run at the same time on different frames, the slowest stage sets the rate. The latency of each frame does not shrink.', key=True))}
{viz('fpsbudget')}
{code('fps')}
<h3>The model is not the only cost</h3>
<p>People quote "the model runs in 5 ms" and then wonder why the app runs at 20 FPS. Decoding a compressed camera frame, resizing it, copying it to the GPU, running NMS, drawing boxes and encoding the result all take time. Measure the whole loop. Speeding up the model from 22 ms to 11 ms only helps the total as much as the model was part of it.</p>
{steps('How to measure fairly', [
    'Use the real input size and the real hardware, not your laptop if the target is a phone.',
    'Warm up first: the first runs choose kernels and fill caches, and are slow.',
    'On a GPU, synchronise before reading the clock, because GPU work runs in the background.',
    'Time a few hundred runs and report p50 and p95 or p99, not the best run.',
    'Measure the end to end loop too, from camera frame to drawn result.'])}
{local('Timing a model properly on a GPU', L_TIME, 'python', 'torch.cuda.synchronize() waits for the GPU to finish. Without it you only measure how long it took to queue the work, which looks impressively fast and is wrong.')}
''', kw=['latency', 'throughput', 'FPS', 'frames per second', 'frame budget', 'p50', 'p95', 'p99', 'percentile', 'pipeline', 'warm up', 'synchronize', 'benchmark'])

K.lesson('export', 'Leaving the notebook: ONNX and ONNX Runtime', f'''
<p>PyTorch is wonderful for training, but you rarely want to ship the whole training framework inside a phone app or a camera. The usual first step is to <b>export</b> the trained network to a neutral file format, <b>ONNX</b> (Open Neural Network Exchange). An ONNX file is a graph of standard operations (convolution, ReLU, matrix multiply and so on) plus the weights. Many runtimes and tools can read it.</p>
{steps('What export does', [
    'Run the model once on an example input, and record every operation it performs.',
    'Write those operations and the trained weights into one .onnx file.',
    'Fix which input sizes are allowed. A fixed size such as 1 × 3 × 640 × 640 is fastest, a dynamic batch or size is more flexible.',
    'Check: run the same input through PyTorch and the exported file and compare outputs. Differences around 0.00001 are normal.'])}
<p><b>ONNX Runtime</b>, from Microsoft, runs ONNX files on CPUs, GPUs and phone chips. It uses <b>execution providers</b> to reach the hardware: the CPU provider everywhere, CUDA or TensorRT on NVIDIA GPUs, OpenVINO on Intel, Core ML on Apple devices. You keep the same file and choose the provider. As of December 2026 the onnxruntime package is at version 1.32.0.</p>
{setup('export tools', [
    ('Install', '<code>pip install torch torchvision onnx onnxscript onnxruntime</code>. Use <code>onnxruntime-gpu</code> instead for NVIDIA GPUs.'),
    ('Look inside', 'Open the .onnx file in the free Netron viewer to see every layer, its inputs and its shapes.'),
    ('Pin versions', 'Write the exact versions into requirements.txt, for example <code>onnxruntime==1.32.0</code>, so the same build gives the same results next month.')])}
{local('PyTorch to ONNX to ONNX Runtime', L_ONNX, 'python', 'The PyTorch tutorial recommends torch.onnx.export with dynamo=True. The last line checks that the exported model agrees with the original.')}
<h3>Ultralytics export</h3>
<p>For YOLO models, Ultralytics wraps all of this in one call. <code>model.export(format=...)</code> writes ONNX, TensorRT, OpenVINO, Core ML, LiteRT and many more formats, and the exported file loads back into the same YOLO API. As of December 2026 the Ultralytics docs use <code>quantize=16</code> for FP16 and <code>quantize=8</code> for INT8, with the older <code>half</code> and <code>int8</code> flags marked as deprecated.</p>
{local('One model, many formats', L_YOLO, 'python', 'INT8 export needs calibration data, here the tiny coco8 dataset. A TensorRT engine is tied to the GPU and TensorRT version it was built with, so build it on the machine that serves it.')}
{scene('a library that shipped a crypto miner', '<p>Ultralytics is one of the most downloaded computer vision packages on PyPI. In December 2024, versions 8.3.41, 8.3.42, 8.3.45 and 8.3.46 were found to contain malicious code, and security researchers reported that it installed a cryptocurrency miner on the computers that ran it. PyPI\'s own write up, published on 11 December 2024, explains that attackers first got code into the project\'s automated GitHub Actions build, and later used a leftover PyPI API token to publish more bad versions. The bad releases were removed. Anyone who had installed "the latest ultralytics" on a training server or a camera box during those days could have been running the miner. The lessons are plain deployment hygiene: pin exact versions, ideally with hashes, update on purpose after reading the release notes, and keep build systems locked down.</p>')}
''', kw=['export', 'ONNX', 'Open Neural Network Exchange', 'ONNX Runtime', 'execution provider', 'torch.onnx.export', 'dynamo', 'Netron', 'Ultralytics export', 'quantize', 'pin versions', 'supply chain'])

K.lesson('runtimes', 'Runtimes for every device: TensorRT, OpenVINO, Core ML and LiteRT', f'''
<p>Each chip maker has a runtime that knows its hardware best. They take a model (often ONNX), fuse layers together, pick the fastest kernels for that chip, and often lower the precision. The same network can run several times faster than in plain PyTorch.</p>
{table(['Runtime', 'Made by', 'Runs on', 'Notes (December 2026)'], [
    ['TensorRT', 'NVIDIA', 'NVIDIA GPUs and Jetson boards', 'Builds an engine for one GPU type, FP16, INT8 and lower. The release notes listed 11.4.0 as the latest in October 2026'],
    ['OpenVINO', 'Intel', 'Intel CPUs, integrated GPUs and NPUs', 'convert_model then compile_model for "CPU", "GPU" or "NPU". Version 2026.5.1'],
    ['Core ML', 'Apple', 'iPhone, iPad, Mac, using the Neural Engine, GPU and CPU', 'Convert with coremltools (9.0) or Ultralytics export'],
    ['LiteRT', 'Google', 'Android, small Linux boards, microcontrollers', 'The new name of TensorFlow Lite since September 2024, same .tflite files. Python package ai-edge-litert 2.5.0'],
    ['ONNX Runtime', 'Microsoft', 'Almost everything, through execution providers', 'A good default when you need one file for many targets']])}
<h3>Jetson boards and phones</h3>
<p>For cameras in shops, farms and robots, a small board sits next to the camera. NVIDIA\'s <b>Jetson</b> boards run full CUDA and TensorRT in a few watts to tens of watts. In December 2024 NVIDIA launched the Jetson Orin Nano Super developer kit at 249 dollars, quoted at 67 TOPS (with sparsity) and 8 GB of memory, drawing up to 25 watts at full speed. Phones have their own <b>NPUs</b> (neural processing units), reached through Core ML on Apple devices and LiteRT on Android. Running on the device keeps photos private, works without a network, and costs nothing per image.</p>
{fx('TOPS, honestly', 'TOPS = trillions of simple operations per second', 'A vendor number is a best case, often for INT8 and with sparsity. Your model reaches only a share of it, limited by memory speed and unsupported layers. Always measure your own model.', key=True)}
{local('TensorRT, OpenVINO and LiteRT from one ONNX file', L_RUNTIMES, 'python', 'trtexec is a command line tool that builds and times a TensorRT engine. OpenVINO can read ONNX directly. The LiteRT interpreter API kept the names of the old TensorFlow Lite interpreter.')}
{note('Not every layer exists in every runtime. A custom layer may silently fall back to the slow CPU path, or fail to convert. Check the conversion log, and compare outputs with the original model on real images, not just random noise.', 'warn')}
{lab('one model, three speeds', '<p>Export yolo26n to ONNX and OpenVINO on your laptop. Time 200 runs of each with the timing pattern from the first lesson, at image size 640 and then 320. Write down p50 and p95. Then run both on the same 20 photos and check that the boxes agree.</p>')}
''', kw=['TensorRT', 'trtexec', 'engine', 'OpenVINO', 'Core ML', 'coremltools', 'LiteRT', 'TensorFlow Lite', 'tflite', 'Jetson', 'Orin Nano', 'NPU', 'TOPS', 'edge AI', 'on device'])

K.lesson('quant', 'Quantization: FP16 and INT8', f'''
<p>Training uses 32 bit floating point numbers (FP32). For running a model, that is usually far more precision than needed. <b>Quantization</b> stores weights, and often activations, in fewer bits. Fewer bits means a smaller file, less memory traffic, and faster maths on chips that have special units for it.</p>
{table(['Format', 'Bytes per number', 'Typical use', 'Accuracy cost'], [
    ['FP32', '4', 'Training, reference results', 'None'],
    ['FP16 or BF16', '2', 'Default on GPUs and phones for running models', 'Usually none you can measure'],
    ['INT8', '1', 'Edge boards, phone NPUs, high volume servers', 'Small if calibrated well, can be large for sensitive layers'],
    ['INT4 and lower', '0.5', 'Mostly large language models', 'Needs special methods']])}
<h3>The maths of INT8</h3>
<p>INT8 maps a range of real numbers onto 256 whole numbers. Two numbers describe the mapping. The <b>scale</b> <i>s</i> is how much one integer step is worth. The <b>zero point</b> <i>z</i> is the integer that stands for 0.0. ONNX Runtime writes the mapping as x = s × (q − z), and makes sure 0.0 is represented exactly, because zero padding is everywhere in CNNs.</p>
{fxs(
    fx('Asymmetric (uint8, 0 to 255)', '<i>s</i> = ' + frac('max − min', '255') + ', &nbsp; <i>z</i> = round(−min ÷ <i>s</i>)', 'Fits the real range tightly. Good for activations after ReLU, which are never negative.', key=True),
    fx('Symmetric (int8)', '<i>s</i> = ' + frac('max |x|', '127') + ', &nbsp; <i>z</i> = 0', 'Simpler maths, common for weights.', key=True),
    fx('Quantize and dequantize', '<i>q</i> = clip(round(<i>x</i> ÷ <i>s</i>) + <i>z</i>), &nbsp; <i>x̂</i> = <i>s</i> (<i>q</i> − <i>z</i>)', 'The rounding error is at most <i>s</i> ÷ 2 for values inside the range.', key=True))}
{viz('quantint8')}
{code('int8')}
<h3>Calibration: choosing the range</h3>
<p>Weights are known, so their ranges are easy. Activations depend on the input, so their ranges are measured by running a few hundred real images through the model. This is <b>calibration</b>. Taking the plain minimum and maximum (MinMax) lets one rare bright pixel stretch the range and waste most of the 256 steps. Entropy and percentile methods clip rare extremes instead. <b>Static</b> quantization fixes these ranges ahead of time, <b>dynamic</b> quantization measures them for every input at run time. The ONNX Runtime docs recommend static for CNNs and dynamic for RNNs and transformers.</p>
{table(['Method', 'What you need', 'When to use'], [
    ['Post training quantization (PTQ)', 'The trained model and a few hundred calibration images', 'First try, usually good for INT8 CNNs'],
    ['Quantization aware training (QAT)', 'Training code: fake quantization is simulated during fine tuning', 'When PTQ loses too much accuracy'],
    ['Per channel scales', 'A separate scale for each output channel of a conv layer', 'Almost always for weights, it is much more accurate than one scale per layer']])}
{local('Quantizing with ONNX Runtime', L_QUANT, 'python', 'quantize_dynamic needs no data. quantize_static needs a CalibrationDataReader that yields real, preprocessed images in the same format as at run time.')}
{note('Calibrate with images like the ones the product will see: night and day, indoor and outdoor. A model calibrated only on bright photos can lose a lot of accuracy at night.', 'warn')}
''', kw=['quantization', 'FP32', 'FP16', 'BF16', 'INT8', 'scale', 'zero point', 'asymmetric', 'symmetric', 'calibration', 'MinMax', 'entropy', 'percentile', 'static quantization', 'dynamic quantization', 'PTQ', 'QAT', 'per channel'])

K.lesson('compress', 'Pruning and distillation', f'''
<p>Quantization keeps the network and shrinks its numbers. Two other ideas change the network itself.</p>
<h3>Pruning</h3>
<p>After training, many weights are close to zero and contribute little. <b>Magnitude pruning</b> sets the smallest ones to exactly zero, then fine tunes the network for a while so the rest can make up for them. It is usually done in a few rounds, a little at a time.</p>
{table(['Pattern', 'What is removed', 'Real speed up?'], [
    ['Unstructured', 'Any single weight, the smallest anywhere', 'The file compresses well, but most hardware still does the multiplications with zeros'],
    ['2:4 structured', 'Exactly 2 of every 4 neighbouring weights', 'Yes on NVIDIA GPUs with sparse tensor cores, which skip the zeros'],
    ['Channel or filter pruning', 'Whole output channels of a layer', 'Yes on any hardware, the layer really becomes narrower, but accuracy drops faster']])}
{viz('prunemag')}
<h3>Distillation</h3>
<p><b>Knowledge distillation</b> (Hinton, Vinyals and Dean, 2015) trains a small <b>student</b> network to copy a large <b>teacher</b>. The trick is to learn from the teacher\'s full set of probabilities, not just the right answer. A teacher that says "cat 0.80, dog 0.18, car 0.02" teaches that cats look a bit like dogs and nothing like cars. Dividing the logits by a temperature <i>T</i> above 1 softens these probabilities so the small ones become visible.</p>
{fxs(
    fx('Softened probabilities', '<i>p</i><sub><i>i</i></sub> = ' + frac('exp(<i>z</i><sub><i>i</i></sub> ÷ <i>T</i>)', 'Σ<sub><i>j</i></sub> exp(<i>z</i><sub><i>j</i></sub> ÷ <i>T</i>)'), 'T = 1 is the normal SoftMax. Larger T spreads the probability out.', key=True),
    fx('Distillation loss', '<i>L</i> = α · CE(<i>y</i>, <i>p</i><sub>s</sub>) + (1 − α) · <i>T</i>² · KL(<i>p</i><sub>t</sub><sup>(T)</sup> ‖ <i>p</i><sub>s</sub><sup>(T)</sup>)', 'Mix the usual label loss with matching the teacher. The T² keeps the size of the gradients comparable when T changes.', key=True))}
{code('distill')}
{deep('which one first?', '<p>A practical order: start with a model family that already comes in small sizes (a nano or small YOLO, a MobileNet or EfficientNet), export to FP16, then try INT8 with calibration. Only if that is still too slow or too big, try pruning or train a distilled student. Each step needs a fresh accuracy check on your own validation set, because each can quietly cost a few points.</p>')}
''', kw=['pruning', 'magnitude pruning', 'unstructured', 'structured sparsity', '2:4 sparsity', 'channel pruning', 'fine tuning', 'knowledge distillation', 'teacher', 'student', 'temperature', 'soft targets', 'KL divergence'])

K.lesson('serving', 'Batching, serving and a safe release', f'''
<p>On a server, images arrive from many users at once. Running them one by one wastes the GPU, because every run has a fixed start up cost. <b>Batching</b> groups several images into one run. Throughput goes up a lot, but each image now waits for its batch, so latency goes up too. Inference servers such as NVIDIA Triton do <b>dynamic batching</b>: they collect requests for a few milliseconds and run whatever has arrived together.</p>
{fx('A simple batch model', 'latency(<i>b</i>) = <i>t</i><sub>fixed</sub> + <i>b</i> · <i>t</i><sub>image</sub>, &nbsp; throughput = ' + frac('<i>b</i>', 'latency(<i>b</i>)'), 'With 8 ms fixed and 1.5 ms per image, batch 1 gives 105 images per second and batch 16 gives 500, while latency rises from 9.5 ms to 32 ms.', key=True)}
{viz('batchtput')}
{table(['Where the model runs', 'Usually optimise for', 'Typical setup'], [
    ['Live camera on a Jetson', 'Latency and steady FPS', 'Batch 1, TensorRT FP16 or INT8, pipelined decode and NMS'],
    ['Phone app', 'Latency, battery, app size', 'Core ML or LiteRT, FP16 or INT8, small model'],
    ['Photo upload service', 'Throughput and cost per image', 'Dynamic batching on a GPU server'],
    ['Overnight video archive search', 'Throughput only', 'Big batches, many GPUs, no latency target']])}
<h3>A release checklist</h3>
{steps('Before you ship a new model', [
    'Accuracy: compare the exported, quantized model with the original on your own validation set, per class and in hard conditions such as night.',
    'Speed: measure p50 and p95 latency and FPS on the real device, end to end.',
    'Fairness: check accuracy separately for the groups and places the product will serve, not just the average.',
    'Reproducible: pin library versions and record the model file hash.',
    'Roll out slowly: run the new model on a small share of traffic or in shadow mode first, and keep the old one ready.',
    'Monitor: watch confidence scores and input statistics over time. A new camera or season can quietly lower accuracy (data drift).'])}
{ladder(
    '<p>A model must be fast enough for the camera, small enough for the device and checked before it is used. We save it in a format other programs can read, make its numbers smaller, and measure how fast it runs on the real machine.</p>',
    '<p>FPS = 1000 ÷ latency, or 1000 ÷ the slowest stage when pipelined. Export to ONNX, then run with ONNX Runtime, TensorRT, OpenVINO, Core ML or LiteRT. INT8 uses q = round(x ÷ s) + z with s = (max − min) ÷ 255. Batching raises throughput b ÷ (t<sub>fixed</sub> + b·t<sub>image</sub>) at the cost of latency.</p>',
    '<p>Static INT8 needs calibration (MinMax, entropy, percentile), per channel weight scales and sometimes QAT. Structured 2:4 sparsity maps to sparse tensor cores, unstructured sparsity rarely speeds up dense hardware. Distillation matches T-softened teacher probabilities with a T² weighted KL term. Report tail latency and check accuracy per class after every conversion.</p>',
    '<p>Research and engineering directions include mixed precision search, FP8 and INT4 for vision transformers, hardware aware neural architecture search, compiler stacks that fuse whole graphs, on device training, energy per inference as a metric, and monitoring for drift and bias after release.</p>')}
''', kw=['batching', 'dynamic batching', 'Triton', 'serving', 'throughput', 'latency', 'cost per image', 'release checklist', 'shadow mode', 'canary', 'monitoring', 'data drift', 'fairness check'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A camera sends 30 frames per second. How long is the budget for each frame?', ['3 ms', 'About 33.3 ms', '30 ms', '300 ms'], 1,
       '1000 ÷ 30.', '1000 ms ÷ 30 frames ≈ 33.3 ms per frame.')
K.quiz('e', 'What is ONNX?', ['A camera', 'A neutral file format for trained networks that many runtimes can read', 'A training dataset', 'A GPU'], 1,
       'Open Neural Network Exchange.', 'ONNX stores the graph of operations and the weights so the model can leave PyTorch.')
K.quiz('e', 'How many bytes does one INT8 number use, compared with FP32?', ['1 instead of 4', '2 instead of 4', '4 instead of 8', 'The same'], 0,
       '8 bits.', 'INT8 is 8 bits, 1 byte. FP32 is 32 bits, 4 bytes, so the model becomes about 4 times smaller.')
K.quiz('e', 'Which runtime is made for NVIDIA GPUs and Jetson boards?', ['Core ML', 'TensorRT', 'LiteRT', 'OpenVINO'], 1,
       'NVIDIA\'s own.', 'TensorRT builds optimised engines for NVIDIA hardware.')
K.quiz('m', 'Why must you call torch.cuda.synchronize() when timing a GPU model?', ['To clear memory', 'GPU work runs in the background, so without waiting you only time how long it took to queue the work', 'To make it faster', 'It is not needed'], 1,
       'Asynchronous.', 'Kernel launches return at once. Synchronising waits for the GPU to finish before the clock is read.')
K.quiz('m', 'What does the zero point in INT8 quantization stand for?', ['The smallest weight', 'The integer that represents 0.0 exactly', 'The scale', 'The number of bits'], 1,
       'Zero must be exact.', 'x = s(q − z), so q = z gives x = 0. Exact zero matters for padding and ReLU.')
K.quiz('m', 'What is calibration in static quantization?', ['Training again from scratch', 'Running a few hundred real images through the model to measure activation ranges', 'Checking the camera focus', 'Choosing the batch size'], 1,
       'Measure ranges ahead of time.', 'Activations depend on the input, so their ranges are measured once on representative data.')
K.quiz('m', 'Stages take 6, 22 and 5 ms. Run as a pipeline, about how many FPS do you get?', ['30', 'About 45', '100', '200'], 1,
       'The slowest stage.', '1000 ÷ 22 ≈ 45 FPS. Each frame still takes 33 ms end to end.')
K.quiz('h', 'Why does unstructured pruning often give no speed up on a GPU?', ['It removes too much', 'Scattered zeros are still multiplied by dense hardware, unless a pattern such as 2:4 lets the hardware skip them', 'It makes the model bigger', 'GPUs cannot load pruned models'], 1,
       'Where are the zeros?', 'Random zeros do not change the dense maths. Structured patterns or removed channels do.')
K.quiz('h', 'In knowledge distillation, why use a temperature T above 1?', ['To train faster', 'It softens the teacher\'s probabilities so the small ones, which carry knowledge about similar classes, become visible', 'To make the student bigger', 'To remove the labels'], 1,
       'Dark knowledge.', 'Dividing logits by T spreads probability, so "a cat looks a bit like a dog" shows up in the targets.')
K.quiz('x', 'Batching from 1 to 16 raises throughput from 105 to 500 images per second. What usually happens to latency?', ['It falls', 'It rises, each image waits for and shares a bigger run', 'It stays the same', 'It becomes zero'], 1,
       'Bigger runs take longer.', 'With 8 ms fixed plus 1.5 ms per image, latency goes from 9.5 ms to 32 ms.')
K.quiz('x', 'One huge outlier stretches an activation range from [−1, 3] to [−1, 40]. What happens with MinMax INT8 calibration?', ['Nothing', 'The scale grows about 10 times, so normal values get only a few integer steps and lose detail', 'The zero point becomes negative', 'The model becomes FP16'], 1,
       'Scale = range ÷ 255.', 'The range grows from 4 to 41, so each step is about 10 times wider. Percentile or entropy calibration clips such outliers.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A model takes 25 ms per frame, one stage after another. How many FPS is that?', '40', 'FPS = 1000 ÷ latency.',
       ['Latency is 25 ms.', '1000 ÷ 25.', eq('40 FPS')], check=40)
K.calc('e', 'What is the frame budget for a 60 FPS camera, in ms? Give one decimal.', '16.7', '1000 ÷ 60.',
       ['One second is 1000 ms.', '1000 ÷ 60 = 16.67.', eq('≈ 16.7 ms per frame')], check=1000 / 60, tol=0.06)
K.calc('e', 'An FP32 model file is 100 MB. About how big is it in INT8?', '25', '4 bytes become 1 byte.',
       ['FP32 uses 4 bytes per weight, INT8 uses 1.', '100 ÷ 4.', eq('25 MB')], check=25)
K.calc('m', 'Stages take 6, 22 and 5 ms. What is the end to end latency, and what FPS do you get when they run one after another? Give the FPS to one decimal.', '30.3', '1000 ÷ total.',
       ['Total latency: 6 + 22 + 5 = 33 ms.', '1000 ÷ 33 = 30.30.', eq('≈ 30.3 FPS')], check=1000 / 33, tol=0.06)
K.calc('m', 'Asymmetric uint8 for the range −1.2 to 2.6. What is the scale? Give five decimals.', '0.01490', '(max − min) ÷ 255.',
       ['max − min = 2.6 − (−1.2) = 3.8.', '3.8 ÷ 255.', eq('s ≈ 0.01490')], check=3.8 / 255, tol=0.000006)
K.calc('m', 'Same range. What is the zero point z = round(−min ÷ s)?', '81', '1.2 ÷ 0.0149.',
       ['−min = 1.2.', '1.2 ÷ 0.014902 ≈ 80.53.', eq('round(80.53) = 81')], check=81)
K.calc('m', 'With s = 0.02 and z = 100, what integer q stores x = 0.5?', '125', 'q = round(x ÷ s) + z.',
       ['0.5 ÷ 0.02 = 25.', 'Add the zero point.', eq('q = 25 + 100 = 125')], check=125)
K.calc('h', 'With s = 0.02 and z = 100, what real value does q = 90 stand for?', '-0.2', 'x = s(q − z).',
       ['q − z = 90 − 100 = −10.', 'Multiply by the scale.', eq('x = 0.02 × (−10) = −0.2')], check=-0.2, tol=1e-9)
K.calc('h', 'Symmetric int8 for weights with max |w| = 0.635. What is the scale?', '0.005', 'max |w| ÷ 127.',
       ['The range is −0.635 to 0.635.', '0.635 ÷ 127.', eq('s = 0.005')], check=0.005, tol=1e-9)
K.calc('h', 'Batch latency is 8 ms + 1.5 ms per image. What is the throughput at batch 16, in images per second?', '500', '16 ÷ latency.',
       ['Latency: 8 + 1.5 × 16 = 32 ms.', '16 images in 0.032 s.', eq('16 ÷ 0.032 = 500 images per second')], check=500, tol=1e-6)
K.calc('x', 'A layer has 1,000,000 weights. 2:4 sparsity keeps 2 of every 4. How many weights are left?', '500000', 'Half are kept.',
       ['In every group of 4, 2 stay.', '1,000,000 × 2 ÷ 4.', eq('500,000 weights')], check=500000)
K.calc('x', 'A server must handle 600 images per second. One GPU at batch 8 takes 20 ms per batch. How many GPUs are needed?', '2', 'Throughput per GPU first.',
       ['One GPU: 8 images ÷ 0.020 s = 400 images per second.', '600 ÷ 400 = 1.5.', eq('round up: 2 GPUs'), 'Always leave headroom for traffic peaks.'], check=2)

# ---------------------------------------------------------------- assignments
K.assign('fps_calc', 'e', 'Frames per second from stage times',
         '<p>Write <code>fps(stages, pipelined)</code>. <code>stages</code> is a list of stage times in ms. If <code>pipelined</code> is False return 1000 ÷ sum, otherwise 1000 ÷ max. Round to 1 decimal.</p>',
         '''
def fps(stages, pipelined):
    # your code here
    pass
''', [('fps([6, 22, 5], False)', 30.3), ('fps([6, 22, 5], True)', 45.5), ('fps([10], True)', 100.0)],
         '''
def fps(stages, pipelined):
    t = max(stages) if pipelined else sum(stages)
    return round(1000 / t, 1)
''', 'Pick the total or the slowest stage, then divide 1000 by it.',
         '<p>Pipelining raises FPS but not the time each frame takes. For a robot that must react fast, latency can matter more than FPS.</p>')
K.assign('quantize_u8', 'm', 'Scale and zero point',
         '<p>Write <code>qparams(lo, hi)</code> for asymmetric uint8. First widen the range to include 0 (lo = min(lo, 0), hi = max(hi, 0)). Return <code>(scale, zero_point)</code> with scale = (hi − lo) ÷ 255 rounded to 6 decimals and zero_point = round(−lo ÷ scale) using the unrounded scale.</p>',
         '''
def qparams(lo, hi):
    # your code here
    pass
''', [('qparams(-1.2, 2.6)', (0.014902, 81)), ('qparams(0.5, 2.55)', (0.01, 0)), ('qparams(-2.55, 0)', (0.01, 255))],
         '''
def qparams(lo, hi):
    lo, hi = min(lo, 0.0), max(hi, 0.0)
    s = (hi - lo) / 255
    return (round(s, 6), round(-lo / s))
''', 'Widen the range first, then the scale, then the zero point.',
         '<p>The second test starts at 0.5, but the range is widened to start at 0 so that 0.0 is exact. Activations after ReLU look like this, and their zero point is 0.</p>')
K.assign('fake_quant', 'm', 'Quantize and dequantize',
         '<p>Write <code>fake_quant(x, s, z)</code> that returns s × (q − z) rounded to 4 decimals, where q = round(x ÷ s) + z clipped to 0 to 255.</p>',
         '''
def fake_quant(x, s, z):
    # your code here
    pass
''', [('fake_quant(0.5, 0.02, 100)', 0.5), ('fake_quant(0.513, 0.02, 100)', 0.52), ('fake_quant(5.0, 0.02, 100)', 3.1), ('fake_quant(-3.0, 0.02, 100)', -2.0)],
         '''
def fake_quant(x, s, z):
    q = max(0, min(255, round(x / s) + z))
    return round(s * (q - z), 4)
''', 'Divide, round, add z, clip, then go back.',
         '<p>The last two tests are clipped: 5.0 is above the largest value this mapping can hold (3.1) and −3.0 below the smallest (−2.0). Quantization aware training uses exactly this fake quantize step inside the network.</p>')
K.assign('batch_plan', 'h', 'Choose a batch size',
         '<p>Write <code>best_batch(fixed, per, limit)</code>. Try batch sizes 1, 2, 4, 8, 16, 32 with latency = fixed + per × b. Return the largest batch whose latency is at most <code>limit</code>, or 0 if none fits.</p>',
         '''
def best_batch(fixed, per, limit):
    # your code here
    pass
''', [('best_batch(8, 1.5, 40)', 16), ('best_batch(8, 1.5, 15)', 4), ('best_batch(20, 1, 10)', 0), ('best_batch(1, 0.5, 100)', 32)],
         '''
def best_batch(fixed, per, limit):
    best = 0
    for b in (1, 2, 4, 8, 16, 32):
        if fixed + per * b <= limit:
            best = b
    return best
''', 'Loop over the sizes and remember the last one that fits.',
         '<p>The largest batch that meets the latency limit gives the best throughput for that limit. Real servers measure this curve on the real GPU instead of assuming a straight line.</p>')

K.must('Speed numbers', 'FPS = 1000 ÷ latency (ms), or 1000 ÷ slowest stage when pipelined. Budget at 30 FPS is 33.3 ms. Warm up, synchronise, report p50 and p95, and time the whole loop.')
K.must('Export and runtimes', 'PyTorch to ONNX (torch.onnx.export, dynamo=True), then ONNX Runtime with an execution provider, TensorRT on NVIDIA, OpenVINO on Intel, Core ML on Apple, LiteRT on Android. Ultralytics does it with model.export(format=...). Pin versions.')
K.must('INT8 maths', 'Asymmetric: s = (max − min) ÷ 255, z = round(−min ÷ s), q = round(x ÷ s) + z, x̂ = s(q − z). Symmetric: s = max|x| ÷ 127, z = 0. Calibrate on real images, static for CNNs.')
K.must('Pruning and distillation', 'Magnitude pruning zeros small weights, 2:4 and channel patterns give real speed. Distillation trains a student on teacher probabilities softened by T, with a T² weighted KL term.')
K.must('Serving', 'Batching raises throughput b ÷ (fixed + b × per) and raises latency. Check accuracy, speed and fairness on the real device, roll out slowly and monitor for drift.')

T = K.topic(
    slug='cv-deployment', topic='deployment', step=(9, 'Ship it responsibly', 'cv-production', 'Take a model out of the notebook: make it small and fast for phones and servers, check that it is fair, and explain what it looked at.', 'Pro'),
    title='Shipping a vision model: export, speed and quantization', short='Deployment and optimisation', badge='9.1', minutes=60, added='2026-12-24',
    lead='Work out frame budgets and FPS, measure latency the right way, export to ONNX and run with ONNX Runtime, TensorRT, OpenVINO, Core ML and LiteRT, quantize to FP16 and INT8 with real scale and zero point maths, prune and distil, and pick batch sizes for servers.',
    desc='Latency, throughput, FPS and percentiles, timing on GPUs, ONNX export and ONNX Runtime execution providers, Ultralytics export, supply chain safety, TensorRT, OpenVINO, Core ML, LiteRT, Jetson and phone NPUs, FP16 and INT8 quantization, scale and zero point, calibration, PTQ and QAT, pruning and 2:4 sparsity, knowledge distillation, batching and a release checklist.',
    summary='FPS and latency maths, ONNX and ONNX Runtime, TensorRT, OpenVINO, Core ML and LiteRT, INT8 quantization, pruning, distillation and batching.',
    keywords=['deployment', 'latency', 'throughput', 'FPS', 'ONNX', 'ONNX Runtime', 'TensorRT', 'OpenVINO', 'Core ML', 'LiteRT', 'quantization', 'INT8', 'pruning', 'distillation', 'batching'],
    recap='<p>A deployed model lives inside a frame budget, so measure the whole loop with percentiles. Export to ONNX and let a hardware runtime such as TensorRT, OpenVINO, Core ML or LiteRT optimise it. Quantization maps floats to integers with a scale and a zero point, calibrated on real images, while pruning and distillation shrink the network itself. Batching trades latency for throughput, and every conversion needs a fresh check of accuracy, speed and fairness before a careful rollout.</p>')
