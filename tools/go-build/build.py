"""Build the Go Programming subject (content/golang/) from the topic files in this folder.

Seven sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations                 found-topics/  what Go is, installing Go on Windows, macOS and Linux, variables and types,
                                             control flow, functions, packages and modules
  Data, types and errors      data-topics/   arrays and slices, maps, strings and runes, structs and methods, interfaces,
                                             errors, generics, iterators
  Concurrency                 conc-topics/   goroutines, channels, select, the sync package, context, patterns, the race
                                             detector and the memory model
  Standard library and tools  std-topics/    fmt, io and files, JSON, time, testing, fuzzing, the Go tools
  Building real systems       web-topics/    HTTP servers, REST APIs, databases, gRPC, command line tools, Docker and the cloud
  Under the hood and career   pro-topics/    the runtime and garbage collector, performance, idiomatic design, security,
                                             interviews and careers

The pages reuse tools/cv-build/build.py like the other subjects, with the kits in cvkit, coreaikit, pykit, cykit, gakit
and gokit.py in this folder. Animations live in assets/gowidgets.js on top of assets/cvviz.js and MLZ.trace
(assets/mlwidgets.js). The line by line viewer of the Go programs is assets/gostep.js. The Material 3 layer is added
with tools/md3-build/inject.py.

Every Go program runs with the real Go toolchain (Go 1.27, downloaded by GOTOOLCHAIN) and with the browser Go runner
of the Code Playground (tools/go-runner) that records it line by line. See gokit.py. Results are cached in .cache/.

  python3 tools/go-build/build.py [--part found|data|conc|std|web|svc|pro] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. --fast with --part loads only that part, so the other parts' programs are not run. The search index:  node tools/search-build/build.js golang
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

SUBJECT = 'golang'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'gostep.js', 'gowidgets.js']
BASE = {'builder': 'tools/go-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'genai.css', 'golang.css'],
        'body': 'cvp aip caip pyp mlp gap gop', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'GO',
        'name': 'Go Programming', 'min_calc': 6, 'min_assign': 0}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'goFoundModules'},
    {'part': 'data', 'part_name': 'Data, types and errors', 'topics': 'data-topics', 'func': 'goDataModules'},
    {'part': 'conc', 'part_name': 'Concurrency', 'topics': 'conc-topics', 'func': 'goConcModules'},
    {'part': 'std', 'part_name': 'Standard library and tools', 'topics': 'std-topics', 'func': 'goStdModules'},
    {'part': 'web', 'part_name': 'Building real systems', 'topics': 'web-topics', 'func': 'goWebModules'},
    {'part': 'svc', 'part_name': 'Go services', 'topics': 'svc-topics', 'func': 'goSvcModules',
     'css': BASE['css'] + ['clearwhy.css'], 'widgets': WIDGETS + ['clearwhy.js', 'gosvcviz.js', 'gosvcviz2.js']},
    {'part': 'pro', 'part_name': 'Under the hood and career', 'topics': 'pro-topics', 'func': 'goProModules'},
]
COMPACT_MAX = 14


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/go-build/build.py */\n'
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
    every = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        if not [f for f in os.listdir(folder) if f.endswith('.py')]:
            continue
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='go-' + P['part'] + '-build')
        if fast and only and P['part'] != only:
            continue  # the cheatsheet is skipped with --fast, so the other parts are not needed
        if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
            chs = B.chapters()
            for T in chs:
                T['part'], T['part_name'] = P['part'], P['part_name']
        else:
            drop_placeholder(P['func'])
            chs = B.build(args)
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
