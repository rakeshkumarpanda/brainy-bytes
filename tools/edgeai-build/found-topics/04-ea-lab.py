# Foundations 2.2: set up your edge AI practice lab. Install steps checked on 2026-12-07 against the official pages:
# docs.astral.sh/uv (install scripts, uv venv, uv pip), pypi.org for onnx 1.23.2 (opset 28), onnxruntime 1.32.0
# (13 November 2026), torch 2.15.0 (28 October 2026) and onnxscript, the PyTorch export tutorial (torch.onnx.export with
# dynamo=True, the default exporter since PyTorch 2.9), Netron's README (netron.app and pip install netron), the ONNX
# Runtime install matrix, and npm for onnxruntime-web 1.31.1. The programs below were run for real with these versions
# when this page was built.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, term
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-lab')
K = Kit()

K.code('plan', r'''
# Plan your lab from your computer's memory and free disk space
def plan(ram_gb, disk_gb):
    parts = {"Python and NumPy": 0.3, "ONNX and ONNX Runtime": 0.2, "PyTorch (CPU)": 1.5}
    if ram_gb >= 16:
        parts["a 3B language model at 4 bits"] = 2.0
    elif ram_gb >= 8:
        parts["a 1B language model at 4 bits"] = 0.8
    need = sum(parts.values())
    return parts, need, disk_gb >= need + 5        # keep 5 GB spare

for ram, disk in [(8, 30), (16, 12), (4, 50)]:
    parts, need, ok = plan(ram, disk)
    print(f"RAM {ram} GB, disk {disk} GB: needs {need:.1f} GB ->", "OK" if ok else "free up space first")
    print("   ", ", ".join(parts))
''')

K.code('first', r'''
# Your first edge AI program: build a tiny model, save it as ONNX, run it with ONNX Runtime
import numpy as np
import onnx
import onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto

w = np.array([[0.5, -1.0], [1.5, 2.0], [-0.5, 0.25]], dtype=np.float32)   # 3 inputs, 2 outputs
b = np.array([0.1, -0.2], dtype=np.float32)
graph = helper.make_graph(
    [helper.make_node("MatMul", ["x", "W"], ["xw"]), helper.make_node("Add", ["xw", "B"], ["y"])],
    "tiny_linear",
    [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 3])],
    [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 2])],
    [numpy_helper.from_array(w, "W"), numpy_helper.from_array(b, "B")])
model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
onnx.checker.check_model(model)
onnx.save(model, "tiny.onnx")

session = ort.InferenceSession("tiny.onnx", providers=["CPUExecutionProvider"])
x = np.array([[1.0, 2.0, 3.0]], dtype=np.float32)
print("ONNX Runtime says:", session.run(None, {"x": x})[0])
print("NumPy says:       ", x @ w + b)
print("versions: onnx", onnx.__version__, " onnxruntime", ort.__version__)
''')

K.code('export', r'''
# Export a small PyTorch model to ONNX and check that ONNX Runtime gives the same answer
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import torch
import onnxruntime as ort

torch.manual_seed(0)
model = torch.nn.Sequential(torch.nn.Linear(4, 8), torch.nn.ReLU(), torch.nn.Linear(8, 3)).eval()
x = torch.randn(1, 4)

torch.onnx.export(model, (x,), "small.onnx", dynamo=True, verbose=False,
                  input_names=["features"], output_names=["scores"])
session = ort.InferenceSession("small.onnx", providers=["CPUExecutionProvider"])
got = session.run(None, {"features": x.numpy()})[0]
want = model(x).detach().numpy()
print("PyTorch:     ", np.round(want, 4))
print("ONNX Runtime:", np.round(got, 4))
print("largest difference:", float(np.abs(got - want).max()) < 1e-5)
print("torch", torch.__version__.split("+")[0])
''')

K.code('labcheck', r'''
# A lab self check. Save it as labcheck.py and run it inside your lab environment.
# Here in the page some packages are missing, which is expected. On your computer every line should say OK.
import sys
import importlib.util

v = sys.version_info[:2]
print(f"Python {v[0]}.{v[1]}:", "OK" if v >= (3, 10) else "please install Python 3.12 or newer")
needed = {"numpy": "numbers", "onnx": "the model format", "onnxruntime": "running ONNX models",
          "torch": "training and export", "onnxscript": "the PyTorch ONNX exporter"}
found = 0
for module, job in needed.items():
    ok = importlib.util.find_spec(module) is not None
    found += ok
    print(f"{module:12s} ({job}):", "OK" if ok else "missing, install it with uv pip install " + module)
print(f"{found} of {len(needed)} ready")
''')

K.lesson('why', 'Why set up a lab', f'''
{talk('You learn edge AI by doing it: export a model, shrink it, run it and time it. All of that works on an ordinary laptop. You do not need a GPU or a special board to start. This chapter sets up the same tools that professionals use, in a clean Python environment that you can delete at any time. Everything in this subject runs on Windows, macOS and Linux. Later chapters add optional extras, such as Android Studio for phones or a cheap microcontroller board, but the core lab is free and takes about fifteen minutes.')}
{wwh('A lab is a clean Python environment with NumPy, ONNX, ONNX Runtime and PyTorch, plus a model viewer, where you can try every idea of this subject on your own computer.',
     'Edge AI is learned by measuring. You need to export, quantise and time real models, not just read about them.',
     'Install uv, create a virtual environment, install five packages, check them with a small script, then run your first ONNX model.')}
{run('plan')}
{stack([
    ['Python 3.12 or newer', 'The language of the training and conversion tools', 'Always'],
    ['uv', 'Creates virtual environments and installs packages fast', 'Always, or use python -m venv and pip'],
    ['NumPy', 'Arrays, the maths behind every example', 'Always'],
    ['ONNX and ONNX Runtime', 'The portable model format and the engine that runs it', 'Always'],
    ['PyTorch and onnxscript', 'Training models and exporting them to ONNX', 'Always, CPU version is enough'],
    ['Netron', 'Draws a model file as a picture of its layers', 'Whenever you open a model'],
    ['Ollama or llama.cpp', 'Runs small language models locally', 'For the local LLM chapters']])}
''', kw=['lab', 'setup', 'virtual environment', 'uv', 'tools'])

K.lesson('install', 'Install step by step', f'''
{talk('First install uv, a fast tool from the company Astral that creates Python environments and installs packages. Then make a folder for the lab, create a virtual environment inside it, and install the packages. A virtual environment is a private box of packages, so nothing you install here can break other Python projects. The PyTorch package is the biggest, over a gigabyte with its dependencies, so start it on a good connection.')}
{setup('your edge AI lab', [
    ('Install uv.', 'On macOS or Linux run <code>curl -LsSf https://astral.sh/uv/install.sh | sh</code>. On Windows, in PowerShell, run <code>powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"</code>. Close and reopen the terminal.'),
    ('Make a folder.', '<code>mkdir edge-lab</code> then <code>cd edge-lab</code>.'),
    ('Create the environment.', '<code>uv venv --python 3.12</code>. uv downloads Python if you do not have it.'),
    ('Activate it.', 'macOS and Linux: <code>source .venv/bin/activate</code>. Windows: <code>.venv\\Scripts\\activate</code>.'),
    ('Install the packages.', '<code>uv pip install numpy onnx onnxruntime torch onnxscript netron</code>. The CPU build of PyTorch is enough for every chapter.'),
    ('Check the lab.', 'Save the self check below as <code>labcheck.py</code> and run <code>python labcheck.py</code>. Every line should say OK.')])}
{term(['$ uv venv --python 3.12', 'Using CPython 3.12', 'Creating virtual environment at: .venv', '$ source .venv/bin/activate', '(edge-lab) $ uv pip install numpy onnx onnxruntime torch onnxscript netron', 'Installed 30 packages', '(edge-lab) $ python labcheck.py', 'Python 3.12: OK', 'numpy        (numbers): OK', '...', '5 of 5 ready'], 'What you should see')}
{run('labcheck')}
{gotcha('Installing packages without activating the environment. Then they go into the system Python and may clash with other projects. The prompt shows <code>(edge-lab)</code> when the environment is active.')}
''', kw=['install', 'uv', 'venv', 'pip', 'onnxruntime', 'PyTorch', 'netron', 'activate'])

K.lesson('first', 'Your first ONNX model', f'''
{talk('Now the fun part. The program below builds the smallest useful model there is, a linear layer that multiplies the input by a weight matrix and adds a bias. It builds the ONNX graph by hand, node by node, saves it to a file, loads it with ONNX Runtime and runs it. Then it checks the answer against plain NumPy. This is exactly what happens on a phone, minus the phone: a file goes in, a runtime runs it, numbers come out. The output below is from a real run when this page was built.')}
{local('first', 'It needs the onnx and onnxruntime packages from your lab.')}
{ondevice('The file tiny.onnx is only a few hundred bytes. Open it with <code>netron tiny.onnx</code> or at netron.app and you will see two boxes, MatMul and Add, with the weights attached. Every ONNX model, even one with billions of weights, is the same idea made bigger.')}
''', kw=['ONNX', 'onnx.helper', 'InferenceSession', 'MatMul', 'Add', 'first model', 'Netron'])

K.lesson('export', 'Export from PyTorch', f'''
{talk('In real work you train in PyTorch and export. Since PyTorch 2.9 the exporter traces the model with torch.export and writes ONNX, which is what dynamo equals True selects. The program below makes a small network, exports it, runs the file with ONNX Runtime and checks the two answers match. Always check like this after every export. A silent mismatch is the most common bug in edge AI pipelines.')}
{local('export', 'It needs PyTorch, onnxscript and onnxruntime. Exporting takes a few seconds the first time.')}
{viz('eapipe')}
{note('Make the check part of your pipeline: run the same inputs through the framework and through the exported file and compare with a small tolerance, such as 1e-4 for float32. After quantisation, compare accuracy on a test set instead.', 'tip')}
''', kw=['torch.onnx.export', 'dynamo', 'export', 'parity check', 'tolerance', 'onnxscript'])

K.lesson('extras', 'Optional extras for later chapters', f'''
{talk('Some later chapters use extra tools. None are needed now. When you reach the phone chapter you may want Android Studio or Xcode. For local language models, Ollama is the easiest start. For microcontrollers, an Arduino Nano 33 BLE Sense or an ESP32-S3 board costs about as much as a book. A Raspberry Pi 5 is a good small Linux edge box. Each chapter says what it needs.')}
{table(['Tool', 'What for', 'Where to get it', 'Chapter'], [
    ['Android Studio', 'Android apps with LiteRT or ONNX Runtime Mobile', 'developer.android.com/studio', 'Phones'],
    ['Xcode (Mac only)', 'iPhone and iPad apps with Core ML', 'Mac App Store', 'Phones'],
    ['Ollama', 'Run small language models with one command', 'ollama.com', 'Local LLMs'],
    ['llama.cpp', 'The engine under many local LLM apps, GGUF files', 'github.com/ggml-org/llama.cpp', 'LLM quantisation, local LLMs'],
    ['A microcontroller board', 'TinyML with LiteRT for Microcontrollers', 'Arduino Nano 33 BLE Sense, ESP32-S3', 'TinyML'],
    ['Raspberry Pi 5', 'A small Linux edge computer', 'raspberrypi.com', 'Edge vision']])}
{lab('Open a real model', 'Download a small ONNX model, for example a MobileNet from the ONNX Model Zoo on Hugging Face, and open it in Netron. Count the layer types you see. Then run it with ONNX Runtime on a random input of the right shape and print the output shape.')}
''', kw=['Android Studio', 'Xcode', 'Ollama', 'llama.cpp', 'Arduino', 'ESP32', 'Raspberry Pi'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner installs the lab and runs the first model. A student exports from PyTorch and checks the answers match. A professional keeps the lab reproducible with locked versions and adds device toolchains. An expert builds the runtime from source with custom operators and cross compiles for boards.')}
{ladder(
    '<p>Install the tools, run a model, see numbers come out.</p>',
    '<p>Virtual environments, ONNX export, parity checks, Netron.</p>',
    '<p>Locked versions (uv lock), CI that exports and checks every model, Android and Xcode toolchains.</p>',
    '<p>Building ONNX Runtime or LiteRT from source, custom ops, cross compiling for Arm boards.</p>')}
{grow('Run your first model.', 'Export and verify.', 'Build runtimes yourself.')}
{deep('reproducible labs', '<p>Write your packages in a <code>pyproject.toml</code> and run <code>uv lock</code>. The lock file records exact versions, so a teammate or a CI machine gets the same lab. Exported models can change between PyTorch versions, so pin it.</p>')}
''', kw=['beginner', 'expert', 'uv lock', 'reproducible'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Lab</b>: Python 3.12+, uv, NumPy, ONNX, ONNX Runtime, PyTorch with onnxscript, Netron.',
    '<b>Install</b>: uv venv, activate, uv pip install, then run the self check.',
    '<b>First model</b>: build a graph with onnx.helper, save it, run it with InferenceSession.',
    '<b>Export</b>: torch.onnx.export(..., dynamo=True), then always compare outputs.',
    '<b>Extras</b>: Android Studio, Xcode, Ollama, llama.cpp, a microcontroller board, a Raspberry Pi.'],
    'Small models 1.1: MobileNet, EfficientNet and efficient design.')}
{files('Two tasks: plan the lab size and check two outputs match within a tolerance.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A virtual environment is', ['A game', 'A private box of Python packages for one project', 'A cloud server', 'A phone emulator'], 1, 'Private packages.', 'Nothing leaks into other projects.')
K.quiz('e', 'Which package runs ONNX models?', ['numpy', 'onnxruntime', 'netron', 'uv'], 1, 'The runtime.', 'onnx is the format, onnxruntime runs it.')
K.quiz('e', 'Netron is used to', ['Train models', 'See a model file as a picture of its layers', 'Install Python', 'Charge a phone'], 1, 'Viewer.', 'netron.app or pip install netron.')
K.quiz('m', 'Which argument selects the newer PyTorch exporter?', ['fast=True', 'dynamo=True', 'onnx=2', 'export=new'], 1, 'torch.export based.', 'Default since PyTorch 2.9.')
K.quiz('m', 'After exporting a model you should', ['Delete PyTorch', 'Compare framework and runtime outputs on the same inputs', 'Retrain it', 'Rename the file'], 1, 'Parity check.', 'Silent mismatches are common.')
K.quiz('m', 'The prompt shows (edge-lab). What does that mean?', ['An error', 'The virtual environment is active', 'You are on a phone', 'uv is missing'], 1, 'Active env.', 'Packages go into .venv.')
K.quiz('m', 'Do you need a GPU to start learning edge AI?', ['Yes, a big one', 'No, a normal laptop runs every core lab', 'Only on Windows', 'Only for Python'], 1, 'Laptop is fine.', 'Edge models are small by nature.')
K.quiz('h', 'A good tolerance to compare float32 outputs after export is about', ['1e-30', '1e-4', '10', '0'], 1, 'Small but not zero.', 'Float maths is not exactly the same everywhere.')
K.quiz('h', 'Why pin the PyTorch version in a lab?', ['It is faster', 'Exported graphs can change between versions', 'Licences', 'It is smaller'], 1, 'Reproducibility.', 'uv lock records exact versions.')
K.quiz('h', 'What does onnx.checker.check_model do?', ['Runs the model', 'Checks that the file is a valid ONNX model', 'Quantises it', 'Uploads it'], 1, 'Validity.', 'Run it before saving.')
K.quiz('x', 'Interview: a teammate’s exported model gives different answers on the phone than in PyTorch. Steps?', ['Ship it', 'Compare outputs layer by layer: same inputs through PyTorch and ONNX Runtime on the desktop first, check preprocessing (scaling, channel order), opset and versions, then the device runtime and its number types', 'Retrain', 'Use a bigger phone'], 1, 'Isolate the step.', 'Most bugs are preprocessing or export.')

K.calc('e', 'Python and NumPy 0.3 GB, ONNX tools 0.2 GB, PyTorch 1.5 GB. Total GB?', '2', 'Add.', ['0.3 + 0.2 = 0.5.', '0.5 + 1.5.', eq('2 GB')], check=2)
K.calc('e', 'x = [1, 2, 3] and the first column of W is [0.5, 1.5, -0.5]. What is x times that column?', '2', 'Dot product.', ['1 &times; 0.5 = 0.5.', '2 &times; 1.5 = 3 and 3 &times; -0.5 = -1.5.', eq('0.5 + 3 - 1.5 = 2')], check=2)
K.calc('m', 'Add the bias 0.1 to that result. What is the first output y?', '2.1', 'Plus bias.', ['The dot product was 2.', 'The bias is 0.1.', eq('2 + 0.1 = 2.1')], check=2.1)
K.calc('m', 'A 3 by 2 weight matrix and a bias of 2 in float32. How many bytes of weights?', '32', '8 numbers of 4 bytes.', ['3 &times; 2 = 6 weights.', 'Plus 2 biases = 8 numbers.', eq('8 &times; 4 = 32 bytes')], check=32)
K.calc('h', 'Two outputs differ by 0.00003. Is that within a tolerance of 1e-4? Answer 1 for yes, 0 for no.', '1', 'Compare.', ['0.00003 = 3 &times; 10<sup>-5</sup>.', '1e-4 = 10 &times; 10<sup>-5</sup>.', eq('3e-5 is below 1e-4, so yes: 1')], check=1)
K.calc('h', 'A layer has 4 inputs and 8 outputs with a bias. How many parameters?', '40', 'Weights plus biases.', ['4 &times; 8 = 32 weights.', '8 biases.', eq('32 + 8 = 40')], check=40)

K.assign('close', 'e', 'Do two outputs match?',
         '<p>Write <code>close(a, b, tol)</code> for two lists of numbers. Return True if every pair differs by at most <code>tol</code>, else False.</p>',
         '''
def close(a, b, tol):
    # your code here
    pass
''', [('close([1.0, 2.0], [1.00001, 2.0], 1e-4)', True), ('close([1.0, 2.0], [1.1, 2.0], 1e-4)', False), ('close([0.5], [0.5], 0)', True)],
         '''
def close(a, b, tol):
    return all(abs(x - y) <= tol for x, y in zip(a, b))
''', 'Check every pair.', '<p>numpy.allclose does the same with both an absolute and a relative tolerance.</p>')
K.assign('linear', 'm', 'Run the tiny linear model by hand',
         '<p>Write <code>linear(x, W, b)</code> where x is a list of n numbers, W a list of n rows of m numbers, b a list of m numbers. Return the list x times W plus b, each rounded to 4 decimals.</p>',
         '''
def linear(x, W, b):
    # your code here
    pass
''', [('linear([1.0, 2.0, 3.0], [[0.5, -1.0], [1.5, 2.0], [-0.5, 0.25]], [0.1, -0.2])', [2.1, 3.55]), ('linear([1, 0], [[2, 3], [4, 5]], [0, 1])', [2, 4])],
         '''
def linear(x, W, b):
    m = len(b)
    return [round(sum(x[i] * W[i][j] for i in range(len(x))) + b[j], 4) for j in range(m)]
''', 'For each output j, sum x[i] times W[i][j].', '<p>This is exactly what MatMul and Add compute in the ONNX file.</p>')

K.must('Lab', 'Python 3.12+, uv, NumPy, ONNX, ONNX Runtime, PyTorch with onnxscript, Netron. No GPU needed.')
K.must('Install', 'uv venv, activate, uv pip install numpy onnx onnxruntime torch onnxscript netron, run labcheck.py.')
K.must('ONNX by hand', 'onnx.helper.make_node, make_graph, make_model, checker.check_model, onnx.save, ort.InferenceSession(...).run.')
K.must('Export', 'torch.onnx.export(model, (x,), "m.onnx", dynamo=True). Always compare outputs with a tolerance.')
K.must('Extras', 'Android Studio, Xcode, Ollama, llama.cpp, a microcontroller board, a Raspberry Pi 5, as later chapters need.')

T = K.topic(
    slug='ea-lab', topic='ea-lab', step=(2, 'Budgets and your lab', 'ea-f2', 'Size a model on paper, then set up the tools on your own computer.', 'Foundations'),
    title='Set up your edge AI practice lab', short='Practice lab', badge='2.2', minutes=40,
    lead='Install uv, Python, NumPy, ONNX, ONNX Runtime and PyTorch in a clean environment, check the lab, build and run your first ONNX model by hand, export one from PyTorch and verify it, and see the optional extras for later chapters.',
    desc='edge AI lab, uv, virtual environment, onnx, onnxruntime, PyTorch, torch.onnx.export, dynamo, Netron, parity check, Ollama, llama.cpp, Android Studio',
    summary='Install the tools, run your first ONNX model and export one from PyTorch.',
    keywords=['lab setup', 'ONNX Runtime', 'torch.onnx.export', 'Netron', 'uv'],
    recap='<p>A clean environment with ONNX, ONNX Runtime and PyTorch is all you need. Build or export a model, run it with the runtime, and always check the answers match.</p>',
    added='2026-12-07')
