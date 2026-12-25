"""Run the programs that need a real PostgreSQL or Redis server, at build time, and cache what they printed.

A topic file marks such a program with pykit.server(key, why, needs=('pg',) or ('pg', 'redis') or ('redis',)).
The page then shows the listing, the real output and a note that it ran on the build machine. Edit and run is off,
because the Python in the browser (Pyodide) cannot open a network connection to a database server.

How a run works (see PROD.md for the commands):
  1. The cache key is a SHA-256 of the program, its stdin, its needs and the versions of Python and of those packages
     that the program names (PKGS). A cached result in prod-cache/<slug>/<key>.json with the same key is used
     as it is, so a normal build needs no database at all.
  2. On a miss (or with --refresh) the build needs the servers. BB_PG=host:port and BB_REDIS=host:port say where
     they are (default 127.0.0.1:5661 and 127.0.0.1:6661). If nothing answers there and the host is this machine, the
     build starts its own server with its data under /tmp and stops it again at the end. Each program gets a new empty database bb_<key> and an empty Redis (FLUSHALL), twice: once for the
     plain run that gives the output, and once for the line by line recording (tools/py-build/pytrace.py).
  3. needs may also hold 'http': the program then gets APP_PORT, a free port from BB_HTTP_PORTS (default 8661-8669),
     for a real uvicorn server it starts and stops itself. The page shows port 8000, the reader's default.
  4. The program reads DATABASE_URL (SQLAlchemy async URL, postgresql+asyncpg://...), PG_DSN (plain libpq URL for
     psycopg and Alembic) and REDIS_URL from the environment, with defaults for a reader's own computer
     (localhost:5432, database bookshop, password postgres, and localhost:6379). The build's host, port and database
     name are written back as those defaults in the output, so the page shows what a reader would see.
"""
import atexit
import hashlib
import importlib.metadata as md
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'prod-cache')
# package: a pattern that means "this program uses it". Only the versions of used packages go into the cache key, so a
# new package for a new chapter does not make the programs of older chapters run again.
PKGS = {'fastapi': 'fastapi', 'starlette': 'fastapi|starlette', 'pydantic': 'fastapi|pydantic', 'pydantic-settings': 'pydantic_settings',
        'sqlalchemy': 'sqlalchemy', 'alembic': 'alembic', 'asyncpg': 'asyncpg', 'psycopg': 'psycopg', 'httpx': 'httpx',
        'pytest': 'pytest', 'pytest-asyncio': 'pytest', 'celery': 'celery', 'kombu': 'celery', 'redis': r'\bredis\b',
        'django': 'django', 'django-tasks-db': 'django_tasks', 'pyjwt': r'\bjwt\b', 'uvicorn': 'uvicorn', 'asgi-lifespan': 'asgi_lifespan',
        'aiosqlite': 'aiosqlite'}
REFRESH = False          # set by build.py --refresh: run every server program again
READER_PG = 'postgres:postgres@localhost:5432/bookshop'
READER_REDIS = 'localhost:6379'
RE_SERVER = re.compile(r'class="cv-code" data-k="([^"]+)" data-local="1" data-server="([^"]*)"')


def versions(src):
    v = {'python': platform.python_version()}
    for p, pat in PKGS.items():
        if re.search(pat, src):
            v[p] = md.version(p)
    return v


def mark(chs):
    """Copy the server marks written by pykit.server() into each chapter's code entries."""
    for T in chs:
        for p in T['lessons']:
            for key, needs in RE_SERVER.findall(p['html']):
                T['codes'][key]['server'] = needs.split(',')
                T['codes'][key]['slug'] = T['slug']


DEFAULT = {'BB_PG': '127.0.0.1:5661', 'BB_REDIS': '127.0.0.1:6661'}
PG_BIN = os.environ.get('BB_PG_BIN', '/usr/lib/postgresql/16/bin')
_READY = set()


def _open(host, port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex((host, int(port))) == 0


def _start_pg(port):
    d = f'/tmp/bb-prod-pg-{port}'
    shutil.rmtree(d, ignore_errors=True)
    as_pg = ['runuser', '-u', 'postgres', '--'] if os.geteuid() == 0 else []       # PostgreSQL refuses to run as root
    subprocess.run([*as_pg, f'{PG_BIN}/initdb', '-D', d, '-U', 'postgres', '-A', 'trust', '-E', 'UTF8', '--locale=C.UTF-8'],
                   check=True, stdout=subprocess.DEVNULL, cwd='/tmp')
    subprocess.run([*as_pg, f'{PG_BIN}/pg_ctl', '-D', d, '-w', '-o', f'-p {port} -k /tmp', '-l', f'{d}/log', 'start'],
                   check=True, stdout=subprocess.DEVNULL, cwd='/tmp')

    def stop():
        subprocess.run([*as_pg, f'{PG_BIN}/pg_ctl', '-D', d, '-m', 'fast', 'stop'], stdout=subprocess.DEVNULL, cwd='/tmp')
        shutil.rmtree(d, ignore_errors=True)
    atexit.register(stop)


def _start_redis(port):
    p = subprocess.Popen(['redis-server', '--port', port, '--save', '', '--appendonly', 'no', '--dir', '/tmp'],
                         stdout=subprocess.DEVNULL)
    atexit.register(p.terminate)


def _where(name):
    """(host, port) of the server. Starts one on this machine when nothing answers there."""
    host, port = os.environ.get(name, DEFAULT[name]).rsplit(':', 1)
    if name not in _READY:
        if not _open(host, port):
            if host not in ('127.0.0.1', 'localhost'):
                raise SystemExit(f'{name}={host}:{port} does not answer')
            (_start_pg if name == 'BB_PG' else _start_redis)(port)
            for _ in range(100):
                if _open(host, port):
                    break
                time.sleep(0.1)
            else:
                raise SystemExit(f'could not start a server for {name} on port {port}')
        _READY.add(name)
    return host, port


def _psql(host, port, sql, db='postgres'):
    r = subprocess.run(['psql', '-h', host, '-p', port, '-U', 'postgres', '-d', db, '-v', 'ON_ERROR_STOP=1', '-qAtc', sql],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'psql failed on {host}:{port}: {r.stderr.strip()}')
    return r.stdout.strip()


_PORT = [0]       # the last app server port handed out from BB_HTTP_PORTS


def _dbname(key):
    return 'bb_' + re.sub(r'\W', '_', key).lower()


def _fresh(needs, key):
    """A new empty database (and an empty Redis) for one run. Returns the environment for the program and the
    strings to write back as the reader's defaults."""
    env = dict(os.environ)
    back = []
    if 'pg' in needs:
        host, port = _where('BB_PG')
        db = _dbname(key)
        _psql(host, port, f'DROP DATABASE IF EXISTS {db} WITH (FORCE)')
        _psql(host, port, f'CREATE DATABASE {db}')
        env['DATABASE_URL'] = f'postgresql+asyncpg://postgres@{host}:{port}/{db}'
        env['PG_DSN'] = f'postgresql://postgres@{host}:{port}/{db}'
        back += [(f'postgres@{host}:{port}/{db}', READER_PG), (f'{host}:{port}', 'localhost:5432'), (db, 'bookshop')]
    if 'http' in needs:
        lo, hi = map(int, os.environ.get('BB_HTTP_PORTS', '8661-8669').split('-'))
        _PORT[0] = lo + (_PORT[0] + 1 - lo) % (hi - lo + 1) if _PORT[0] else lo
        env['APP_PORT'] = str(_PORT[0])
        back.append((str(_PORT[0]), '8000'))
    if 'redis' in needs:
        host, port = _where('BB_REDIS')
        r = subprocess.run(['redis-cli', '-h', host, '-p', port, 'FLUSHALL'], capture_output=True, text=True)
        if r.returncode or 'OK' not in r.stdout:
            raise SystemExit(f'redis-cli FLUSHALL failed on {host}:{port}: {r.stdout} {r.stderr}')
        env['REDIS_URL'] = f'redis://{host}:{port}/0'
        back.append((f'{host}:{port}', READER_REDIS))
    return env, back


def _server_versions(needs):
    out = {}
    if 'pg' in needs:
        host, port = _where('BB_PG')
        out['postgres'] = _psql(host, port, 'SHOW server_version')
    if 'redis' in needs:
        host, port = _where('BB_REDIS')
        r = subprocess.run(['redis-cli', '-h', host, '-p', port, 'INFO', 'server'], capture_output=True, text=True)
        m = re.search(r'redis_version:(\S+)', r.stdout)
        out['redis'] = m.group(1) if m else '?'
    return out


def _scrub(text, back):
    for a, b in back:
        text = text.replace(a, b)
    text = text.replace(sys.prefix, '.venv')                    # no path of the build machine lands on a page
    return re.sub(r'/tmp/tmp\w+', 'project', text)


def _run(args, env, inp, cwd):
    return subprocess.run([sys.executable, '-I', *args], input=inp, capture_output=True, text=True, timeout=300, env=env, cwd=cwd)


def guess(src):
    """The servers a program needs, read from the environment variables it names."""
    return [n for n, pat in (('pg', 'DATABASE_URL|PG_DSN'), ('redis', 'REDIS_URL'), ('http', 'APP_PORT')) if re.search(pat, src)]


def cache_key(c):
    blob = json.dumps({'src': c['src'], 'stdin': c['stdin'], 'needs': c['server'], 'v': versions(c['src'])}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def run_once(key, c, tracer=None):
    """Run one program against fresh servers. With tracer (pytrace.py) returns the recording, else what it printed."""
    needs = c['server']
    with tempfile.TemporaryDirectory() as d:
        src, sin = os.path.join(d, 'main.py'), os.path.join(d, 'stdin.txt')
        open(src, 'w', encoding='utf-8').write(c['src'] + '\n')
        open(sin, 'w', encoding='utf-8').write(c['stdin'])
        env, back = _fresh(needs, key)
        r = _run([tracer, src, sin], env, None, d) if tracer else _run([src], env, c['stdin'], d)
        if 'pg' in needs:
            _psql(*_where('BB_PG'), f'DROP DATABASE IF EXISTS {_dbname(key)} WITH (FORCE)')
    if r.returncode:
        raise SystemExit(f'{"recording" if tracer else "server program"} {key} failed:\n{r.stdout[-2000:]}\n{r.stderr[-4000:]}')
    if not tracer:
        return _scrub(r.stdout.rstrip('\n'), back)
    rec = json.loads(_scrub(r.stdout, back))
    if rec['err']:
        raise SystemExit(f'server program {key} raised while recording:\n{rec["err"]}')
    return rec


def run_server_code(key, c, tracer):
    h = cache_key(c)
    path = os.path.join(CACHE, c['slug'], key + '.json')
    if not REFRESH and os.path.exists(path):
        got = json.load(open(path, encoding='utf-8'))
        if got.get('hash') == h:
            return got['out'], got['rec']
    t0 = time.time()
    out, rec = run_once(key, c), run_once(key, c, tracer)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({'hash': h, 'out': out, 'rec': rec, 'ran': time.strftime('%Y-%m-%d'), 'seconds': round(time.time() - t0, 1),
               'servers': _server_versions(c['server']), 'versions': versions(c['src'])}, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'  ran {key} on the build machine ({", ".join(c["server"])}) in {time.time() - t0:.1f} s, cached in {os.path.relpath(path)}')
    return out, rec


def install(B):
    """Wrap the CV builder so that marked programs run here and every other program runs as before."""
    if getattr(B, '_services', False):
        return
    plain_run, plain_chapters = B.run_code, B.chapters

    def run_code(key, c):
        if c.get('server'):
            return run_server_code(key, c, B.TRACER)
        return plain_run(key, c)

    def chapters():
        chs = plain_chapters()
        mark(chs)
        return chs

    B.run_code, B.chapters, B._services = run_code, chapters, True
