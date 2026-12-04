"""Build the Performance Testing with Apache JMeter subject (content/jmeter/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations          found-topics/   what performance testing is, the kinds of tests, the numbers that matter,
                                       the performance testing life cycle
  Setup and first plan setup-topics/   installing Java and JMeter on Windows, macOS and Linux, the GUI and how
                                       elements run, the first test plan, properties, plugins and configuration files
  Building test plans  build-topics/   thread groups, HTTP requests and managers, recording, logic controllers,
                                       timers, assertions, listeners
  Data and scripting   data-topics/    CSV data and functions, extractors, correlation, Groovy scripting, REST APIs,
                                       JDBC and other protocols
  Running at scale     run-topics/     CLI mode, the HTML dashboard, distributed testing, live monitoring, CI/CD
  Analysis and pro     pro-topics/     reading results and finding bottlenecks, workload models, tuning JMeter,
                                       JMeter in the cloud, tools, projects and careers

The pages reuse tools/cv-build/build.py like tools/aisec-build/build.py, with the kits in cvkit, coreaikit, pykit,
mlkit, cykit, gakit and jmkit.py in this folder. Animations live in assets/jmwidgets.js on top of assets/cvviz.js and
MLZ.trace (assets/mlwidgets.js).

Every test plan (jmkit.jplan) is a real .jmx file, written with jmx.py and run with Apache JMeter 5.6.3 in CLI mode
against the Brainy Shop practice server (app/shop.py). Results are cached in runs.json. Every Python program runs
with plain Python, so it also runs in the browser (Pyodide).

Helpers:
  app/shop.py          the Brainy Shop practice server (--workers and --work-ms make it slow on purpose)
  app/influx_catch.py  a tiny stand in for InfluxDB on port 8086 that prints the line protocol the Backend Listener sends
  app/perf_gate.py     reads statistics.json of a dashboard and exits 1 when a label breaks the goals (Run 2.3)
  screens/gui.py       takes the real GUI screenshots in content/jmeter/img under Xvfb
  screens/recorded.jmx and screens/report-mix.jmx   the plans behind the recorder and dashboard screenshots
The JDBC chapter needs the H2 driver jar (h2-2.2.224.jar from Maven Central) in $JMETER_HOME/lib. sqlite-jdbc does not
work with JMeter Update statements.

Setup (once):
  curl -O https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz   (check its .sha512, then untar)
  export JMETER_HOME=/path/to/apache-jmeter-5.6.3       (default /tmp/claude-0/jm/apache-jmeter-5.6.3)
  uv venv /tmp/claude-0/jmenv --python 3.14 && VIRTUAL_ENV=/tmp/claude-0/jmenv uv pip install numpy bs4
Build:
  /tmp/claude-0/jmenv/bin/python tools/jmeter-build/build.py [--part found|setup|build|data|run|pro] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. A full build (no --part, no slug) also prunes unused runs from runs.json.
The search index:  node tools/search-build/build.js jmeter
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

SUBJECT = 'jmeter'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'jmwidgets.js']
BASE = {'builder': 'tools/jmeter-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'jmeter.css'],
        'body': 'cvp aip caip pyp mlp cyp gap jmp', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'JM',
        'name': 'Performance Testing with JMeter', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'jmFoundModules'},
    {'part': 'setup', 'part_name': 'Setup and first plan', 'topics': 'setup-topics', 'func': 'jmSetupModules'},
    {'part': 'build', 'part_name': 'Building test plans', 'topics': 'build-topics', 'func': 'jmBuildModules'},
    {'part': 'data', 'part_name': 'Data and scripting', 'topics': 'data-topics', 'func': 'jmDataModules'},
    {'part': 'run', 'part_name': 'Running at scale', 'topics': 'run-topics', 'func': 'jmRunModules'},
    {'part': 'pro', 'part_name': 'Analysis and pro skills', 'topics': 'pro-topics', 'func': 'jmProModules'},
]
COMPACT_MAX = 14


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>\n'
            '# It runs offline with plain Python on made up or recorded test results.\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/jmeter-build/build.py */\n'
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
    import jmkit
    pyfiles.header = header
    files = os.path.join(B.ROOT, 'content', SUBJECT, 'files')
    os.makedirs(files, exist_ok=True)
    shutil.copy(os.path.join(HERE, 'app', 'shop.py'), os.path.join(files, 'shop.py'))
    every = []
    try:
        for P in PARTS:
            folder = os.path.join(HERE, P['topics'])
            if not [f for f in os.listdir(folder) if f.endswith('.py')]:
                continue
            B.CFG.clear()
            B.CFG.update(BASE)
            B.CFG.update(P, topics=folder, marker='jm-' + P['part'] + '-build')
            if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
                chs = B.chapters()
                for T in chs:
                    T['part'], T['part_name'] = P['part'], P['part_name']
            else:
                drop_placeholder(P['func'])
                chs = B.build(args)
                pyfiles.write_all([T for T in chs if not args or T['slug'] in args], files)
            every += chs
    finally:
        if jmkit._shop:
            jmkit._shop[1].terminate()
    jmkit.save_runs(prune=not only and not args)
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
