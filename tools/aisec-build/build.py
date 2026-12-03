"""Build the AI Security and Responsible AI subject (content/ai-security/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations               found-topics/   what AI security and responsible AI are, the AI threat landscape,
                                            responsible AI principles, threat modelling AI systems
  LLM and agent security    llm-topics/     prompt injection defence, jailbreaks and content safety, data leakage
                                            and system prompts, output handling and RAG security, agent and tool
                                            security, unbounded consumption
  Securing ML models        ml-topics/      adversarial examples and robustness, data poisoning and backdoors,
                                            privacy attacks and differential privacy, model extraction, the AI
                                            supply chain
  Responsible AI            resp-topics/    fairness and bias, explainability, transparency and documentation,
                                            deepfakes and content provenance, human oversight
  Governance, risk and law  gov-topics/     model risk management, NIST AI RMF, ISO/IEC 42001, the EU AI Act, AI
                                            laws around the world, impact assessments
  Testing and operations    ops-topics/     AI red teaming in authorised sandboxes, safety evaluation, monitoring
                                            and incident response, the secure AI lifecycle, careers and revision

The subject is about defence. Each attack is named and explained in plain words, and the chapters go deep on how to
prevent, detect, govern and test against it. No chapter teaches how to carry out an attack.

The pages reuse tools/cv-build/build.py exactly like tools/genai-build/build.py, with the kits in cvkit, coreaikit,
pykit, mlkit, cykit, gakit (tools/genai-build) and askit.py in this folder. Animations live in assets/aswidgets.js on
top of assets/cvviz.js and MLZ.trace (assets/mlwidgets.js). The Material 3 layer is added with tools/md3-build/inject.py.

Every program runs with plain Python and NumPy, offline, so it also runs in the browser (Pyodide).

Use Python 3.14 (the browser runs Pyodide 314.0.7):
  uv venv /tmp/claude-0/asenv --python 3.14 && VIRTUAL_ENV=/tmp/claude-0/asenv uv pip install numpy bs4
  /tmp/claude-0/asenv/bin/python tools/aisec-build/build.py [--part found|llm|ml|resp|gov|ops] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js ai-security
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

SUBJECT = 'ai-security'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'aswidgets.js']
BASE = {'builder': 'tools/aisec-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'aisec.css'],
        'body': 'cvp aip caip pyp mlp cyp gap asp', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'AS',
        'name': 'AI Security and Responsible AI', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'asFoundModules'},
    {'part': 'llm', 'part_name': 'LLM and agent security', 'topics': 'llm-topics', 'func': 'asLlmModules'},
    {'part': 'ml', 'part_name': 'Securing ML models', 'topics': 'ml-topics', 'func': 'asMlModules'},
    {'part': 'resp', 'part_name': 'Responsible AI in practice', 'topics': 'resp-topics', 'func': 'asRespModules'},
    {'part': 'gov', 'part_name': 'Governance, risk and law', 'topics': 'gov-topics', 'func': 'asGovModules'},
    {'part': 'ops', 'part_name': 'Testing, operations and careers', 'topics': 'ops-topics', 'func': 'asOpsModules'},
]
COMPACT_MAX = 14


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>\n'
            '# It runs offline with plain Python (and NumPy where imported) on made up data.\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/aisec-build/build.py */\n'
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
        B.CFG.update(P, topics=folder, marker='as-' + P['part'] + '-build')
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
