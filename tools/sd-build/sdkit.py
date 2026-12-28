"""Boxes the System Design topic files use on top of cvkit, coreaikit, pykit, cykit and gakit.

    see(sid, tid, title, why)   a card that links to a chapter of another subject, or to a chapter of this one.
                                The (subject, topic) pair is checked against data/catalog.js loaded with Node, so a
                                bare id such as 'networking' must really be a topic of that subject. Chapters of this
                                subject that are not built yet are allowed when they are in PLANNED (all 62 sd- ids
                                of the plan in /mnt/project-files/system-design-course/final.md).
    story(title, when, text, src)
                                a real incident told simply, with its date and an https link to the primary source
    field(title, rows)          a "what it looks like in production" box: rows are (what happens, what a good
                                engineer does)
    cfg(title, src, notes, lang)
                                a config file or listing that is not a program: 'yaml', 'json' (both parsed at build
                                time, so a broken file stops the build), 'sql', 'http', 'bash', 'text', 'ini', 'dns'
    ts(title, src, notes)       a TypeScript program with no imports, run with Node (type stripping) at build time
    tmpl(title, text)           a ready to copy template (design doc section, interview notes, a requirements sheet)

  Programs that need a real server. They run with the build's own Python (the venv in README.md, which has psycopg
  and redis), their real output is recorded in .runs.json and shown under the listing, and the page tells the
  reader to run them on their own computer (sockets, Postgres and Redis do not run in the browser). Each program
  is also written to content/system-design/files/<slug>/<key>.py for download.

    real(key, src, notes=None, title=None, needs=(), why='', uses=())
                                Python that needs real services. needs is a tuple of 'pg', 'redis', 'http', 'pgs', 'kafka' and
                                'kafkas'.
                                uses names earlier real() programs of the same chapter that this one imports, they
                                are put next to it (used by sd-replication for its module cluster.py).
                                The program reads where they are from the environment:
                                  'pg'     SD_PG_DSN (a fresh empty database made for this run and dropped after),
                                           plus PGHOST, PGPORT, PGUSER, PGDATABASE for psql
                                  'redis'  SD_REDIS_URL (redis://127.0.0.1:<port>/0, flushed before the run)
                                  'http'   SD_HTTP_PORT, a free port the program may start its own server on
                                  'kafka'  SD_KAFKA, host:port of a fresh single Apache Kafka broker (KRaft), made for this run
                                           and thrown away after it. SD_KAFKA_HOME is the unpacked Kafka folder
                                  'kafkas' SD_KAFKA_HOME and SD_KAFKA_PORTS, six free ports: the program starts and stops
                                           Kafka servers of its own (sd-logs-streams has the module brokers.py for it)
                                  'pgs'    SD_PG_PORTS, three free ports (SD_PG_PORT + 1 to + 3) on which the program
                                           starts and stops Postgres servers of its own (primary and standbys)
    pg(key, src, notes=None, title=None, why='')
                                real(..., needs=('pg',)) when src is Python. When src is SQL (no 'import' line),
                                it runs with psql -X -a -v ON_ERROR_STOP=1 in a fresh database and the page shows
                                each statement followed by what Postgres answered.
    redis(key, src, notes=None, title=None, why='')
                                real(..., needs=('redis',))

  The servers are started once per build, lazily, on ports from the environment:
    SD_PG_PORT     (default 5501)  a throwaway Postgres 16 cluster in /tmp/sd-build-pg-<port>, stopped and deleted
                                   when the build ends
    SD_REDIS_PORT  (default 6501)  redis-server with --save "" (nothing on disk), shut down when the build ends
    SD_HTTP_PORT   (default 8601)  handed to the program, the build does not listen on it
    SD_KAFKA_PORT  (default 9592)  Kafka, this port and the next one. 'kafkas' programs get this port + 2 to + 7
    SD_KAFKA_HOME  (default /tmp/sd-kafka)  an unpacked Apache Kafka, see README.md. Only needed when a program with
                                   'kafka' or 'kafkas' is not in the cache yet
  Give every agent that builds at the same time its own ports. SD_RERUN=1 ignores the cache and runs every real
  program again.

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes in prose.
"""
import atexit
import hashlib
import html as _h
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

from gakit import setup, lab, stack, api  # noqa: F401  (re-exported for the topic files)
from pykit import show, STATE as PYSTATE

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(HERE, '.runs.json')
PGBIN = '/usr/lib/postgresql/16/bin'
_pairs = None
_cache = None
# downloads of the real() programs: {slug: {key: src}}, written by build.py
REAL = {}
# the servers of each real() program, for the same program in other languages: {slug: {key: (kind, needs, output)}}
META = {}

# every chapter of the plan (final.md): links to them are allowed before they are built
PLANNED = {'sd-' + s for s in (
    'what-is-a-server networking numbers requirements interview-method '
    'load-balancing caching cdn-edge blob-storage queues rate-limiting search '
    'db-basics data-models storage-engines encoding replication partitioning databases-at-scale sketches '
    'partial-failure clocks-ids consistency consensus transactions '
    'logs-streams delivery workflows batch-stream '
    'api-design realtime identity auth-architecture multi-tenancy backend-anatomy resilience microservices testing-systems '
    'observability sre deploy-safety data-migrations multi-region containers compute-cost security-privacy '
    'case-shortener case-feed case-chat case-collab case-geo case-booking case-money case-media '
    'case-crawler-scheduler case-analytics case-kv case-llm oop-patterns lld staff mock').split()}
assert len(PLANNED) == 62

FUNCS = ['sdFoundModules', 'sdBlocksModules', 'sdDataModules', 'sdDistModules', 'sdMotionModules', 'sdBackendModules',
         'sdProdModules', 'sdIvModules']

_LOADER = r'''
const fs = require('fs'), vm = require('vm');
const w = {};
const ctx = { window: w };
const src = fs.readFileSync(process.argv[1], 'utf8');
for (const m of src.matchAll(/function (\w+Modules)\(\)/g)) ctx[m[1]] = () => [];
vm.runInNewContext(src, ctx);
const out = {};
for (const s of w.CATALOG.subjects) {
  const ids = out[s.id] = [];
  for (const m of s.modules || []) for (const t of m.topics || []) ids.push(t.id);
}
process.stdout.write(JSON.stringify(out));
'''


def _catalog_pairs():
    global _pairs
    if _pairs is None:
        r = subprocess.run(['node', '-e', _LOADER, os.path.join(ROOT, 'data', 'catalog.js')], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise SystemExit('could not load data/catalog.js with node:\n' + r.stderr[-1500:])
        _pairs = {k: set(v) for k, v in json.loads(r.stdout).items()}
    return _pairs


def see(sid, tid, title, why):
    base = tid.split('#')[0]
    ok = base in _catalog_pairs().get(sid, set()) or (sid == 'system-design' and base in PLANNED)
    if not ok:
        raise SystemExit(f'see(): topic {base} is not a topic of subject {sid} in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def story(title, when, text, src):
    if not src.startswith('https://'):
        raise SystemExit(f'story "{title}": give the https link of the source')
    return (f'<div class="sd-story"><div class="sd-sh"><b>{title}</b><small>{when}</small></div><div>{text}</div>'
            f'<a href="{_h.escape(src)}" target="_blank" rel="noopener">Read the source</a></div>')


def field(title, rows):
    items = ''.join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in rows)
    return (f'<div class="sd-field"><b>In production: {title}</b><div class="tw"><table><thead><tr><th>What happens</th>'
            f'<th>What a good engineer does</th></tr></thead><tbody>{items}</tbody></table></div></div>')


def tmpl(title, text):
    return (f'<div class="sd-tmpl"><div class="sd-sh"><b>Template: {title}</b><small>copy and adapt</small></div>'
            f'<pre>{_h.escape(text.strip(chr(10)))}</pre></div>')


# ------------------------------------------------------------------------------------------------ cache
def _load():
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    return _cache


def _save(k, v):
    c = _load()
    c[k] = v
    # another writer may have added runs since this build started, so merge before saving
    disk = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    disk.update(c)
    json.dump(disk, open(CACHE, 'w', encoding='utf-8'))


def _notes(notes):
    nl = ''.join(f'<li><b>Line {n}</b> {t}</li>' for n, t in sorted((notes or {}).items()))
    return f'<ol class="pl-notes">{nl}</ol>' if nl else ''


def _check_notes(what, src, notes):
    n = len(src.split('\n'))
    for k in (notes or {}):
        if not 1 <= k <= n:
            raise SystemExit(f'{what}: a note points at line {k}, but the listing has {n} lines')


# ------------------------------------------------------------------------------------------------ listings
def ts(title, src, notes=None):
    src = src.strip('\n')
    if re.search(r'^\s*(import|export)\s', src, re.M) or re.search(r'\benum\s+\w+', src):
        raise SystemExit(f'ts "{title}": no imports, exports or enums, so it runs in Node and in the Code Playground')
    _check_notes(f'ts "{title}"', src, notes)
    k = 'ts:' + hashlib.sha256(src.encode()).hexdigest()[:24]
    c = _load()
    if k not in c or os.environ.get('SD_RERUN'):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'main.ts')
            open(f, 'w', encoding='utf-8').write(src + '\n')
            r = subprocess.run(['node', '--experimental-strip-types', '--no-warnings', f], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise SystemExit(f'ts "{title}" failed:\n{r.stderr[-1500:]}')
        _save(k, r.stdout.rstrip('\n'))
    return (f'<div class="pl rg-ts"><div class="pl-h"><span>{title}</span><small>TypeScript</small></div>'
            f'<pre class="src">{_h.escape(src)}</pre>'
            f'<div class="rg-tsout"><b>Output (Node.js, recorded when this page was built)</b><pre>{_h.escape(_load()[k])}</pre></div>'
            f'{_notes(notes)}</div>')


LANGS = {'yaml': 'YAML', 'json': 'JSON', 'sql': 'SQL', 'http': 'HTTP', 'bash': 'Shell', 'text': 'Text', 'ini': 'Config',
         'dns': 'DNS zone'}


def cfg(title, src, notes=None, lang='yaml'):
    if lang not in LANGS:
        raise SystemExit(f'cfg "{title}": lang must be one of {sorted(LANGS)}')
    src = src.strip('\n')
    _check_notes(f'cfg "{title}"', src, notes)
    if lang == 'yaml':
        import yaml
        try:
            list(yaml.safe_load_all(src))
        except yaml.YAMLError as e:
            raise SystemExit(f'cfg "{title}": the YAML does not parse: {e}')
    if lang == 'json':
        try:
            json.loads(src)
        except ValueError as e:
            raise SystemExit(f'cfg "{title}": the JSON does not parse: {e}')
    return show(title, src, notes, LANGS[lang])


# ------------------------------------------------------------------------------------------------ real servers
# initdb and postgres refuse to run as root (a cloud container often is root), so root hands them to the postgres user
AS_PG = ['runuser', '-u', 'postgres', '--'] if hasattr(os, 'geteuid') and os.geteuid() == 0 else []


class _Services:
    """Postgres, Redis and a spare port, started the first time a program needs them and stopped at exit."""

    def __init__(self):
        self.pg_port = int(os.environ.get('SD_PG_PORT', '5501'))
        self.redis_port = int(os.environ.get('SD_REDIS_PORT', '6501'))
        self.http_port = int(os.environ.get('SD_HTTP_PORT', '8601'))
        self.kafka_port = int(os.environ.get('SD_KAFKA_PORT', '9592'))
        self.kafka_home = os.environ.get('SD_KAFKA_HOME', '/tmp/sd-kafka')
        self.kafka_run = None
        self.pg_dir = None
        self.redis_up = False
        atexit.register(self.stop)

    def _psql(self, *args, db='postgres', inp=None, timeout=120):
        return subprocess.run(['psql', '-X', '-h', '127.0.0.1', '-p', str(self.pg_port), '-U', 'postgres', '-d', db, *args],
                              input=inp, capture_output=True, text=True, timeout=timeout)

    def pg(self):
        if self.pg_dir:
            return
        d = f'/tmp/sd-build-pg-{self.pg_port}'
        if os.path.exists(os.path.join(d, 'postmaster.pid')):
            subprocess.run([*AS_PG, f'{PGBIN}/pg_ctl', '-D', d, '-m', 'fast', 'stop'], capture_output=True)
        shutil.rmtree(d, ignore_errors=True)
        r = subprocess.run([*AS_PG, f'{PGBIN}/initdb', '-D', d, '-U', 'postgres', '-A', 'trust', '--no-sync'], capture_output=True, text=True, cwd='/tmp')
        if r.returncode:
            raise SystemExit('initdb failed:\n' + r.stderr[-1500:])
        r = subprocess.run([*AS_PG, f'{PGBIN}/pg_ctl', '-D', d, '-w', '-l', d + '.log', '-o',
                            f'-p {self.pg_port} -k /tmp -c listen_addresses=127.0.0.1 -c fsync=off', 'start'], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'Postgres did not start on port {self.pg_port} (set SD_PG_PORT to a free port):\n' + r.stderr[-1500:])
        self.pg_dir = d

    def fresh_db(self):
        self.pg()
        name = f'sd_{os.getpid()}_{int(time.time() * 1000) % 10 ** 8}'
        r = self._psql('-c', f'CREATE DATABASE {name}')
        if r.returncode:
            raise SystemExit('CREATE DATABASE failed:\n' + r.stderr)
        return name

    def drop_db(self, name):
        self._psql('-c', f'DROP DATABASE IF EXISTS {name} WITH (FORCE)')

    def redis(self):
        if not self.redis_up:
            r = subprocess.run(['redis-server', '--port', str(self.redis_port), '--bind', '127.0.0.1', '--daemonize', 'yes',
                                '--save', '', '--appendonly', 'no', '--dir', '/tmp',
                                '--pidfile', f'/tmp/sd-build-redis-{self.redis_port}.pid'], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit('redis-server did not start:\n' + r.stderr)
            for _ in range(50):
                if subprocess.run(['redis-cli', '-p', str(self.redis_port), 'ping'], capture_output=True, text=True).stdout.strip() == 'PONG':
                    break
                time.sleep(0.1)
            else:
                raise SystemExit(f'redis-server did not answer on port {self.redis_port} (set SD_REDIS_PORT to a free port)')
            self.redis_up = True
        subprocess.run(['redis-cli', '-p', str(self.redis_port), 'flushall'], capture_output=True)

    def check_kafka(self):
        if not os.path.exists(os.path.join(self.kafka_home, 'bin', 'kafka-server-start.sh')):
            raise SystemExit(f'no Apache Kafka in {self.kafka_home} (set SD_KAFKA_HOME). README.md says how to get it')

    def kafka(self):
        """A new empty broker for every program, so offsets and producer ids start again and the output repeats."""
        self.check_kafka()
        self.stop_kafka()
        d = tempfile.mkdtemp(prefix='sd-build-kafka-')
        conf = os.path.join(d, 'server.properties')
        p = self.kafka_port
        open(conf, 'w').write(
            'process.roles=broker,controller\nnode.id=1\n'
            f'controller.quorum.bootstrap.servers=127.0.0.1:{p + 1}\n'
            f'listeners=PLAINTEXT://127.0.0.1:{p},CONTROLLER://127.0.0.1:{p + 1}\ncontroller.listener.names=CONTROLLER\n'
            f'log.dirs={d}/data\noffsets.topic.replication.factor=1\ntransaction.state.log.replication.factor=1\n'
            'transaction.state.log.min.isr=1\ngroup.initial.rebalance.delay.ms=0\nauto.create.topics.enable=false\n'
            'log.cleaner.backoff.ms=500\nlog.initial.task.delay.ms=500\n')
        env = dict(os.environ, KAFKA_HEAP_OPTS='-Xmx512m -Xms256m', LOG_DIR=d)
        b = os.path.join(self.kafka_home, 'bin')
        uid = subprocess.run([f'{b}/kafka-storage.sh', 'random-uuid'], capture_output=True, text=True, env=env).stdout.strip().split()[-1]
        r = subprocess.run([f'{b}/kafka-storage.sh', 'format', '--standalone', '-t', uid, '-c', conf], capture_output=True, text=True, env=env)
        if r.returncode:
            raise SystemExit('kafka-storage format failed:\n' + r.stdout[-800:] + r.stderr[-1500:])
        out = open(os.path.join(d, 'out.log'), 'w')
        proc = subprocess.Popen([f'{b}/kafka-server-start.sh', conf], stdout=out, stderr=out, env=env, start_new_session=True)
        self.kafka_run = (proc, d)
        for _ in range(240):
            if 'Kafka Server started' in open(out.name).read():
                return
            if proc.poll() is not None:
                break
            time.sleep(0.25)
        raise SystemExit(f'Kafka did not start on port {p}:\n' + open(out.name).read()[-2000:])

    def stop_kafka(self):
        if self.kafka_run:
            proc, d = self.kafka_run
            proc.kill()                       # the data is thrown away, so no clean shutdown is needed
            proc.wait()
            shutil.rmtree(d, ignore_errors=True)
            self.kafka_run = None

    def stop(self):
        self.stop_kafka()
        if self.pg_dir:
            subprocess.run([*AS_PG, f'{PGBIN}/pg_ctl', '-D', self.pg_dir, '-m', 'fast', 'stop'], capture_output=True)
            shutil.rmtree(self.pg_dir, ignore_errors=True)
            try:
                os.remove(self.pg_dir + '.log')
            except OSError:
                pass
            self.pg_dir = None
        if self.redis_up:
            subprocess.run(['redis-cli', '-p', str(self.redis_port), 'shutdown', 'nosave'], capture_output=True)
            self.redis_up = False


SERVICES = _Services()
NEEDS = {'pgs': 'real Postgres 16 servers of its own', 'pg': 'a real Postgres 16 server', 'redis': 'a real Redis server', 'http': 'real network sockets',
         'kafka': 'a real Apache Kafka broker', 'kafkas': 'three real Apache Kafka servers of its own'}


def _execute(kind, src, needs, beside=(), cmd=None):
    """cmd = (command, folder) runs a program of another language with the same servers (see langrun.py)"""
    env = dict(os.environ)
    db = None
    try:
        if 'pg' in needs:
            db = SERVICES.fresh_db()
            env.update(PGHOST='127.0.0.1', PGPORT=str(SERVICES.pg_port), PGUSER='postgres', PGDATABASE=db,
                       SD_PG_DSN=f'host=127.0.0.1 port={SERVICES.pg_port} user=postgres dbname={db}',
                       SD_PG_URL=f'postgres://postgres@127.0.0.1:{SERVICES.pg_port}/{db}',
                       SD_PG_JDBC=f'jdbc:postgresql://127.0.0.1:{SERVICES.pg_port}/{db}?user=postgres')
        if 'redis' in needs:
            SERVICES.redis()
            env['SD_REDIS_URL'] = f'redis://127.0.0.1:{SERVICES.redis_port}/0'
        if 'http' in needs:
            env['SD_HTTP_PORT'] = str(SERVICES.http_port)
        if 'pgs' in needs:
            env['SD_PG_PORTS'] = ' '.join(str(SERVICES.pg_port + i) for i in (1, 2, 3))
        if 'kafka' in needs:
            SERVICES.kafka()
            env.update(SD_KAFKA=f'127.0.0.1:{SERVICES.kafka_port}', SD_KAFKA_HOME=SERVICES.kafka_home)
        if 'kafkas' in needs:
            SERVICES.check_kafka()
            env.update(SD_KAFKA_PORTS=' '.join(str(SERVICES.kafka_port + i) for i in range(2, 8)), SD_KAFKA_HOME=SERVICES.kafka_home)
        with tempfile.TemporaryDirectory() as d:
            if cmd:
                env.pop('JAVA_TOOL_OPTIONS', None)
                env.pop('_JAVA_OPTIONS', None)
                r = subprocess.run(cmd[0], env=env, cwd=cmd[1], capture_output=True, text=True, timeout=180)
            elif kind == 'sql':
                f = os.path.join(d, 'main.sql')
                open(f, 'w', encoding='utf-8').write(src + '\n')
                r = subprocess.run(['psql', '-X', '-q', '-a', '-v', 'ON_ERROR_STOP=1', '-f', f], env=env, capture_output=True,
                                   text=True, timeout=180)
            else:
                f = os.path.join(d, 'main.py')
                open(f, 'w', encoding='utf-8').write(src + '\n')
                for name, text in beside:
                    open(os.path.join(d, name + '.py'), 'w', encoding='utf-8').write(text + '\n')
                r = subprocess.run([sys.executable, *(('-B', '-s') if beside else ('-I',)), f], env=env, cwd=d, capture_output=True, text=True, timeout=180)
        if r.returncode:
            raise SystemExit(f'the real program failed (exit {r.returncode}):\n{r.stdout[-1500:]}\n{r.stderr[-2500:]}')
        return r.stdout.rstrip('\n')
    finally:
        if db:
            SERVICES.drop_db(db)
        SERVICES.stop_kafka()


def _from_page(slug, key, ext, src, beside):
    """The recorded output of a program that has not changed since the committed page was built. The explanations quote
    these numbers, so a fresh checkout must not record timings again. Set SD_RERUN to run everything anew."""
    folder = os.path.join(ROOT, 'content', 'system-design')
    page = os.path.join(folder, slug + '.html')
    if not os.path.exists(page):
        return None
    for name, text in [(f'{key}.{ext}', src)] + [(u + '.py', t) for u, t in beside]:
        f = os.path.join(folder, 'files', slug, name)
        if not os.path.exists(f) or not open(f, encoding='utf-8').read().rstrip('\n').endswith('\n' + text.rstrip('\n')):
            return None
    html = open(page, encoding='utf-8').read()
    end = html.find(f'href="./files/{slug}/{key}.{ext}"')
    start = html.rfind('<div class="sd-out">', 0, end) if end > 0 else -1
    m = re.search(r'<pre[^>]*>(.*?)</pre>', html[start:end], re.S) if start >= 0 else None
    return _h.unescape(m[1]) if m else None


def real(key, src, notes=None, title=None, needs=(), why='', kind='python', uses=()):
    src = src.strip('\n')
    bad = set(needs) - set(NEEDS)
    if bad:
        raise SystemExit(f'real {key}: unknown needs {sorted(bad)}, use {sorted(NEEDS)}')
    _check_notes(f'real {key}', src, notes)
    if kind == 'python':
        compile(src, key + '.py', 'exec')
    slug = PYSTATE.get('slug') or '?'
    beside = [(u, REAL.get(slug, {}).get(u + '.py')) for u in uses]
    if any(text is None for _, text in beside):
        raise SystemExit(f'real {key}: uses must name real() programs that stand earlier in this chapter')
    k = f'{kind}:{",".join(sorted(needs))}:' + hashlib.sha256('\0'.join([src, *(t for _, t in beside)]).encode()).hexdigest()[:24]
    ext = 'sql' if kind == 'sql' else 'py'
    if k not in _load() and not os.environ.get('SD_RERUN'):
        old = _from_page(slug, key, ext, src, beside)
        if old is not None:
            _save(k, old)
    if k not in _load() or os.environ.get('SD_RERUN'):
        print(f'  running {slug}/{key} on {", ".join(needs) or "plain Python"}', flush=True)
        _save(k, _execute(kind, src, needs, beside))
    out = _load()[k]
    REAL.setdefault(slug, {})[f'{key}.{ext}'] = src
    META.setdefault(slug, {})[key] = (kind, tuple(needs), out)
    what = ' and '.join(NEEDS[n] for n in needs) or 'plain Python'
    # a program without needs only does too much work to be recorded line by line in the browser
    need = f'It needs {what}, which a browser tab cannot give' if needs else 'It does a lot of work'
    lang = 'SQL' if kind == 'sql' else 'Python'
    run_cmd = f'psql -X -a -f {key}.sql' if kind == 'sql' else f'python3 {key}.py'
    body = (show(title or f'{key}.{ext}', src, notes, lang) +
            f'<div class="sd-out"><b>Output (recorded from a real run on {what} when this page was built)</b><pre>{_h.escape(out)}</pre></div>'
            f'<div class="py-local"><b>Run this one on your own computer.</b> {why} {need}, '
            f'so the page shows the output of a real run instead of a Run button.</div>'
            f'<div class="py-dlrow"><a class="py-dl" href="./files/{slug}/{key}.{ext}" download>Download this program (.{ext})</a>'
            f'<span>Run it with <code>{run_cmd}</code>.{" Save it beside " + " and ".join(f"<code>{u}.py</code>" for u in uses) + "." if uses else ""}</span></div>')
    # assets/sdlang.js shows the same program in the language that the reader picks
    return body if kind == 'sql' else f'<div class="sdl-real" data-k="{key}">{body}</div>'


def pg(key, src, notes=None, title=None, why=''):
    src = src.strip('\n')
    kind = 'python' if re.search(r'^\s*(import|from)\s', src, re.M) else 'sql'
    return real(key, src, notes, title, ('pg',), why, kind)


def redis(key, src, notes=None, title=None, why=''):
    return real(key, src, notes, title, ('redis',), why)
