"""Build the Generative AI and LLM Engineering subject (content/genai/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  How LLMs work             found-topics/   what generative AI is, tokens, embeddings, the transformer inside an
                                            LLM, pretraining and scaling, sampling and context windows
  Prompts and APIs          prompt-topics/  prompt engineering, advanced prompting, calling LLM APIs, structured
                                            output, tool calling
  Retrieval (RAG)           rag-topics/     vector databases, RAG end to end, chunking, hybrid retrieval and
                                            reranking, RAG evaluation, advanced RAG
  Agents and MCP            agents-topics/  the agent loop, workflow patterns, multi agent systems and memory, the
                                            Model Context Protocol, frameworks
  Fine tuning and models    tune-topics/    when to fine tune, LoRA and QLoRA, RLHF and DPO, local models and
                                            quantization, multimodal and diffusion
  Production                prod-topics/    evaluation, guardrails and the OWASP LLM Top 10, LLMOps, serving and
                                            deployment, case studies, careers and revision

The pages reuse tools/cv-build/build.py exactly like tools/eh-build/build.py, with the kits in cvkit, coreaikit,
pykit, mlkit, cykit and gakit.py in this folder. Animations live in assets/gawidgets.js on top of assets/cvviz.js and
MLZ.trace (assets/mlwidgets.js). After the pages are written the Material 3 layer is added with tools/md3-build/inject.py.

Every program runs with plain Python and NumPy, offline, so it also runs in the browser (Pyodide). Code that calls a
real model API is shown as a listing with line notes, never run at build time, because it needs an API key.

Use Python 3.14 (the browser runs Pyodide 314.0.7):
  uv venv /tmp/claude-0/gaenv --python 3.14 && VIRTUAL_ENV=/tmp/claude-0/gaenv uv pip install numpy bs4
  /tmp/claude-0/gaenv/bin/python tools/genai-build/build.py [--part found|prompt|rag|agents|tune|prod] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js genai
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'cv-build'))
import build as B  # noqa: E402

for d in ('ai-build', 'python-build', 'ml-build', 'cyber-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.append(HERE)  # after the import above, so that 'build' still means the Computer Vision builder

SUBJECT = 'genai'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'gawidgets.js']
BASE = {'builder': 'tools/genai-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css'],
        'body': 'cvp aip caip pyp mlp cyp gap', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'GA',
        'name': 'Generative AI and LLM Engineering', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'How LLMs work', 'topics': 'found-topics', 'func': 'gaFoundModules'},
    {'part': 'prompt', 'part_name': 'Prompts and APIs', 'topics': 'prompt-topics', 'func': 'gaPromptModules'},
    {'part': 'rag', 'part_name': 'Retrieval augmented generation', 'topics': 'rag-topics', 'func': 'gaRagModules'},
    {'part': 'agents', 'part_name': 'Agents and MCP', 'topics': 'agents-topics', 'func': 'gaAgentModules'},
    {'part': 'tune', 'part_name': 'Fine tuning and open models', 'topics': 'tune-topics', 'func': 'gaTuneModules'},
    {'part': 'prod', 'part_name': 'Production LLM systems', 'topics': 'prod-topics', 'func': 'gaProdModules'},
]
COMPACT_MAX = 14


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>\n'
            '# It runs offline with plain Python (and NumPy where imported). No API key is needed.\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/genai-build/build.py */\n'
            f'function {fn}() {{ return []; }}\n')
    if stub in text:
        open(path, 'w', encoding='utf-8').write(text.replace(stub, ''))


def main():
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
        B.CFG.update(P, topics=folder, marker='ga-' + P['part'] + '-build')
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
