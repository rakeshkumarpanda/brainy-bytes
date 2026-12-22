"""Build the Forward Deployed Engineer subject (content/fde/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Role and the field          role-topics/   the role, the engagement life cycle, onsite work, stakeholders, writing
  Discovery and scoping       disc-topics/   discovery, system maps, use case choice, decomposition, scope and SOW
  Build and prove             build-topics/  prototypes, demos, system design, the AI app skeleton, RAG and agents in
                                             the field, evals as acceptance tests
  The customer's environment  env-topics/    networks and certificates, SSO and SCIM, security review, compliance,
                                             data access, integrations, pipelines
  Ship and operate            ship-topics/   containers and Kubernetes, cloud, on-prem and air-gapped, IaC and safe
                                             releases, observability and cost, incidents
  Hand over and grow          grow-topics/   handover, the product feedback loop, reuse, career, interviews, capstone

The pages reuse tools/cv-build/build.py exactly like tools/rag-build/build.py, with the kits in cvkit, coreaikit,
pykit, cykit, gakit and fdkit.py in this folder. Animations use CW.trace (assets/clearwhy.js), which adds the
clear-why panels (question card, rule strip, notepad, code line panel, takeaway bar) to MLZ.trace. Each part keeps its
animations in assets/fdw-<part>.js (and fdw-<part>2.js), on top of the shared helpers in assets/fdwidgets.js.
The Material 3 layer is added with tools/md3-build/inject.py.

Every Python program runs with plain Python, offline, so it also runs in the browser (Pyodide). Models, clouds and
customer systems are small stand ins written in the program itself. TypeScript runs with Node when the page is built.

Use Python 3.14 (the browser runs Pyodide 314.0.7) and Node 22 or newer:
  uv venv /tmp/claude-0/fdenv --python 3.14 && VIRTUAL_ENV=/tmp/claude-0/fdenv uv pip install numpy bs4 pyyaml
  /tmp/claude-0/fdenv/bin/python tools/fde-build/build.py [--part role|disc|build|env|ship|grow] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. With slugs, only those chapters are built and the catalog block of their section
holds only them until the next build of the whole section, so finish with a build of every part.
Several writers may build at once: the build takes a lock (/tmp/fde-build.lock) around the catalog and page writes.
The search index:  node tools/search-build/build.js fde
"""
import fcntl
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'cv-build'))
import build as B  # noqa: E402

for d in ('ai-build', 'python-build', 'ml-build', 'cyber-build', 'genai-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.append(HERE)  # after the import above, so that 'build' still means the Computer Vision builder

SUBJECT = 'fde'
COMMON = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'aswidgets.js', 'gawidgets.js',
          'clearwhy.js', 'fdwidgets.js']
BASE = {'builder': 'tools/fde-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'aisec.css', 'clearwhy.css', 'fde.css'],
        'body': 'cvp aip caip pyp mlp cyp gap asp fdp', 'subject': SUBJECT, 'badge': 'FD',
        'name': 'Forward Deployed Engineer', 'min_calc': 6}
PARTS = [
    {'part': 'role', 'part_name': 'Role and the field', 'topics': 'role-topics', 'func': 'fdRoleModules'},
    {'part': 'disc', 'part_name': 'Discovery and scoping', 'topics': 'disc-topics', 'func': 'fdDiscModules'},
    {'part': 'build', 'part_name': 'Build and prove', 'topics': 'build-topics', 'func': 'fdBuildModules'},
    {'part': 'env', 'part_name': 'The customer\u2019s environment', 'topics': 'env-topics', 'func': 'fdEnvModules'},
    {'part': 'ship', 'part_name': 'Ship and operate', 'topics': 'ship-topics', 'func': 'fdShipModules'},
    {'part': 'grow', 'part_name': 'Hand over and grow', 'topics': 'grow-topics', 'func': 'fdGrowModules'},
]
COMPACT_MAX = 14


def widgets(part):
    extra = [f for f in (f'fdw-{part}.js', f'fdw-{part}2.js') if os.path.exists(os.path.join(B.ROOT, 'assets', f))]
    return COMMON + extra


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>\n'
            '# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/fde-build/build.py */\n'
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
    lock = open('/tmp/fde-build.lock', 'w')
    every = []
    tmp = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        files = sorted(f for f in os.listdir(folder) if f.endswith('.py'))
        if not files:
            continue
        mine = (not only or P['part'] == only) and (not args or any(a in ' '.join(files) for a in args))
        if args and mine:
            # build only the named chapters: a folder with just those files, so a half written chapter of another
            # writer in the same section cannot stop this build
            t = tempfile.mkdtemp(prefix='fde-')
            tmp.append(t)
            for f in files:
                if any(a in f for a in args):
                    os.symlink(os.path.join(folder, f), os.path.join(t, f))
            folder = t
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='fd-' + P['part'] + '-build', widgets=widgets(P['part']))
        if not mine:
            if args or only:
                continue
            chs = B.chapters()
            for T in chs:
                T['part'], T['part_name'] = P['part'], P['part_name']
        else:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                chs = B.build(args)
                drop_placeholder(P['func'])
                built = [os.path.join(B.ROOT, 'content', SUBJECT, T['slug'] + '.html') for T in chs if not args or T['slug'] in args]
                subprocess.run([sys.executable, os.path.join(TOOLS, 'md3-build', 'inject.py'), *built], check=True,
                               stdout=subprocess.DEVNULL)
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)
            pyfiles.write_all([T for T in chs if not args or T['slug'] in args], os.path.join(B.ROOT, 'content', SUBJECT, 'files'))
        every += chs
    for t in tmp:
        shutil.rmtree(t, ignore_errors=True)
    if fast or not every or args or only:
        return
    import cheatsheet
    cheatsheet.write(every, dict(BASE, compact_max=COMPACT_MAX), B.ROOT)


if __name__ == '__main__':
    main()
