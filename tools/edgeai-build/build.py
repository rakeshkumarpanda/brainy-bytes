"""Build the Edge AI and Small Models subject (content/edge-ai/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations               found-topics/     what edge AI is, the chips (CPU, GPU, NPU, DSP, microcontroller),
                                              latency, memory and energy budgets, and setting up the practice lab
  Small models              small-topics/     efficient network design (MobileNet, EfficientNet), small language
                                              models, knowledge distillation, hardware aware architecture search
  Compression               compress-topics/  quantisation basics, post training quantisation, quantisation aware
                                              training, LLM quantisation (GPTQ, AWQ, GGUF), pruning and sparsity,
                                              low rank, weight sharing and palettisation
  ONNX and runtimes         onnx-topics/      the ONNX format and exporting to it, ONNX Runtime and execution
                                              providers, quantising with ONNX Runtime, inference in the browser,
                                              the runtime landscape
  Deploying on devices      deploy-topics/    phones, local LLMs, microcontrollers, edge vision, AI PCs and NPUs,
                                              benchmarking and profiling
  Production                prod-topics/      hybrid edge and cloud, federated learning, edge MLOps, on-device
                                              security and privacy, case studies, careers and revision

The pages reuse tools/cv-build/build.py exactly like tools/edgeai-build/build.py, with the kits in cvkit, coreaikit,
pykit, mlkit, cykit, gakit (tools/genai-build) and eakit.py in this folder. Animations live in assets/eawidgets.js on
top of assets/cvviz.js and MLZ.trace (assets/mlwidgets.js). The Material 3 layer is added with tools/md3-build/inject.py.

Programs shown with run() use plain Python and NumPy, so they also run in the browser (Pyodide). Programs shown with
local() use the real onnx, onnxruntime and torch packages. The build runs them with CPython and stores the real output.
Tiny ONNX models for the in-browser demos are written to content/edge-ai/models/ by models.py in this folder.

Use Python 3.14 (the browser runs Pyodide 314.0.7):
  uv venv /tmp/claude-0/eaenv --python 3.14
  VIRTUAL_ENV=/tmp/claude-0/eaenv uv pip install numpy bs4 onnx onnxruntime torch onnxscript
  /tmp/claude-0/eaenv/bin/python tools/edgeai-build/models.py
  /tmp/claude-0/eaenv/bin/python tools/edgeai-build/build.py [--part found|small|compress|onnx|deploy|prod] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js edge-ai
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'cv-build'))
import build as B  # noqa: E402

for d in ('ai-build', 'python-build', 'ml-build', 'cyber-build', 'genai-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.append(HERE)  # after the import above, so that 'build' still means the Computer Vision builder

SUBJECT = 'edge-ai'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'eawidgets.js']
BASE = {'builder': 'tools/edgeai-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'aisec.css', 'edgeai.css'],
        'body': 'cvp aip caip pyp mlp cyp gap asp eap', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'EA',
        'name': 'Edge AI and Small Models', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'eaFoundModules'},
    {'part': 'small', 'part_name': 'Small models', 'topics': 'small-topics', 'func': 'eaSmallModules'},
    {'part': 'compress', 'part_name': 'Compression', 'topics': 'compress-topics', 'func': 'eaCompressModules'},
    {'part': 'onnx', 'part_name': 'ONNX and runtimes', 'topics': 'onnx-topics', 'func': 'eaOnnxModules'},
    {'part': 'deploy', 'part_name': 'Deploying on devices', 'topics': 'deploy-topics', 'func': 'eaDeployModules'},
    {'part': 'prod', 'part_name': 'Production and careers', 'topics': 'prod-topics', 'func': 'eaProdModules'},
]
COMPACT_MAX = 14


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>\n'
            '# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/edgeai-build/build.py */\n'
            f'function {fn}() {{ return []; }}\n')
    if stub in text:
        open(path, 'w', encoding='utf-8').write(text.replace(stub, ''))


def main():
    # local() programs save model files such as tiny.onnx in the current folder, so run them in a scratch folder
    import tempfile
    os.chdir(tempfile.mkdtemp(prefix='edgeai-build-'))
    args = sys.argv[1:]
    only, fast = None, False
    if '--fast' in args:
        fast = True
        args.remove('--fast')
    if args[:1] == ['--part']:
        only, args = args[1], args[2:]
    import pyfiles
    pyfiles.header = header
    every = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        if not [f for f in os.listdir(folder) if f.endswith('.py')]:
            continue
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='ea-' + P['part'] + '-build')
        if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
            chs = B.chapters()
            for T in chs:
                T['part'], T['part_name'] = P['part'], P['part_name']
        else:
            drop_placeholder(P['func'])
            chs = B.build(args)
            pyfiles.write_all([T for T in chs if not args or T['slug'] in args], os.path.join(B.ROOT, 'content', SUBJECT, 'files'))
        every += chs
    pages = sorted(glob.glob(os.path.join(B.ROOT, 'content', SUBJECT, '*.html')))
    if pages:
        subprocess.run([sys.executable, os.path.join(TOOLS, 'md3-build', 'inject.py'), *pages], check=True,
                       stdout=subprocess.DEVNULL)
    if fast or not every:
        return
    import cheatsheet
    cheatsheet.write(every, dict(BASE, compact_max=COMPACT_MAX), B.ROOT)


if __name__ == '__main__':
    main()
