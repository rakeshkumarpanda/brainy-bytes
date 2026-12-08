# ONNX and runtimes 2.3: the other runtimes. Checked on 2026-12-08 against PyPI release data (executorch 1.6.0 on
# 4 November 2026, ai-edge-litert 2.4.1 on 26 November 2026, openvino 2026.5.0 on 30 November 2026, tensorrt 11.5.0.63
# on 17 November 2026, coremltools 9.0, ncnn 1.0.20261020), the ExecuTorch docs (torch.export, to_edge_transform_and_lower,
# XnnpackPartitioner, .pte files, executorch.runtime.Runtime, backends XNNPACK, Core ML, MPS, Vulkan, QNN, Arm Ethos-U,
# 1.0 general availability in October 2025), Google's LiteRT pages (TensorFlow Lite renamed LiteRT in September 2024,
# ai_edge_litert.interpreter, LiteRT-LM for language models), Apple's Core ML and WWDC26 Core AI sessions, the OpenVINO,
# TensorRT, llama.cpp (GGUF), MLC LLM, ncnn and MNN project pages, and Microsoft Learn on Windows ML. The ExecuTorch
# program below was run for real with executorch 1.6.0 and torch 2.15.0 when this page was built.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, stack

chapter('ea-runtimes')
K = Kit()

K.code('pte', r'''
# Export a PyTorch model to ExecuTorch with the XNNPACK backend, save a .pte file, then run it with the ExecuTorch runtime
import os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import torch
from executorch.exir import to_edge_transform_and_lower
from executorch.backends.xnnpack.partition.xnnpack_partitioner import XnnpackPartitioner
from executorch.runtime import Runtime

class Tiny(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.conv = torch.nn.Conv2d(3, 8, 3, padding=1)
        self.fc = torch.nn.Linear(8, 4)
    def forward(self, x):
        return self.fc(torch.relu(self.conv(x)).mean(dim=(2, 3)))

torch.manual_seed(0)
model = Tiny().eval()
x = torch.randn(1, 3, 32, 32)
exported = torch.export.export(model, (x,))                        # 1. capture the graph
program = to_edge_transform_and_lower(exported, partitioner=[XnnpackPartitioner()]).to_executorch()   # 2. lower
with open("tiny.pte", "wb") as f:                                   # 3. save
    f.write(program.buffer)
print("tiny.pte:", os.path.getsize("tiny.pte"), "bytes")

method = Runtime.get().load_program("tiny.pte").load_method("forward")   # 4. run, as the phone runtime would
out = method.execute([x])[0]
print("ExecuTorch:", out.numpy().round(4))
print("PyTorch:   ", model(x).detach().numpy().round(4))
print("same answer:", torch.allclose(out, model(x), atol=1e-4))
''', long=True)

K.code('pick', r'''
# A first guess at the runtime for a job, from the target and the kind of model
def pick(target, model):
    if model == "llm":
        return {"android": "LiteRT-LM or llama.cpp", "ios": "Core ML or llama.cpp / MLC LLM",
                "pc": "llama.cpp, ONNX Runtime GenAI or Windows ML", "browser": "Transformers.js or WebLLM",
                "jetson": "TensorRT-LLM or llama.cpp"}.get(target, "llama.cpp")
    return {"android": "LiteRT, ExecuTorch or ONNX Runtime", "ios": "Core ML or ExecuTorch",
            "pc": "ONNX Runtime or Windows ML, OpenVINO on Intel", "browser": "ONNX Runtime Web",
            "jetson": "TensorRT", "microcontroller": "LiteRT for Microcontrollers or ExecuTorch on Arm Ethos-U"}.get(target, "ONNX Runtime")

for t, m in [("android", "vision"), ("ios", "vision"), ("pc", "llm"), ("jetson", "vision"), ("microcontroller", "vision"), ("browser", "llm")]:
    print(f"{t:16s} {m:7s} -> {pick(t, m)}")
''')

LITERT = r'''
import numpy as np
from ai_edge_litert.interpreter import Interpreter     # pip install ai-edge-litert

interp = Interpreter(model_path="model.tflite")
interp.allocate_tensors()
inp = interp.get_input_details()[0]
out = interp.get_output_details()[0]
interp.set_tensor(inp["index"], np.zeros(inp["shape"], dtype=inp["dtype"]))
interp.invoke()
print(interp.get_tensor(out["index"]))
'''

K.lesson('map', 'A map of edge runtimes', f'''
{talk('ONNX Runtime is one engine among many. Each phone maker, chip maker and framework has its own, tuned for its hardware. You do not need to learn them all, but you should know which one each job usually ends up on. A simple rule: use the runtime closest to your target hardware when you need the last bit of speed or battery, and a cross platform one when you ship to many devices.')}
{stack([
    ('LiteRT (formerly TensorFlow Lite)', 'Google’s on device runtime for .tflite models on Android, iOS, Linux and microcontrollers. Renamed in September 2024. LiteRT-LM runs language models.', 'Android apps, TensorFlow and JAX models, tiny devices'),
    ('ExecuTorch', 'PyTorch’s on device runtime. Exports with torch.export to a .pte file. Backends: XNNPACK, Core ML, MPS, Vulkan, Qualcomm QNN, Arm Ethos-U. 1.0 in October 2025.', 'PyTorch models on phones, wearables and microcontrollers'),
    ('Core ML (and Core AI)', 'Apple’s framework that runs models on the Neural Engine, GPU and CPU. Convert with coremltools. Apple announced Core AI at WWDC26 as the next step for neural networks.', 'iPhone, iPad, Mac, Vision Pro apps'),
    ('ONNX Runtime and Windows ML', 'Cross platform engine for ONNX files. Windows ML ships it with Windows and fetches the right provider per PC.', 'Many platforms with one file, Windows PCs'),
    ('TensorRT', 'NVIDIA’s compiler and runtime that builds a tuned engine for one GPU.', 'Jetson robots, cars, NVIDIA PCs and servers'),
    ('OpenVINO', 'Intel’s toolkit for Intel CPUs, GPUs and NPUs. Reads ONNX and PyTorch.', 'Intel PCs and edge boxes'),
    ('llama.cpp, MLC LLM', 'Engines for language models. llama.cpp uses GGUF files and runs on CPUs and GPUs everywhere. MLC compiles models with Apache TVM.', 'Local chat models on laptops and phones'),
    ('ncnn, MNN', 'Light engines from Tencent and Alibaba, popular in Chinese mobile apps.', 'Small binaries for Android and iOS')])}
{viz('earuntime')}
''', kw=['LiteRT', 'TensorFlow Lite', 'ExecuTorch', 'Core ML', 'Core AI', 'TensorRT', 'OpenVINO', 'llama.cpp', 'MLC LLM', 'ncnn', 'MNN', 'Windows ML', 'runtime choice'])

K.lesson('executorch', 'ExecuTorch: PyTorch to a phone', f'''
{talk('ExecuTorch is the way PyTorch reaches small devices. You capture the model with torch.export, which gives a clean graph. Then to_edge_transform_and_lower converts it to the Edge dialect and hands the parts a backend supports, here XNNPACK for Arm and x86 CPUs, to that backend. to_executorch makes the final program, and you write its buffer to a .pte file. On the phone, a small C++ runtime of a few hundred kilobytes loads the .pte and runs it. The program below did all of this for real, and then ran the .pte with the ExecuTorch Python runtime to check it gives the same answer as PyTorch.')}
{local('pte', 'It needs executorch 1.6.0 with torch 2.15.0: uv pip install executorch. It takes about a minute.')}
{steps('The ExecuTorch path', [
    '<b>Export</b>: torch.export.export(model, (x,)) captures the graph.',
    '<b>Lower</b>: to_edge_transform_and_lower(..., partitioner=[XnnpackPartitioner()]) sends supported parts to the backend. Use the Core ML or QNN partitioner for the Apple or Qualcomm NPU.',
    '<b>Package</b>: to_executorch() and write .buffer to model.pte.',
    '<b>Run</b>: the C++ runtime, or the Android (Java and Kotlin) and iOS (Swift) wrappers, load the .pte in the app.'])}
''', kw=['ExecuTorch', '.pte', 'torch.export', 'to_edge_transform_and_lower', 'XnnpackPartitioner', 'Edge dialect', 'backend delegate'])

K.lesson('litert', 'LiteRT, Core ML and the platform runtimes', f'''
{talk('On Android, LiteRT is built into many Google apps and Play services. A .tflite file is a flat buffer that the interpreter maps straight from storage, and delegates send work to the GPU or NPU. Models from PyTorch reach LiteRT through Google’s converter tools, and models from TensorFlow and JAX convert directly. On Apple devices, Core ML runs .mlpackage models and decides per layer whether the Neural Engine, GPU or CPU is best. coremltools converts PyTorch models and can quantise and palettise weights. Platform runtimes often give the best battery life, because the phone maker tunes them for its own chips.')}
{show('run_litert.py', LITERT, {2: 'The LiteRT package for Python, version 2.4.1 in November 2026.', 4: 'Loads the .tflite flat buffer.', 5: 'Plans memory for every tensor once.', 8: 'Copy the input in.', 9: 'Run the model.'}, lang='python')}
{tradeoff([
    ['Platform runtime (LiteRT, Core ML)', 'Best tuned for the phone’s NPU, small or built in', 'A separate conversion and test per platform'],
    ['Cross platform (ONNX Runtime, ExecuTorch)', 'One export for many devices', 'You may tune providers or backends per device'],
    ['Vendor compiler (TensorRT, OpenVINO, QNN SDK)', 'The highest speed on that chip', 'Locked to one vendor, engines rebuilt per device or version']])}
''', kw=['LiteRT interpreter', '.tflite', 'delegate', 'Core ML', '.mlpackage', 'coremltools', 'palettisation', 'Neural Engine', 'vendor compiler'])

K.lesson('choose', 'Choosing a runtime', f'''
{talk('Start from the target, not from your favourite tool. Ask four questions. Which devices must it run on? Which framework is the model in? Does it need the NPU or is the CPU enough? Is it a language model? Then make a small test: convert the model, check the answers match, and measure speed and memory on the slowest real device you must support. The program gives a first guess, which you then confirm by measuring.')}
{run('pick')}
{gotcha('Choosing a runtime from a benchmark table on someone else’s phone. Speed depends on the exact chip, driver, model and settings. Always measure on your own target devices before you commit.')}
{see('edge-ai', 'ea-mobile', 'Deploying to Android and iOS', 'Deploying on devices 1.1 puts these runtimes inside real apps.')}
''', kw=['choose runtime', 'decision', 'target device', 'framework', 'NPU', 'benchmark'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that different devices use different engines. A student converts one model to two runtimes and compares them. A professional picks the runtime per platform, lowers to NPUs with the right partitioners and keeps outputs consistent across runtimes. An expert writes backends and delegates for new chips.')}
{ladder(
    '<p>Name the main runtimes and what device each serves.</p>',
    '<p>Export to ONNX and ExecuTorch, check answers match.</p>',
    '<p>Per platform choice, NPU lowering, consistency tests across runtimes, size and battery checks.</p>',
    '<p>New backends, delegates and compilers for new hardware.</p>')}
{grow('Know the map.', 'Ship on the right runtime.', 'Build backends.')}
{deep('why every chip maker has its own compiler', '<p>An NPU has its own memory layout, number formats and supported operators. Getting full speed means planning where every tensor lives and fusing operators in ways only that chip allows. A general runtime can call into that compiler, which is exactly what execution providers, delegates and ExecuTorch backends do.</p>')}
''', kw=['beginner', 'expert', 'delegate', 'backend', 'compiler'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Map</b>: LiteRT (Android, tiny), ExecuTorch (PyTorch to devices), Core ML (Apple), ONNX Runtime and Windows ML (everywhere, PCs), TensorRT (NVIDIA), OpenVINO (Intel), llama.cpp and MLC (language models), ncnn and MNN.',
    '<b>ExecuTorch</b>: torch.export, to_edge_transform_and_lower with a partitioner, to_executorch, .pte.',
    '<b>Platform against cross platform</b>: tuned speed and battery against one export for many targets.',
    '<b>Choose</b> from the target devices and model type, then measure on the slowest real device.'],
    'Deploying on devices 1.1: Android and iOS apps.')}
{files('Two tasks: pick a runtime and check outputs match.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'TensorFlow Lite is now called', ['TFX', 'LiteRT', 'Core ML', 'TensorRT'], 1, 'Renamed in 2024.', 'LiteRT.')
K.quiz('e', 'ExecuTorch files end in', ['.onnx', '.pte', '.tflite', '.gguf'], 1, 'PyTorch ExecuTorch.', '.pte.')
K.quiz('e', 'Which runtime is made by NVIDIA?', ['OpenVINO', 'TensorRT', 'Core ML', 'ncnn'], 1, 'NVIDIA.', 'TensorRT.')
K.quiz('m', 'Core ML decides', ['The training data', 'Per layer whether the Neural Engine, GPU or CPU runs it', 'The model size', 'The opset'], 1, 'Scheduling.', 'On Apple devices.')
K.quiz('m', 'In ExecuTorch, a partitioner', ['Splits the dataset', 'Chooses which parts of the graph a backend such as XNNPACK or QNN runs', 'Deletes layers', 'Trains the model'], 1, 'Delegation.', 'Like execution providers.')
K.quiz('m', 'GGUF files are used by', ['TensorRT', 'llama.cpp', 'Core ML', 'LiteRT'], 1, 'Language models.', 'llama.cpp.')
K.quiz('m', 'Why might a platform runtime beat a cross platform one?', ['It is open source', 'The phone maker tunes it for its own NPU and drivers', 'It supports more languages', 'It needs no model'], 1, 'Tuned.', 'Best battery life.')
K.quiz('h', 'A TensorRT engine built on one Jetson model', ['Runs on any GPU', 'Is tuned for that GPU and version, so rebuild it for others', 'Runs in browsers', 'Is an ONNX file'], 1, 'Specific.', 'Engines are per device.')
K.quiz('h', 'Your app must run on Android, iOS and Windows with one model file. A good start is', ['Three different models', 'ONNX Runtime or ExecuTorch, then platform tuning where measurements demand it', 'Only Core ML', 'Only TensorRT'], 1, 'Cross platform first.', 'Measure, then tune.')
K.quiz('h', 'The ExecuTorch program checks that', ['The file is small', 'The .pte gives the same answer as PyTorch', 'The GPU is used', 'The model trains'], 1, 'Consistency.', 'Always compare outputs.')
K.quiz('x', 'Interview: ship a keyword spotting model to Android phones and a tiny Arm microcontroller. Runtimes?', ['One server', 'LiteRT or ExecuTorch on Android with an NPU delegate or backend, and LiteRT for Microcontrollers or ExecuTorch with Arm Ethos-U on the microcontroller, int8 for both, with output checks on each', 'Core ML only', 'llama.cpp'], 1, 'Right tool per target.', 'Same model, two runtimes.')

K.calc('e', 'You must support 3 platforms with 2 models each. How many conversions to test?', '6', '3 &times; 2.', ['Each model on each platform.', '3 &times; 2.', eq('6 conversions')], check=6)
K.calc('e', 'A .pte file is 5,136 bytes. In KB (1 KB = 1024 bytes, 2 decimals)?', '5.02', '5136 / 1024.', ['Divide by 1024.', '5136 / 1024.', eq('about 5.02 KB')], check=5.0156, tol=0.006)
K.calc('m', 'Runtime A takes 12 ms, runtime B 9 ms. How many percent faster is B than A, by time saved?', '25', '(12 - 9) / 12.', ['Saved 3 ms.', '3 / 12.', eq('25 percent less time')], check=25)
K.calc('m', 'An app ships a 6 MB runtime and a 4 MB model. Switching to a built in platform runtime saves how many MB?', '6', 'Runtime not bundled.', ['The model stays.', 'The runtime is already on the phone.', eq('6 MB saved')], check=6)
K.calc('h', 'Outputs from two runtimes: 0.4434 and 0.4431. Absolute difference?', '0.0003', 'Subtract.', ['0.4434 - 0.4431.', 'Keep it positive.', eq('0.0003')], check=0.0003, tol=0.00001)
K.calc('h', 'Is that within a tolerance of 1e-4? Answer 1 for yes, 0 for no.', '0', '0.0003 vs 0.0001.', ['3e-4 is bigger than 1e-4.', 'So the check fails.', eq('0: not within 1e-4')], check=0)

K.assign('pickrt', 'e', 'Pick a runtime',
         '<p>Write <code>pick(target)</code> that returns "Core ML" for "ios", "LiteRT" for "android", "TensorRT" for "jetson", "ONNX Runtime Web" for "browser" and "ONNX Runtime" for anything else.</p>',
         '''
def pick(target):
    # your code here
    pass
''', [('pick("ios")', 'Core ML'), ('pick("jetson")', 'TensorRT'), ('pick("linux")', 'ONNX Runtime'), ('pick("browser")', 'ONNX Runtime Web')],
         '''
def pick(target):
    table = {"ios": "Core ML", "android": "LiteRT", "jetson": "TensorRT", "browser": "ONNX Runtime Web"}
    return table.get(target, "ONNX Runtime")
''', 'A dictionary with a default.', '<p>A first guess only. Measure before you decide.</p>')
K.assign('match', 'm', 'Do two runtimes agree?',
         '<p>Write <code>agree(a, b, tol)</code> for two lists of numbers. Return True if they have the same length and every pair differs by at most tol.</p>',
         '''
def agree(a, b, tol):
    # your code here
    pass
''', [('agree([0.4434, 0.1707], [0.4434, 0.1708], 1e-3)', True), ('agree([1.0], [1.1], 0.05)', False), ('agree([1.0], [1.0, 2.0], 0.1)', False)],
         '''
def agree(a, b, tol):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))
''', 'Check length, then each pair.', '<p>Run this check every time you convert a model.</p>')

K.must('Runtimes', 'LiteRT (.tflite, Android, microcontrollers), ExecuTorch (.pte), Core ML (.mlpackage), ONNX Runtime and Windows ML, TensorRT, OpenVINO, llama.cpp (GGUF), MLC, ncnn, MNN.')
K.must('ExecuTorch', 'torch.export.export, to_edge_transform_and_lower(partitioner=[XnnpackPartitioner()]), to_executorch(), write .buffer to .pte. 1.6.0 in November 2026.')
K.must('Trade off', 'Platform runtimes: tuned and small. Cross platform: one export. Vendor compilers: fastest on one chip.')
K.must('Platform runtimes', 'LiteRT: Interpreter, allocate_tensors, set_tensor, invoke. Core ML picks Neural Engine, GPU or CPU per layer. coremltools converts and palettises.')
K.must('Choose', 'From target devices, framework, NPU need and model type. Check outputs match and measure on the slowest real device.')

T = K.topic(
    slug='ea-runtimes', topic='ea-runtimes', step=(2, 'Quantise, browser and other runtimes', 'ea-o2', 'Quantised ONNX files, models in the browser, and the other engines you will meet.', 'ONNX and runtimes'),
    title='The other runtimes: LiteRT, ExecuTorch, Core ML, TensorRT and more', short='Other edge runtimes', badge='2.3', minutes=50,
    lead='A map of the engines that run models on devices: LiteRT, ExecuTorch, Core ML, ONNX Runtime and Windows ML, TensorRT, OpenVINO, llama.cpp, MLC, ncnn and MNN. Export a real model to an ExecuTorch .pte file, see how platform runtimes compare with cross platform ones, and learn how to choose.',
    desc='edge runtimes, LiteRT, TensorFlow Lite, ExecuTorch, pte, torch.export, XNNPACK, Core ML, coremltools, Core AI, TensorRT, OpenVINO, llama.cpp, GGUF, MLC LLM, ncnn, MNN, Windows ML, runtime choice',
    summary='LiteRT, ExecuTorch, Core ML, TensorRT, OpenVINO and choosing a runtime.',
    keywords=['LiteRT', 'ExecuTorch', 'Core ML', 'TensorRT', 'runtime choice'],
    recap='<p>Pick the runtime from the target: platform runtimes for tuned speed, cross platform ones for reach, vendor compilers for one chip. Always check outputs match and measure on real devices.</p>',
    added='2026-12-08')
