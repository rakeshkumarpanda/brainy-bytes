"""Real Cargo projects for the "Axum in production" part (axum-topics/). Read tools/rust-build/AXUM.md first.

A topic file marks an example as an app with RKit.code(key, src, app={...}). At build time this module:
  1. writes a Cargo project for the example under /tmp/<task>-proj/<slug>-<key>/ (Cargo.toml with the crates of
     DEPS, src/main.rs, migrations/ and any extra files). Every project has the same [dependencies] and the same
     Cargo.lock and they all share ONE target folder (/tmp/<task>-target), so the crates compile once for the whole
     part and each example only compiles its own main.rs.
  2. for an app that uses a database (app['db']), makes a fresh "dev" database with the migrations applied by psql
     (what sqlx migrate run does) and compiles with DATABASE_URL pointing at it, so sqlx::query! checks every query
     against the real schema. SQLX_OFFLINE_DIR=<project>/.sqlx is set at the same time, which writes the offline
     query data exactly like cargo sqlx prepare. app['offline']=True then compiles a second time with
     SQLX_OFFLINE=true and no DATABASE_URL, to prove the .sqlx files are enough.
  3. starts the program with PORT set to a free port of the task range and DATABASE_URL set to a second, empty
     database (the app runs its own migrations at start up), waits for the port, sends the requests of
     app['requests'] with http.client, records each one as a curl command with the real status, headers and body,
     and the server's own log lines in between, then stops it (SIGINT, like Ctrl+C) and keeps its last lines.
The shown port is always 3000, whatever free port was used.

app = {
  'requests': [req(...), ...]   see req() below
  'db': True                    the app gets DATABASE_URL (Postgres 16 of the task, started when needed)
  'migrations': {'0001_x.sql': 'CREATE TABLE ...'}
  'offline': True               also compile with SQLX_OFFLINE=true (needs db)
  'show_sqlx': True             add the list of .sqlx files and the first one to the output
  'env': {'JWT_SECRET': '...'}  more environment variables for the server
  'files': {'path': 'text'}     more files in the project
  'run': False                  only compile (for a fail=True example or a build-only check)
  'cli': True                   a program that is not a server: run it once and show what it prints
  'wait': 0.25                  seconds to wait for log lines after each request
}

Environment (all optional): RS_TASK (default rs-axum) names every /tmp folder, RS_PG_PORT (default 5506),
RS_PORT_BASE (default 22000, 100 ports are used from there), RS_JOBS (cargo -j, default 2).
"""
import hashlib
import http.client
import json
import os
import queue
import re
import shutil
import signal
import socket
import subprocess
import threading
import time

TASK = os.environ.get('RS_TASK', 'rs-axum')
PROJ = f'/tmp/{TASK}-proj'
TARGET = f'/tmp/{TASK}-target'
PGDATA = f'/tmp/{TASK}-pg'
PG_PORT = int(os.environ.get('RS_PG_PORT', '5506'))
PORT_BASE = int(os.environ.get('RS_PORT_BASE', '22000'))
JOBS = os.environ.get('RS_JOBS', '2')
PG_BIN = '/usr/lib/postgresql/16/bin'
SHOWN_PORT = 3000

# One dependency list for every example of the part. Keep the features small: the machine is shared.
DEPS = {
    'axum': '{ version = "0.8.9", features = ["macros"] }',
    'tokio': '{ version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }',
    'tower': '{ version = "0.5.3", features = ["util"] }',
    'tower-http': '{ version = "0.7.1", features = ["trace", "cors", "timeout", "request-id"] }',
    'tracing': '"0.1.45"',
    'tracing-subscriber': '{ version = "0.3.24", features = ["env-filter"] }',
    'serde': '{ version = "1", features = ["derive"] }',
    'serde_json': '"1"',
    'sqlx': '{ version = "0.9.1", default-features = false, features = ["runtime-tokio", "postgres", "macros", "migrate"] }',
    'argon2': '"0.6.0"',
    'jsonwebtoken': '{ version = "12.0.0", default-features = false, features = ["rust_crypto"] }',
    'getrandom': '"0.4.4"',
    'sha2': '"0.11.3"',
}
# Argon2 is built to be slow. Unoptimised (the dev profile) it is many times slower again, so a debug build would show
# login times that are far from production. These lines optimise only the hashing crates, as the chapter teaches.
PROFILE = ['[profile.dev.package.argon2]', 'opt-level = 3', '', '[profile.dev.package.blake2]', 'opt-level = 3']
_pg_started = False
_port = [PORT_BASE]


def req(method, path, json_body=None, body=None, headers=None, save=None, jar=False, note=None, show_headers=None):
    """One request of an app run.
    json_body   sent as JSON with content-type application/json
    body        raw text body (no content type unless given in headers)
    headers     dict. A value may use {name} for a value saved from an earlier response (shown as $NAME)
    save        {'name': 'json field'}: keep a field of the JSON reply for later requests
    jar         send and keep cookies, like curl -b jar.txt -c jar.txt
    note        a short comment printed above the command
    show_headers  list of response header names to print (default: all but date)"""
    return {'method': method, 'path': path, 'json': json_body, 'body': body, 'headers': headers or {}, 'save': save or {},
            'jar': jar, 'note': note, 'show_headers': show_headers}


def env():
    e = dict(os.environ, CARGO_TARGET_DIR=TARGET, NO_COLOR='1', RUST_BACKTRACE='0', CARGO_TERM_COLOR='never')
    for k in ('DATABASE_URL', 'SQLX_OFFLINE', 'SQLX_OFFLINE_DIR', 'PORT', 'RUST_LOG'):
        e.pop(k, None)
    return e


# ---------- Postgres ----------
def psql(sql, db='postgres', check=True):
    r = subprocess.run(['psql', '-h', '127.0.0.1', '-p', str(PG_PORT), '-U', 'postgres', '-d', db, '-v', 'ON_ERROR_STOP=1', '-q', '-tA', '-c', sql],
                       capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f'psql failed: {sql[:200]}\n{r.stderr}')
    return r.stdout


def pg_up():
    """Start the task's own Postgres 16 when nothing answers on RS_PG_PORT. Stopped again by pg_down()."""
    global _pg_started
    if subprocess.run([f'{PG_BIN}/pg_isready', '-h', '127.0.0.1', '-p', str(PG_PORT)], capture_output=True).returncode == 0:
        return
    as_pg = (lambda cmd: ['su', 'postgres', '-s', '/bin/sh', '-c', cmd]) if os.geteuid() == 0 else (lambda cmd: ['sh', '-c', cmd])
    if not os.path.exists(os.path.join(PGDATA, 'PG_VERSION')):
        subprocess.run(as_pg(f'{PG_BIN}/initdb -D {PGDATA} -U postgres -A trust'), check=True, capture_output=True)
    subprocess.run(as_pg(f'{PG_BIN}/pg_ctl -D {PGDATA} -o "-p {PG_PORT} -k /tmp -c listen_addresses=127.0.0.1" -l {PGDATA}.log -w start'),
                   check=True, capture_output=True)
    _pg_started = True


def pg_down():
    if _pg_started:
        as_pg = ['su', 'postgres', '-s', '/bin/sh', '-c'] if os.geteuid() == 0 else ['sh', '-c']
        subprocess.run(as_pg + [f'{PG_BIN}/pg_ctl -D {PGDATA} -m fast stop'], capture_output=True)


def fresh_db(name, migrations=None):
    psql(f'DROP DATABASE IF EXISTS {name} WITH (FORCE)')
    psql(f'CREATE DATABASE {name}')
    for f in sorted(migrations or {}):
        psql(migrations[f], db=name)
    return f'postgres://postgres@127.0.0.1:{PG_PORT}/{name}'


# ---------- the Cargo project ----------
def manifest(name):
    lines = ['[package]', f'name = "{name}"', 'version = "0.1.0"', 'edition = "2024"', '', '[dependencies]']
    lines += [f'{k} = {v}' for k, v in DEPS.items()]
    # every example has the full list, so cargo would warn about the crates this one does not use
    lines += ['', '[lints.cargo]', 'unused_dependencies = "allow"', ''] + PROFILE
    return '\n'.join(lines) + '\n'


def project(slug, key, src, app):
    name = f'ax-{slug}-{key}'.replace('_', '-')
    d = os.path.join(PROJ, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, 'src'))
    open(os.path.join(d, 'Cargo.toml'), 'w').write(manifest(name))
    lock = os.path.join(PROJ, 'Cargo.lock')
    if os.path.exists(lock):
        shutil.copy(lock, os.path.join(d, 'Cargo.lock'))   # the same crate versions everywhere, so nothing recompiles
    open(os.path.join(d, 'src', 'main.rs'), 'w').write(src + '\n')
    for f, text in (app.get('migrations') or {}).items():
        os.makedirs(os.path.join(d, 'migrations'), exist_ok=True)
        open(os.path.join(d, 'migrations', f), 'w').write(text.strip('\n') + '\n')
    for f, text in (app.get('files') or {}).items():
        p = os.path.join(d, f)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w').write(text)
    return name, d


def clean(text, d):
    text = text.replace(d + '/', '').replace(d, '.')
    text = re.sub(r'/[^\s:]*/registry/src/[^/]+/', '~/.cargo/registry/src/index.crates.io/', text)
    text = text.replace(TARGET, 'target')
    text = re.sub(r'\x1b\[[0-9;]*m', '', text)
    return text.rstrip('\n')


def cargo_build(d, e):
    r = subprocess.run(['cargo', 'build', '-q', '-j', JOBS], cwd=d, env=e, capture_output=True, text=True, timeout=3600)
    if not os.path.exists(os.path.join(PROJ, 'Cargo.lock')) and os.path.exists(os.path.join(d, 'Cargo.lock')):
        shutil.copy(os.path.join(d, 'Cargo.lock'), os.path.join(PROJ, 'Cargo.lock'))
    return r


def free_port():
    for _ in range(100):
        p = _port[0]
        _port[0] = PORT_BASE + (_port[0] - PORT_BASE + 1) % 100
        with socket.socket() as s:
            try:
                s.bind(('127.0.0.1', p))
                return p
            except OSError:
                continue
    raise SystemExit('no free port in the task range')


# ---------- running the server ----------
def curl_line(r, port_shown, saved_names):
    parts = ['curl -i']
    if r['jar']:
        parts.append('-b jar.txt -c jar.txt')
    if r['method'] != 'GET':
        parts.append(f'-X {r["method"]}')
    hdrs = dict(r['headers'])
    if r['json'] is not None:
        hdrs.setdefault('content-type', 'application/json')
    for k, v in hdrs.items():
        v = re.sub(r'\{(\w+)\}', lambda m: '$' + m.group(1).upper(), v)
        parts.append(f'-H "{k}: {v}"')
    data = json.dumps(r['json'], separators=(',', ':')) if r['json'] is not None else r['body']
    if data is not None and len(data) > 160:
        parts.append(f'-d @big.json')      # a long body is not printed, the note above the command says what it is
    elif data is not None:
        parts.append("-d '" + data + "'")
    url = f'localhost:{port_shown}{r["path"]}'
    parts.append(f'"{url}"' if re.search(r'[?&]', url) else url)
    return '$ ' + ' '.join(parts)


def run_app(slug, key, c):
    app = c['app']
    if app.get('db'):
        pg_up()
    name, d = project(slug, key, c['src'], app)
    e = env()
    dbname = re.sub(r'\W', '_', name)
    if app.get('db'):
        e['DATABASE_URL'] = fresh_db(f'{dbname}_dev', app.get('migrations'))
        os.makedirs(os.path.join(d, '.sqlx'), exist_ok=True)
        e['SQLX_OFFLINE_DIR'] = os.path.join(d, '.sqlx')
    r = cargo_build(d, e)
    if c.get('fail'):
        if r.returncode == 0:
            raise SystemExit(f'example {key} is marked fail=True but it compiled')
        return clean(r.stderr, d), {'steps': [], 'tail': '', 'err': None, 'cut': False}
    if r.returncode:
        raise SystemExit(f'example {key} does not compile:\n{clean(r.stderr, d)}')
    out = []
    if app.get('offline'):
        e2 = env()
        e2['SQLX_OFFLINE'] = 'true'
        os.utime(os.path.join(d, 'src', 'main.rs'))
        r2 = cargo_build(d, e2)
        if r2.returncode:
            raise SystemExit(f'example {key} does not compile offline:\n{clean(r2.stderr, d)}')
    if app.get('show_sqlx'):
        files = sorted(os.listdir(os.path.join(d, '.sqlx')))
        out.append('$ ls .sqlx')
        out += files
        if files:
            out.append(f'$ cat .sqlx/{files[0]}')
            out.append(open(os.path.join(d, '.sqlx', files[0])).read().rstrip('\n'))
        out.append('')
    if app.get('offline'):
        out += ['$ SQLX_OFFLINE=true cargo build', '# it compiled: every checked query came from .sqlx, no database was asked', '']
    if app.get('run') is False:
        return '\n'.join(out).rstrip('\n'), {'steps': [], 'tail': '', 'err': None, 'cut': False}
    exe = os.path.join(TARGET, 'debug', name)
    if app.get('cli'):
        ce = env()
        ce.update(app.get('env') or {})
        if app.get('db'):
            ce['DATABASE_URL'] = fresh_db(f'{dbname}_run')
        r = subprocess.run([exe], cwd=d, env=ce, capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise SystemExit(f'example {key} failed (exit {r.returncode}):\n{r.stdout}\n{r.stderr}')
        out += ['$ cargo run'] + r.stdout.rstrip('\n').split('\n')
        return clean('\n'.join(out), d), {'steps': [], 'tail': '', 'err': None, 'cut': False}
    port = free_port()
    se = env()
    se.update(app.get('env') or {})
    se['PORT'] = str(port)
    if app.get('db'):
        se['DATABASE_URL'] = fresh_db(f'{dbname}_run')
    out += run_server(exe, d, port, se, app)
    text = '\n'.join(out).replace(f':{port}', f':{SHOWN_PORT}').replace(f'port {port}', f'port {SHOWN_PORT}')
    return clean(text, d), {'steps': [], 'tail': '', 'err': None, 'cut': False}


def run_server(exe, d, port, se, app):
    p = subprocess.Popen([exe], cwd=d, env=se, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                         start_new_session=True)
    q = queue.Queue()
    threading.Thread(target=lambda: [q.put(line.rstrip('\n')) for line in p.stdout], daemon=True).start()

    def drain(wait):
        lines, end = [], time.time() + wait
        while True:
            try:
                lines.append(q.get(timeout=max(0.01, end - time.time())))
            except queue.Empty:
                if time.time() >= end:
                    return lines
    out = ['$ cargo run']
    t0 = time.time()
    while time.time() - t0 < 30:
        if p.poll() is not None:
            break
        with socket.socket() as s:
            if s.connect_ex(('127.0.0.1', port)) == 0:
                break
        time.sleep(0.05)
    out += [f'server | {x}' for x in drain(0.3)]
    if p.poll() is not None:
        out += [f'server | {x}' for x in drain(0.2)]
        out.append(f'(the server stopped with exit code {p.returncode})')
        return out
    saved, jar = {}, {}
    wait = app.get('wait', 0.25)
    for r in app.get('requests', []):
        out.append('')
        if r['note']:
            out.append('# ' + r['note'])
        out.append(curl_line(r, SHOWN_PORT, saved))
        hdrs = {k: re.sub(r'\{(\w+)\}', lambda m: saved.get(m.group(1), ''), v) for k, v in r['headers'].items()}
        data = None
        if r['json'] is not None:
            data = json.dumps(r['json'], separators=(',', ':'))
            hdrs.setdefault('content-type', 'application/json')
        elif r['body'] is not None:
            data = r['body']
        if r['jar'] and jar:
            hdrs['cookie'] = '; '.join(f'{k}={v}' for k, v in jar.items())
        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
        conn.request(r['method'], r['path'], body=data.encode() if data is not None else None, headers=hdrs)
        res = conn.getresponse()
        body = res.read().decode('utf-8', 'replace')
        conn.close()
        out.append(f'HTTP/1.1 {res.status} {res.reason}')
        for k, v in res.getheaders():
            if k.lower() == 'date':
                continue
            if r['show_headers'] is not None and k.lower() not in r['show_headers']:
                continue
            out.append(f'{k.lower()}: {v}')
            if r['jar'] and k.lower() == 'set-cookie':
                ck, _, rest = v.partition('=')
                val = rest.split(';')[0]
                if val and 'Max-Age=0' not in v:
                    jar[ck] = val
                else:
                    jar.pop(ck, None)
        out.append('')
        out.append(body if len(body) <= 900 else body[:900] + ' ...')
        for name, field in r['save'].items():
            try:
                saved[name] = json.loads(body)[field]
                out.append(f'# kept .{field} as ${name.upper()}')
            except (ValueError, KeyError, TypeError):
                raise SystemExit(f'request {r["method"]} {r["path"]}: no JSON field {field} to save in {body[:200]}')
        out += [f'server | {x}' for x in drain(wait)]
    out.append('')
    out.append('^C  (Ctrl+C: the build sends SIGINT to stop the server)')
    try:
        os.killpg(p.pid, signal.SIGINT)
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
    out += [f'server | {x}' for x in drain(0.3)]
    return out


def cache_key(slug, key, c):
    return hashlib.sha1(json.dumps(['axum', 4, slug, key, c['src'], c.get('fail'), c['app'], DEPS, c.get('rustc')], sort_keys=True).encode()).hexdigest()
