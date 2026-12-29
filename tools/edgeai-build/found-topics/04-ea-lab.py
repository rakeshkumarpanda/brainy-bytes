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
<h3>You do not learn to swim from a book</h3>
<p>You can read ten books about swimming. In the water you will sink in the first minute all the same, and in the second one you will begin to learn. With edge AI it is the same. &ldquo;Quantisation makes the file four times smaller&rdquo; is a sentence. If you have done it yourself and seen how 100 megabytes became 25, it is knowledge.</p>
<p>The good news: the pool is small and costs nothing. You need no expensive graphics card and no special board. An ordinary laptop is enough for nearly everything in this subject. That is no emergency solution either. A laptop is itself an edge device, with a CPU, limited memory and a battery.</p>
{wwh('A lab is a clean Python environment with NumPy, ONNX, ONNX Runtime and PyTorch, plus a model viewer, where you can try every idea of this subject on your own computer.',
     'Edge AI is learned by measuring. You need to export, quantise and time real models, not just read about them.',
     'Install uv, create a virtual environment, install five packages, check them with a small script, then run your first ONNX model.')}
<h3>Why a box of its own</h3>
<p>If you cook in a shared kitchen, there is trouble. One person needs the old pan, another has thrown it away. On a computer it is like this with packages. One project needs version 1 of something, another version 2, and if both are in the same place, one of the two breaks.</p>
<p>A virtual environment is a kitchen of your own for each project. What you install in it is in there and nowhere else. If you ruin it, you delete the folder and begin again, and the rest of the computer has noticed nothing. This is exactly what you need while learning: a place in which you may break everything.</p>
{run('plan')}
<p>The program looks at how much your computer has and says what will fit. With 8 gigabytes of memory everything goes in, including a small language model with 1 billion parameters. With 16 there is room for one with 3 billion. With 4 gigabytes the language model is left out, and everything else works. So even with an old laptop you can do about nine tenths of this subject.</p>
{stack([
    ['Python 3.12 or newer', 'The language of the training and conversion tools', 'Always'],
    ['uv', 'Creates virtual environments and installs packages fast', 'Always, or use python -m venv and pip'],
    ['NumPy', 'Arrays, the maths behind every example', 'Always'],
    ['ONNX and ONNX Runtime', 'The portable model format and the engine that runs it', 'Always'],
    ['PyTorch and onnxscript', 'Training models and exporting them to ONNX', 'Always, CPU version is enough'],
    ['Netron', 'Draws a model file as a picture of its layers', 'Whenever you open a model'],
    ['Ollama or llama.cpp', 'Runs small language models locally', 'For the local LLM chapters']])}
<p>Do not be frightened by seven names. Two of them you need every day, ONNX and ONNX Runtime. The first is a file format, as PDF is one for documents: anyone can write it, and anyone can read it. The second is the reader for it, the thing that opens the file and calculates with it. PyTorch is the workshop in which models are made. Netron is a pair of glasses with which you can look into a file. And uv fetches all of this for you.</p>
''', kw=['lab', 'setup', 'virtual environment', 'uv', 'tools'])

K.lesson('install', 'Install step by step', f'''
<h3>Step by step</h3>
<p>Take a quarter of an hour, and do it on a good connection, since PyTorch is a large parcel. Open a terminal. That is the window into which you type commands. On Windows it is called PowerShell or Terminal, on a Mac Terminal.</p>
{setup('your edge AI lab', [
    ('Install uv.', 'On macOS or Linux run <code>curl -LsSf https://astral.sh/uv/install.sh | sh</code>. On Windows, in PowerShell, run <code>powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"</code>. Close and reopen the terminal.'),
    ('Make a folder.', '<code>mkdir edge-lab</code> then <code>cd edge-lab</code>.'),
    ('Create the environment.', '<code>uv venv --python 3.12</code>. uv downloads Python if you do not have it.'),
    ('Activate it.', 'macOS and Linux: <code>source .venv/bin/activate</code>. Windows: <code>.venv\\Scripts\\activate</code>.'),
    ('Install the packages.', '<code>uv pip install numpy onnx onnxruntime torch onnxscript netron</code>. The CPU build of PyTorch is enough for every chapter.'),
    ('Check the lab.', 'Save the self check below as <code>labcheck.py</code> and run <code>python labcheck.py</code>. Every line should say OK.')])}
<p>What happens at each step? The first command fetches uv, a small program that looks after Python for you. The second makes a folder, so that everything is together. The third builds the kitchen, a hidden folder called .venv in which there is a Python of its own. The fourth is the one that people forget: you step into this kitchen. From now on &ldquo;python&rdquo; means the one in here. Only now do you install something.</p>
<p>Before you run a command that fetches something from the internet and executes it straight away, look at the address. Here it is astral.sh, the official page of the makers. Such a line from an unknown page should never be copied into the terminal. This is a good habit for life.</p>
{term(['$ uv venv --python 3.12', 'Using CPython 3.12', 'Creating virtual environment at: .venv', '$ source .venv/bin/activate', '(edge-lab) $ uv pip install numpy onnx onnxruntime torch onnxscript netron', 'Installed 30 packages', '(edge-lab) $ python labcheck.py', 'Python 3.12: OK', 'numpy        (numbers): OK', '...', '5 of 5 ready'], 'What you should see')}
<p>Compare your screen with this one. The version numbers will be different, and that does not matter. What matters is the word in brackets at the front. It says that you are inside.</p>
{run('labcheck')}
<p>This little program knocks on every door: is somebody at home? It tries to load each package and prints OK or what is missing. If it says 5 of 5, you are done. The output here comes from a computer with Python 3.14, while in the instructions it is 3.12. Both work.</p>
<h3>If something goes wrong</h3>
<p>Four things go wrong again and again. &ldquo;uv: command not found&rdquo; means that the terminal does not know about the new program yet. Close it and open it again. &ldquo;No module named numpy&rdquo; although you have just installed it: you are not in the kitchen, so the activating is missing. On Windows, &ldquo;running scripts is disabled on this system&rdquo;: the computer does not allow scripts. With <code>Set-ExecutionPolicy -Scope CurrentUser RemoteSigned</code> you allow signed ones for yourself. And a download that stops at 80 per cent: simply start the same command once more. uv remembers what it already has.</p>
<p>If nothing helps, delete the folder .venv and begin again at step three. That takes three minutes and is quicker than two hours of searching.</p>
{gotcha('Installing packages without activating the environment. Then they go into the system Python and may clash with other projects. The prompt shows <code>(edge-lab)</code> when the environment is active.')}
''', kw=['install', 'uv', 'venv', 'pip', 'onnxruntime', 'PyTorch', 'netron', 'activate'])

K.lesson('first', 'Your first ONNX model', f'''
<h3>The smallest model in the world</h3>
<p>Now you will build a model. Not a toy that only looks like one, but a real one in the format that telephones use too. It does the simplest thing that a neural network can do: multiply and add.</p>
{local('first', 'It needs the onnx and onnxruntime packages from your lab.')}
<p>Let us calculate it by hand. The input is x = [1, 2, 3]. There is a table of weights with three rows and two columns, and a bias, a number that is added at the end. For each output one goes down a column of the table. The first column holds 0.5, 1.5 and −0.5, and its bias is 0.1. So 1 × 0.5 + 2 × 1.5 + 3 × (−0.5) + 0.1 = 0.5 + 3 − 1.5 + 0.1 = 2.1. The second column holds −1, 2 and 0.25, with a bias of −0.2. That gives −1 + 4 + 0.75 − 0.2 = 3.55. The program does it twice, once with ONNX Runtime and once with NumPy, and both times exactly these two numbers come out.</p>
<h3>What is in the file</h3>
<p>Three things. First a list of operations, in the right order: &ldquo;MatMul&rdquo;, which is multiplying with the table, and then &ldquo;Add&rdquo;. Second, which output goes into which input. Third, the weights themselves. That is all. No Python, no program, only a recipe with its ingredients.</p>
<p>This is the important point. The file does not know that it was made with Python. A telephone with a program in Kotlin can read it, a website in JavaScript, a robot in C++. Everybody needs only a reader. In this way the model leaves the workshop.</p>
{ondevice('The file tiny.onnx is only a few hundred bytes. Open it with <code>netron tiny.onnx</code> or at netron.app and you will see two boxes, MatMul and Add, with the weights attached. Every ONNX model, even one with billions of weights, is the same idea made bigger.')}
<p>Do that right now if you can. The first look into a model takes away a great deal of awe. Two boxes, an arrow between them. Afterwards open a real picture model, and you will see the same boxes, only two hundred of them, one below the other.</p>
<h3>Three things that you can try</h3>
<p>Change the bias from the program and run it again. Both numbers change by the same amount. Then give it an input with two numbers instead of three. ONNX Runtime refuses and says which shape it expected. You will see this message often in your life, so read it calmly once now. And finally give it two rows at the same time, a so-called batch. If it was built for that, two answers come out in almost the same time as one.</p>
''', kw=['ONNX', 'onnx.helper', 'InferenceSession', 'MatMul', 'Add', 'first model', 'Netron'])

K.lesson('export', 'Export from PyTorch', f'''
<h3>From the workshop to the parcel</h3>
<p>Nobody builds large models by hand, node by node. You train in PyTorch and then say, &ldquo;Pack this up.&rdquo; This is called exporting.</p>
<p>The packer goes about it cleverly. It sends an example through the model and writes down everything that happens to it on the way. &ldquo;First multiplied by this table, then the negative ones set to zero, then multiplied again.&rdquo; The list that comes out of this is the ONNX file.</p>
<p>From this follows a trap. The packer writes down only what it sees. If there is an &ldquo;if&rdquo; in your model, for example &ldquo;if the picture is dark, make it brighter&rdquo;, and the example was bright, then the branch for dark pictures is perhaps missing in the parcel. Newer packers notice this and complain. But it explains why models for devices have as few ifs in them as possible.</p>
{local('export', 'It needs PyTorch, onnxscript and onnxruntime. Exporting takes a few seconds the first time.')}
<p>The program packs up a small network and does the most important thing afterwards: it compares. The same input into the original and into the parcel. 0.0892, −0.0083, 0.0906, and both times the same. The line &ldquo;largest difference: True&rdquo; is a little unhappily worded. It answers the question whether the largest difference is smaller than the permitted one. Yes, it is.</p>
<h3>Why the comparison is so important</h3>
<p>If a parcel is broken, you hear it rattle. A model that was exported incorrectly does not rattle. It gives an answer, with the right shape and a friendly number, and it is wrong. Perhaps the colours were swapped, red and blue, because one side expects them in a different order. Then it recognises oranges as blueberries, and you look for the mistake in the training for three weeks.</p>
<p>So after every export five real examples, original against parcel. If the numbers agree to four decimal places, it is good. It costs ten lines and one second.</p>
{viz('eapipe')}
<p>The animation shows the entire route with a picture model of 25 million parameters. At first 100 megabytes, since 25 million × 4 bytes. After int8 it is 25, and the accuracy falls from 76.0 to about 75.5. Four times smaller for half a per cent. Then it is exported, loaded and shared out among the chips. Now choose the second suggestion, throwing away half of the weights and going down to 4 bits. The file becomes tiny, and the drop in accuracy is noticeably larger. There is no free lunch, but there are cheap ones.</p>
{note('Make the check part of your pipeline: run the same inputs through the framework and through the exported file and compare with a small tolerance, such as 1e-4 for float32. After quantisation, compare accuracy on a test set instead.', 'tip')}
''', kw=['torch.onnx.export', 'dynamo', 'export', 'parity check', 'tolerance', 'onnxscript'])

K.lesson('extras', 'Optional extras for later chapters', f'''
<h3>What you do not need yet</h3>
<p>There is a whole world of additional equipment, and it is tempting to buy it on the first evening. Wait. The board that you buy today will lie in a drawer until the chapter comes in which it is needed.</p>
{table(['Tool', 'What for', 'Where to get it', 'Chapter'], [
    ['Android Studio', 'Android apps with LiteRT or ONNX Runtime Mobile', 'developer.android.com/studio', 'Phones'],
    ['Xcode (Mac only)', 'iPhone and iPad apps with Core ML', 'Mac App Store', 'Phones'],
    ['Ollama', 'Run small language models with one command', 'ollama.com', 'Local LLMs'],
    ['llama.cpp', 'The engine under many local LLM apps, GGUF files', 'github.com/ggml-org/llama.cpp', 'LLM quantisation, local LLMs'],
    ['A microcontroller board', 'TinyML with LiteRT for Microcontrollers', 'Arduino Nano 33 BLE Sense, ESP32-S3', 'TinyML'],
    ['Raspberry Pi 5', 'A small Linux edge computer', 'raspberrypi.com', 'Edge vision']])}
<p>If you like, here is a recommendation in three stages. Stage one, today, costs nothing: the laptop. Stage two, if you enjoy it: your own telephone and Ollama for language models, costs nothing either. Stage three, when you reach the chapter on tiny devices: one single small board. For most people an ESP32-S3 with a microphone is a good choice, since it is cheap and there are many instructions for it.</p>
{lab('Open a real model', 'Download a small ONNX model, for example a MobileNet from the ONNX Model Zoo on Hugging Face, and open it in Netron. Count the layer types you see. Then run it with ONNX Runtime on a random input of the right shape and print the output shape.')}
<h3>A notebook for numbers</h3>
<p>One more suggestion that will do more for you than any board. Make a table with five columns: date, model, bits, size of the file, milliseconds. Enter every experiment, even the failed ones. Always write the device beside it, and whether it was plugged in, since many laptops are slower on battery.</p>
<p>After twenty lines you will begin to see things that are in no book. That int8 brings a lot on your computer and float16 nothing. That the second run is always faster than the first, because things have to be loaded first. This table is also the first thing that you can show in an interview. &ldquo;Here are forty measurements that I did myself&rdquo; is a sentence that few people can say.</p>
''', kw=['Android Studio', 'Xcode', 'Ollama', 'llama.cpp', 'Arduino', 'ESP32', 'Raspberry Pi'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Install the tools, run a model, see numbers come out.</p>',
    '<p>Virtual environments, ONNX export, parity checks, Netron.</p>',
    '<p>Locked versions (uv lock), CI that exports and checks every model, Android and Xcode toolchains.</p>',
    '<p>Building ONNX Runtime or LiteRT from source, custom ops, cross compiling for Arm boards.</p>')}
{grow('Run your first model.', 'Export and verify.', 'Build runtimes yourself.')}
{deep('reproducible labs', '<p>Write your packages in a <code>pyproject.toml</code> and run <code>uv lock</code>. The lock file records exact versions, so a teammate or a CI machine gets the same lab. Exported models can change between PyTorch versions, so pin it.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;I need a powerful graphics card before I can begin.&rdquo; For training large models you do. In this subject we make models small, and for this a slow computer is even an advantage. On a fast one you do not notice whether something takes 2 or 8 milliseconds. On your old laptop you feel it.</p>
''', kw=['beginner', 'expert', 'uv lock', 'reproducible'])

K.lesson('recap', 'Chapter summary', f'''
<p>Run labcheck, build the tiny model and look at it in Netron. Then change one weight and calculate beforehand with a pencil what must come out. If your number and that of the computer agree, you have understood what a neural network does at its core.</p>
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
