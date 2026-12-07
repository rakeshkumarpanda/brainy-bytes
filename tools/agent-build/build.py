"""Build the AI Agents and Agentic Workflows subject (content/agents/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations                 found-topics/   what an agent is, the agent loop and its harness, workflow or agent,
                                              how agents grew, and setting up an agent lab
  Tool use                    tools-topics/   designing tools, the tool loop (parallel calls, errors, retries),
                                              structured output, code execution sandboxes, computer and browser use
  Model Context Protocol      mcp-topics/     MCP architecture, building servers, clients and transports, MCP
                                              authorization, the 2026-07-28 stateless revision, Agent Skills and AGENTS.md
  Agent design                design-topics/  context engineering, memory, planning and reasoning, workflow patterns
                                              in depth, human in the loop, durable execution
  Multi agent systems         multi-topics/   when to use many agents, orchestrators and supervisors, handoffs, the
                                              A2A protocol, frameworks compared
  Evaluation and production   eval-topics/    agent evals, graders and judges, benchmarks, tracing with OpenTelemetry,
                                              agent security, cost and latency, careers and revision

The pages reuse tools/cv-build/build.py exactly like tools/aisec-build/build.py, with the kits in cvkit, coreaikit,
pykit, mlkit, cykit, gakit (tools/genai-build) and agkit.py in this folder. Animations live in assets/agwidgets.js
on top of assets/cvviz.js and MLZ.trace (assets/mlwidgets.js). The Material 3 layer is added with
tools/md3-build/inject.py.

Every Python program runs offline with plain Python, so it also runs in the browser (Pyodide) line by line.
TypeScript programs (agkit.tsrun) are compiled with tsc and run with Node when the page is built, the real output
is shown, and the Try button opens them in the Code Playground where they run line by line.

Use Python 3.14 (the browser runs Pyodide 314.0.7):
  uv venv /tmp/claude-0/agenv --python 3.14 && VIRTUAL_ENV=/tmp/claude-0/agenv uv pip install numpy bs4
  /tmp/claude-0/agenv/bin/python tools/agent-build/build.py [--part found|tools|mcp|design|multi|eval] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js agents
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

SUBJECT = 'agents'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'gawidgets.js', 'agwidgets.js']
BASE = {'builder': 'tools/agent-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'aisec.css', 'agents.css'],
        'body': 'cvp aip caip pyp mlp cyp gap asp agp', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'AG',
        'name': 'AI Agents and Agentic Workflows', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'agFoundModules'},
    {'part': 'tools', 'part_name': 'Tool use', 'topics': 'tools-topics', 'func': 'agToolsModules'},
    {'part': 'mcp', 'part_name': 'Model Context Protocol', 'topics': 'mcp-topics', 'func': 'agMcpModules'},
    {'part': 'design', 'part_name': 'Agent design', 'topics': 'design-topics', 'func': 'agDesignModules'},
    {'part': 'multi', 'part_name': 'Multi agent systems', 'topics': 'multi-topics', 'func': 'agMultiModules'},
    {'part': 'eval', 'part_name': 'Evaluation and production', 'topics': 'eval-topics', 'func': 'agEvalModules'},
]
COMPACT_MAX = 14


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>\n'
            '# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/agent-build/build.py */\n'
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
    import agkit
    pyfiles.header = header
    every = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        if not [f for f in os.listdir(folder) if f.endswith('.py')]:
            continue
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='ag-' + P['part'] + '-build')
        agkit.TS.clear()
        if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
            chs = B.chapters()
            for T in chs:
                T['part'], T['part_name'] = P['part'], P['part_name']
        else:
            drop_placeholder(P['func'])
            chs = B.build(args)
            out = os.path.join(B.ROOT, 'content', SUBJECT, 'files')
            pyfiles.write_all([T for T in chs if not args or T['slug'] in args], out)
            agkit.write_ts(out, args)
        every += chs
    pages = sorted(glob.glob(os.path.join(B.ROOT, 'content', SUBJECT, '*.html')))
    if pages:
        subprocess.run([sys.executable, os.path.join(TOOLS, 'md3-build', 'inject.py'), *pages], check=True,
                       stdout=subprocess.DEVNULL)
    if fast or not every:
        return
    if not only and not args:
        agkit.check_planned()
    import cheatsheet
    cheatsheet.write(every, dict(BASE, compact_max=COMPACT_MAX), B.ROOT)


if __name__ == '__main__':
    main()
