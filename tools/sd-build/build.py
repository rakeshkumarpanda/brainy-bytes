"""Build the System Design subject (content/system-design/) from the topic files in this folder.

Eight sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations                          found-topics/    what a server is, networking that changes designs, numbers
                                                        and estimation, requirements and availability, the method
  Building blocks                      blocks-topics/   load balancers, caches, CDNs, blob storage, queues, rate
                                                        limits, search
  Data and storage                     data-topics/     data models, storage engines, encoding, replication,
                                                        partitioning, databases at scale
  Distributed systems theory           dist-topics/     partial failure, clocks and ids, consistency, consensus,
                                                        transactions
  Data in motion                       motion-topics/   logs and Kafka, delivery guarantees, workflows, batch and
                                                        stream processing
  Backend engineering                  backend-topics/  API styles, realtime, auth, multi tenancy, service anatomy,
                                                        resilience, microservices, testing
  Production                           prod-topics/     observability, SRE, deploy safety, data migrations, multi
                                                        region, compute and cost, security and privacy
  Interviews: cases, rounds and staff  iv-topics/       twelve case studies, low level design, staff level, mocks

The pages reuse tools/cv-build/build.py exactly like tools/fde-build/build.py, with the kits cvkit, coreaikit, pykit,
cykit, gakit and sdkit.py in this folder. Animations use CW.trace (assets/clearwhy.js). Each part keeps its
animations in assets/sdw-<part>.js (and sdw-<part>2.js), on top of the shared helpers in assets/sdwidgets.js.
The Material 3 layer is added with tools/md3-build/inject.py. Words for the frame: assets/why/system-design.js.

Programs made with K.code run with plain Python, offline, so they also run in the browser (Pyodide). Programs that
need Postgres 16, redis-server or real sockets use sdkit.real(), pg() or redis(): they run on real servers when the
page is built and the page shows their recorded output (see sdkit.py and README.md).

Use Python 3.14 (the browser runs Pyodide 314.0.7) and Node 22 or newer:
  uv venv /tmp/sd-env --python 3.14 && VIRTUAL_ENV=/tmp/sd-env uv pip install numpy bs4 pyyaml "psycopg[binary]" redis
  SD_PG_PORT=5501 SD_REDIS_PORT=6501 /tmp/sd-env/bin/python tools/sd-build/build.py [--part found|blocks|...] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. With slugs, only those chapters are built and the catalog block of their section
holds only them until the next build of the whole section, so finish with a build of every part.
Several writers may build at once: the build takes a lock (/tmp/sd-build.lock) around the catalog and page writes.
The search index:  node tools/search-build/build.js system-design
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

SUBJECT = 'system-design'
COMMON = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'aswidgets.js', 'gawidgets.js',
          'clearwhy.js', 'fdwidgets.js', 'sdwidgets.js']
BASE = {'builder': 'tools/sd-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'cyber.css', 'genai.css', 'aisec.css', 'clearwhy.css', 'sd.css'],
        'body': 'cvp aip caip pyp mlp cyp gap asp sdp', 'subject': SUBJECT, 'badge': 'SD',
        'name': 'System Design', 'min_calc': 6}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'sdFoundModules'},
    {'part': 'blocks', 'part_name': 'Building blocks', 'topics': 'blocks-topics', 'func': 'sdBlocksModules'},
    {'part': 'data', 'part_name': 'Data and storage', 'topics': 'data-topics', 'func': 'sdDataModules'},
    {'part': 'dist', 'part_name': 'Distributed systems theory', 'topics': 'dist-topics', 'func': 'sdDistModules'},
    {'part': 'motion', 'part_name': 'Data in motion', 'topics': 'motion-topics', 'func': 'sdMotionModules'},
    {'part': 'backend', 'part_name': 'Backend engineering', 'topics': 'backend-topics', 'func': 'sdBackendModules'},
    {'part': 'prod', 'part_name': 'Production', 'topics': 'prod-topics', 'func': 'sdProdModules'},
    {'part': 'iv', 'part_name': 'Interviews: cases, rounds and staff level', 'topics': 'iv-topics', 'func': 'sdIvModules'},
]
COMPACT_MAX = 16
LOCK = '/tmp/sd-build.lock'


def widgets(part):
    extra = [f for f in (f'sdw-{part}{n}.js' for n in ('', 2, 3, 4)) if os.path.exists(os.path.join(B.ROOT, 'assets', f))]
    return COMMON + extra


def header(T, what):
    return (f'# {T["badge"]} {T["title"]}\n# {what}\n'
            '# From the Brainy Bytes System Design subject. Run it with: python3 <this file>\n'
            '# It runs offline with plain Python on made up data.\n')


def real_header(T, key):
    if key.endswith('.sql'):
        return (f'-- {T["badge"]} {T["title"]}\n-- Program "{key}" from the lesson, from the Brainy Bytes System Design subject.\n'
                '-- Run it on your own Postgres 16 in an empty database: psql -X -a -f ' + key + '\n')
    return (f'# {T["badge"]} {T["title"]}\n# Program "{key}" from the lesson, from the Brainy Bytes System Design subject.\n'
            '# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,\n'
            '# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.\n')


def write_real(chs):
    import sdkit
    for T in chs:
        progs = sdkit.REAL.get(T['slug'], {})
        if not progs:
            continue
        d = os.path.join(B.ROOT, 'content', SUBJECT, 'files', T['slug'])
        os.makedirs(d, exist_ok=True)
        for key, src in progs.items():
            open(os.path.join(d, key), 'w', encoding='utf-8').write(real_header(T, key) + '\n' + src + '\n')


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/sd-build/build.py */\n'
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
        if only not in [P['part'] for P in PARTS]:
            raise SystemExit(f'--part must be one of {[P["part"] for P in PARTS]}')
    import langkit
    import pyfiles
    pyfiles.header = header
    lock = open(LOCK, 'w')
    every = []
    tmp = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        files = sorted(f for f in os.listdir(folder) if f.endswith('.py')) if os.path.isdir(folder) else []
        if not files:
            continue
        mine = (not only or P['part'] == only) and (not args or any(a in ' '.join(files) for a in args))
        if args and mine:
            # build only the named chapters: a folder with just those files, so a half written chapter of another
            # writer in the same section cannot stop this build
            t = tempfile.mkdtemp(prefix='sd-build-')
            tmp.append(t)
            for f in files:
                if any(a in f for a in args):
                    os.symlink(os.path.join(folder, f), os.path.join(t, f))
            folder = t
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='sd-' + P['part'] + '-build', widgets=widgets(P['part']))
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
            mine_chs = [T for T in chs if not args or T['slug'] in args]
            pyfiles.write_all(mine_chs, os.path.join(B.ROOT, 'content', SUBJECT, 'files'))
            write_real(mine_chs)
            langkit.write(mine_chs, os.path.join(B.ROOT, 'content', SUBJECT))
        every += chs
    for t in tmp:
        shutil.rmtree(t, ignore_errors=True)
    if fast or not every or args or only:
        return
    import cheatsheet
    cheatsheet.write(every, dict(BASE, compact_max=COMPACT_MAX), B.ROOT)
    for f in ('cheatsheet.html', 'cheatsheet-compact.html'):
        p = os.path.join(B.ROOT, 'content', SUBJECT, f)
        if os.path.exists(p):
            subprocess.run([sys.executable, os.path.join(TOOLS, 'md3-build', 'inject.py'), p], check=True, stdout=subprocess.DEVNULL)


if __name__ == '__main__':
    main()
