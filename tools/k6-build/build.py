"""Build the Grafana k6 subject (content/k6/) from the topic files in this folder.

Seven sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Performance testing foundations  found-topics/    what performance testing is, test types, metrics and percentiles,
                                                    workload modelling, the tools and how k6 works inside
  Getting started                  start-topics/    install on Windows, macOS, Linux, Docker, first test, the test
                                                    lifecycle, HTTP requests, options and configuration
  Scripting                        script-topics/   checks and assertions, thresholds, metrics, tags and groups, data
                                                    parameterisation, correlation and auth, modules and extensions
  Load modelling                   load-topics/     scenarios, closed model executors, open model executors, load
                                                    profiles for each test type
  Protocols and browser            proto-topics/    WebSockets, gRPC, the browser module, recording with k6 Studio
  Results and observability        results-topics/  summary and handleSummary, web dashboard and file outputs,
                                                    Grafana with InfluxDB, Prometheus and OpenTelemetry, Grafana Cloud
  Automation and pro               pro-topics/      CI pipelines, finding bottlenecks, best practices, a full project

The pages reuse tools/cv-build/build.py like tools/aisec-build/build.py, with the kits cvkit, coreaikit, cykit, gakit
and k6kit.py in this folder. Every k6 script runs for real with k6 v2.4.0 against the Bytes Cafe practice app
(practice/cafe.mjs), and the results are cached in runs.json. Animations live in assets/k6widgets.js, the in-page
practice lab in assets/k6lab.js. The Material 3 layer is added with tools/md3-build/inject.py.

One time set up:   sh tools/k6-build/setup.sh
Build:             python3 tools/k6-build/build.py [--part found|start|script|load|proto|results|pro] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js k6
The interview page:  python3 tools/interview-build/build.py k6
"""
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'cv-build'))
import build as B  # noqa: E402

for d in ('ai-build', 'python-build', 'ml-build', 'cyber-build', 'genai-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.append(HERE)  # after the import above, so that 'build' still means the Computer Vision builder
import k6kit  # noqa: E402

SUBJECT = 'k6'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'setri.js', 'k6lab.js', 'k6widgets.js']
BASE = {'builder': 'tools/k6-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'se.css', 'k6.css'],
        'body': 'cvp aip caip pyp mlp cyp gap sep k6p', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'K6',
        'name': 'Performance Testing with k6', 'min_calc': 6, 'min_assign': 0}
PARTS = [
    {'part': 'found', 'part_name': 'Performance testing foundations', 'topics': 'found-topics', 'func': 'k6FoundModules'},
    {'part': 'start', 'part_name': 'Getting started', 'topics': 'start-topics', 'func': 'k6StartModules'},
    {'part': 'script', 'part_name': 'Scripting', 'topics': 'script-topics', 'func': 'k6ScriptModules'},
    {'part': 'load', 'part_name': 'Load modelling', 'topics': 'load-topics', 'func': 'k6LoadModules'},
    {'part': 'proto', 'part_name': 'Protocols and browser', 'topics': 'proto-topics', 'func': 'k6ProtoModules'},
    {'part': 'results', 'part_name': 'Results and observability', 'topics': 'results-topics', 'func': 'k6ResultsModules'},
    {'part': 'pro', 'part_name': 'Automation and pro', 'topics': 'pro-topics', 'func': 'k6ProModules'},
]
COMPACT_MAX = 14


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/k6-build/build.py */\n'
            f'function {fn}() {{ return []; }}\n')
    if stub in text:
        open(path, 'w', encoding='utf-8').write(text.replace(stub, ''))


def write_files():
    d = os.path.join(B.ROOT, 'content', SUBJECT, 'files')
    os.makedirs(d, exist_ok=True)
    for k, src in k6kit.FILES.items():
        head = (f'// {k}.js from the Brainy Bytes k6 subject.\n'
                '// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run '
                f'{k}.js\n')
        open(os.path.join(d, k + '.js'), 'w', encoding='utf-8').write(head + src + '\n')
    for f in ('cafe.mjs', 'cafe.proto', 'package.json'):  # the practice app, so a learner can run every example at home
        shutil.copyfile(os.path.join(HERE, 'practice', f), os.path.join(d, f))


def main():
    args = sys.argv[1:]
    only, fast = None, False
    if '--fast' in args:
        fast = True
        args.remove('--fast')
    if args[:1] == ['--part']:
        only, args = args[1], args[2:]
    every = []
    try:
        for P in PARTS:
            folder = os.path.join(HERE, P['topics'])
            if not os.path.isdir(folder) or not [f for f in os.listdir(folder) if f.endswith('.py')]:
                continue
            B.CFG.clear()
            B.CFG.update(BASE)
            B.CFG.update(P, topics=folder, marker='k6-' + P['part'] + '-build')
            if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
                chs = B.chapters()
                for T in chs:
                    T['part'], T['part_name'] = P['part'], P['part_name']
            else:
                drop_placeholder(P['func'])
                chs = B.build(args)
            every += chs
    finally:
        k6kit.stop()
    write_files()
    pages = sorted(glob.glob(os.path.join(B.ROOT, 'content', SUBJECT, '*.html')))
    for pg in pages:  # a {{ written inside an f-string expression is not unescaped and leaks into the page
        if '{{' in open(pg, encoding='utf-8').read():
            raise SystemExit(f'{os.path.basename(pg)}: a literal {{{{ leaked into the page, use single braces inside {{...}} expressions')
    if pages:
        subprocess.run([sys.executable, os.path.join(TOOLS, 'md3-build', 'inject.py'), *pages], check=True,
                       stdout=subprocess.DEVNULL)
    if fast or not every:
        return
    import cheatsheet
    cheatsheet.write(every, dict(BASE, compact_max=COMPACT_MAX), B.ROOT)


if __name__ == '__main__':
    main()
