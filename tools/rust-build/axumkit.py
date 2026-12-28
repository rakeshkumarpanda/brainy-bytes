"""Real Cargo projects for the "Axum in production" part (axum-topics/). Read tools/rust-build/AXUM.md first.

    prog(key, files, cmds, ...)      a project whose commands run and end (cargo run, cargo test, sqlx, a build that must fail)
    serve(key, files, calls, ...)    a server that gets real requests, with its answers and its own log lines
    story(title, when, html, link)   a real incident with its primary source
    fill(text, **boxes)              puts boxes into plain lesson text where it says [[name]]
    spread(K)                        write each quiz with the right answer first, this moves it. Call once after the last quiz

files is a dict path -> text. Cargo.toml is written for you, with the crates of DEPS, the same for every example, so the
crates compile once in one shared target folder. Every project is called "library". Options of prog and serve:
    only=[...]     show these files, the zip download holds all of them. only=[] shows just the output
    notes={file: {'text on the line': 'note'}}
    pg=True        an empty database in DATABASE_URL while it runs. The files in migrations/ are applied to a second
                   database that sqlx::query! asks while compiling
    env={...}      more environment variables        sub=[(regex, text)]  change the shown output (times, ids)
    title          the headline of the box
prog only: cmds=['cargo run -q'], want_error=True (the last command must fail), timeout
serve only: calls, a list of dicts:
    {'m': 'POST', 'path': '/x', 'json': {...} or 'body': 'text', 'h': {...}, 'note': '...', 'save': {'NAME': 'json field'},
     'jar': True (cookies), 'show': [header names], 'time': True, 'bg': 'name' (do not wait for the answer)}
    {'join': 'name'}  the answer of a bg call        {'burst': n, 'path': ...}  n requests at once, only a summary
    {'sleep': s}   {'sql': 'SELECT ...'}  a look into the database   {'sig': 'TERM'}  a signal for the server
    A header, path or json text may use {NAME} for a saved value.

Environment (all optional, use your own values): RS_TASK (names the /tmp folders), RS_PG_PORT, RS_PORT_BASE (10 ports),
RS_JOBS (cargo -j), AX_PRINT=1 (print every recorded output, to compare the prose with it).
Results are cached in /tmp/<task>-cache by files, commands and compiler. Notes, titles and only are not part of the key.
"""
import hashlib
import html as _h
import http.client
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import threading
import time
import zipfile

from rskit import STATE

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TASK = os.environ.get('RS_TASK', 'rs-axum')
PROJ = f'/tmp/{TASK}-proj'
TARGET = f'/tmp/{TASK}-target'
PGDATA = f'/tmp/{TASK}-pg'
CACHE = f'/tmp/{TASK}-cache'
BIN = f'/tmp/{TASK}-bin'
PG_PORT = int(os.environ.get('RS_PG_PORT', '5506'))
PORT_BASE = int(os.environ.get('RS_PORT_BASE', '8681'))
JOBS = os.environ.get('RS_JOBS', '4')
PRINT = os.environ.get('AX_PRINT')
PG_BIN = '/usr/lib/postgresql/16/bin'
ACTIVE = None     # build.py sets the chapters that are really built. Programs of other chapters do not run
SHOW = ('content-type', 'location', 'x-request-id', 'retry-after', 'allow', 'www-authenticate', 'set-cookie', 'traceparent',
        'access-control-allow-origin', 'access-control-allow-methods', 'cache-control', 'deprecation', 'sunset')

DEPS = '''axum = { version = "0.8.9", features = ["macros"] }
axum-extra = { version = "0.12.7", features = ["cookie", "typed-header"] }
tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "sync", "time", "test-util"] }
tokio-util = { version = "0.7.20", features = ["rt"] }
tower = { version = "0.5.3", features = ["util", "limit", "load-shed", "timeout"] }
tower-http = { version = "0.7.1", features = ["trace", "cors", "timeout", "request-id", "set-header", "catch-panic", "csrf"] }
tracing = "0.1.45"
tracing-subscriber = { version = "0.3.24", features = ["env-filter", "json"] }
serde = { version = "1", features = ["derive"] }
serde_json = "1"
sqlx = { version = "0.9.1", default-features = false, features = ["runtime-tokio", "postgres", "macros", "migrate"] }
argon2 = "0.6.0"
jsonwebtoken = { version = "12.0.0", default-features = false, features = ["rust_crypto"] }
getrandom = "0.4.4"
sha2 = "0.11.3"
http-body-util = "0.1.5"
metrics = "0.25"
metrics-exporter-prometheus = { version = "0.19", default-features = false }
opentelemetry = "0.33"
opentelemetry_sdk = "0.33"
opentelemetry-otlp = { version = "0.33", default-features = false, features = ["http-json", "trace", "reqwest-client"] }
tracing-opentelemetry = "0.34"'''
# Argon2 is slow on purpose. Without optimisation it is many times slower again, so a debug build would show login times
# that are far from production. These lines optimise only the hashing crates.
PROFILE = '''[profile.dev.package.argon2]
opt-level = 3

[profile.dev.package.blake2]
opt-level = 3'''
MANIFEST = f'''[package]
name = "library"
version = "0.1.0"
edition = "2024"

[dependencies]
{DEPS}

[lints.cargo]
unused_dependencies = "allow"

{PROFILE}
'''


def active():
    return ACTIVE is None or STATE['slug'] in ACTIVE


def rustc():
    return subprocess.run(['rustc', '--version'], capture_output=True, text=True).stdout.split()[1]


def _env(extra=None):
    e = dict(os.environ, CARGO_TARGET_DIR=TARGET, NO_COLOR='1', RUST_BACKTRACE='0', CARGO_TERM_COLOR='never', CARGO_BUILD_JOBS=JOBS,
             PATH=BIN + '/bin' + os.pathsep + os.environ['PATH'])
    for k in ('DATABASE_URL', 'SQLX_OFFLINE', 'SQLX_OFFLINE_DIR', 'PORT', 'RUST_LOG'):
        e.pop(k, None)
    e.update(extra or {})
    return e


# ---------- Postgres ----------
def _psql(sql, db='postgres', flags=('-q', '-tA')):
    r = subprocess.run(['psql', '-h', '127.0.0.1', '-p', str(PG_PORT), '-U', 'postgres', '-d', db, '-v', 'ON_ERROR_STOP=1', *flags, '-c', sql],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'psql failed: {sql[:200]}\n{r.stderr}')
    return r.stdout


def _as_pg(cmd):
    subprocess.run((['su', 'postgres', '-s', '/bin/sh', '-c'] if os.geteuid() == 0 else ['sh', '-c']) + [cmd], check=True, capture_output=True)


def pg_up():
    """Start this task's own Postgres 16. It stays on, so stop it at the end (see AXUM.md)."""
    if subprocess.run([f'{PG_BIN}/pg_isready', '-h', '127.0.0.1', '-p', str(PG_PORT)], capture_output=True).returncode == 0:
        return
    if not os.path.exists(os.path.join(PGDATA, 'PG_VERSION')):
        _as_pg(f'{PG_BIN}/initdb -D {PGDATA} -U postgres -A trust')
    _as_pg(f'{PG_BIN}/pg_ctl -D {PGDATA} -o "-p {PG_PORT} -k /tmp -c listen_addresses=127.0.0.1" -l {PGDATA}/log.txt -w start')


def _fresh(name):
    _psql(f'DROP DATABASE IF EXISTS {name} WITH (FORCE)')
    _psql(f'CREATE DATABASE {name}')
    return f'postgres://postgres@127.0.0.1:{PG_PORT}/{name}'


# ---------- the project ----------
def _sqlx():
    exe = os.path.join(BIN, 'bin', 'sqlx')
    if not os.path.exists(exe):
        subprocess.run(['cargo', 'install', 'sqlx-cli', '--version', '0.9.1', '--no-default-features', '--features', 'postgres', '--locked',
                        '--root', BIN], check=True)
    return exe


def _project(key, files, pg):
    slug = STATE['slug']
    d = os.path.join(PROJ, f'{slug}-{key}')
    shutil.rmtree(d, ignore_errors=True)
    for path, src in dict({'Cargo.toml': MANIFEST}, **files).items():
        p = os.path.join(d, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(src)
    lock = os.path.join(PROJ, 'Cargo.lock')
    if os.path.exists(lock):
        shutil.copy(lock, d)     # the same crate versions everywhere, so nothing compiles twice
    else:
        subprocess.run(['cargo', 'generate-lockfile'], cwd=d, env=_env(), check=True, capture_output=True)
        shutil.copy(os.path.join(d, 'Cargo.lock'), lock)
    dev = run = None
    if pg:
        pg_up()
        _sqlx()
        base = re.sub(r'\W', '_', f'{slug}_{key}')
        dev, run = _fresh(base + '_dev'), _fresh(base + '_run')
        if any(f.startswith('migrations/') for f in files):
            r = subprocess.run(['sqlx', 'migrate', 'run'], cwd=d, env=_env({'DATABASE_URL': dev}), capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f'{key}: sqlx migrate run failed\n{r.stderr}')
    return d, dev, run


def _clean(text, d, port=None):
    text = text.replace(d + '/', '').replace(d, '.').replace(TARGET, 'target')
    text = re.sub(r'/[^\s:]*/registry/src/[^/]+/', '~/.cargo/registry/src/index.crates.io/', text)
    text = re.sub(r'\x1b\[[0-9;]*m', '', text)
    base = re.sub(r'\W', '_', f'{STATE["slug"]}_')
    text = re.sub(re.escape(base) + r'\w+?_(?:run|dev)\b', 'library', text)
    text = text.replace(f':{PG_PORT}', ':5432')
    if port:
        text = text.replace(f':{port}', ':3000').replace(f'port {port}', 'port 3000')
    return text.rstrip('\n')


def _cached(kind, payload, make):
    os.makedirs(CACHE, exist_ok=True)
    sig = hashlib.sha256(json.dumps([kind, rustc(), MANIFEST, STATE['slug'], payload], sort_keys=True).encode()).hexdigest()[:24]
    p = os.path.join(CACHE, sig + '.json')
    if os.path.exists(p):
        return json.load(open(p))
    res = make()
    json.dump(res, open(p, 'w'))
    return res


# ---------- the boxes ----------
def _resolve(key, name, src, notes):
    out, lines = {}, src.split('\n')
    for at, text in (notes or {}).items():
        hit = [i + 1 for i, ln in enumerate(lines) if at in ln]
        if not hit:
            raise SystemExit(f'{key}/{name} in {STATE["slug"]}: no line holds {at!r} for its note')
        out[hit[0]] = text
    return out


def _file(name, src, notes):
    lines = src.rstrip('\n').split('\n')
    body = ''.join(f'<span class="pl-r"><span class="pl-n">{i}</span><span class="pl-c">{_h.escape(t) or " "}</span></span>' for i, t in enumerate(lines, 1))
    nl = ''.join(f'<li><b>Line {n}</b> {t}</li>' for n, t in sorted(notes.items()))
    lang = {'rs': 'Rust', 'sql': 'SQL', 'toml': 'TOML', 'yml': 'YAML'}.get(name.rsplit('.', 1)[-1], 'file')
    return (f'<div class="ax-f"><div class="pl-h"><span>{_h.escape(name)}</span><small>{lang}</small></div><pre class="pl-b">{body}</pre>'
            + (f'<ol class="pl-notes">{nl}</ol>' if nl else '') + '</div>')


def _zip(key, files):
    d = os.path.join(ROOT, 'content', 'rust', 'files', STATE['slug'])
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, key + '.zip')
    with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
        for f, src in sorted(dict({'Cargo.toml': MANIFEST}, **files).items()):
            z.writestr(zipfile.ZipInfo('library/' + f, (2026, 12, 25, 0, 0, 0)), src, zipfile.ZIP_DEFLATED)


def _box(key, files, notes, only, title, out, pg):
    for f in notes or {}:
        if f not in files:
            raise SystemExit(f'{key}: notes for {f}, which is not in the project')
    shown = [f for f in files if only is None or f in only]
    if set(only or []) - set(files):
        raise SystemExit(f'{key}: only names a missing file {set(only) - set(files)}')
    code = ''.join(_file(f, files[f], _resolve(key, f, files[f], (notes or {}).get(f))) for f in shown)
    _zip(key, files)
    more = len(files) - len(shown)
    rest = f' It also holds {more} more file{"s" if more > 1 else ""}, which you have seen before or need not read.' if more and shown else ''
    return (f'<div class="pl ax-run" data-k="{key}"><div class="pl-h"><span>{title or key}</span><small>real run</small></div>{code}{out}'
            f'<div class="ax-foot"><a class="py-dl" href="./files/{STATE["slug"]}/{key}.zip" download>Download this project (.zip)</a>'
            f'<span>Built and run with rustc {rustc()}{" and PostgreSQL 16" if pg else ""}.{rest}</span></div></div>')


def _sub(text, sub):
    for a, b in sub:
        text = re.sub(a, b, text, flags=re.M)
    return text


def _norm(files):
    return {k: v.strip('\n') + '\n' for k, v in files.items()}


def _say(key, text):
    if PRINT and (PRINT == '1' or key in PRINT.split(',')):
        print(f'\n===== {STATE["slug"]} {key}\n{text}')


# ---------- prog ----------
def prog(key, files, cmds=('cargo run -q',), notes=None, title='', pg=False, only=None, env=None, want_error=False, sub=(), timeout=900):
    if not active():
        return ''
    files = _norm(files)

    def make():
        d, dev, run = _project(key, files, pg)
        done = []
        for i, c in enumerate(cmds):
            real, shown = c if isinstance(c, (tuple, list)) else (c, c)
            e = _env(env)
            if pg:
                if 'cargo ' in real and 'OFFLINE' not in real:   # compile against the database that has the tables
                    e['DATABASE_URL'] = dev
                    pre = 'cargo test --no-run -q' if 'cargo test' in real else 'cargo build -q'
                    if real.startswith(('cargo run', 'cargo test')):
                        subprocess.run(pre, shell=True, cwd=d, env=e, capture_output=True)
                        e['DATABASE_URL'] = run
                        if 'migrate!' not in ''.join(files.values()) and 'sqlx::test' not in ''.join(files.values()):
                            e['DATABASE_URL'] = dev
                else:
                    e['DATABASE_URL'] = run
            if real.startswith(('cargo run', 'cargo test')):   # what the compiler says while building is not the point here
                r0 = subprocess.run(('cargo test --no-run -q' if 'cargo test' in real else 'cargo build -q') + (' --release' if '--release' in real else ''),
                                    shell=True, cwd=d, env=dict(e, **({'DATABASE_URL': dev} if dev else {})), capture_output=True, text=True, timeout=timeout)
                if r0.returncode and not (want_error and i == len(cmds) - 1):
                    raise SystemExit(f'{key} does not compile:\n{_clean(r0.stderr, d)[-6000:]}')
            if dev and 'cargo run' in real:
                real = re.sub(r'cargo run( -q)?( --release)?', lambda m: f'{TARGET}/{"release" if m.group(2) else "debug"}/library', real).replace('library --', 'library')
            r = subprocess.run(['bash', '-c', real], cwd=d, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
            bad = want_error and i == len(cmds) - 1
            if (r.returncode != 0) != bad:
                raise SystemExit(f'{key}: "{shown}" ended with {r.returncode}\n{_clean(r.stdout, d)[-6000:]}')
            done.append([shown, _clean(r.stdout, d), bad])
        return done
    res = _cached('prog', [files, list(cmds), pg, env or {}, want_error], make)
    out = ''
    for c, text, bad in res:
        text = _sub(text, sub)
        _say(key, f'$ {c}\n{text}')
        c = c.replace(' -q', '')
        out += f'<div class="ax-c{" ax-bad" if bad else ""}"><pre class="ax-q">$ {_h.escape(c)}</pre>' + (f'<pre class="ax-a">{_h.escape(text)}</pre>' if text else '') + '</div>'
    return _box(key, files, notes, only, title, out, pg)


# ---------- serve ----------
_next = [0]


def _port():
    for _ in range(9):
        p = PORT_BASE + _next[0] % 9
        _next[0] += 1
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(('127.0.0.1', p))
                return p
            except OSError:
                continue
    raise SystemExit('no free port in the task range')


def _curl(c):
    p = ['curl -i']
    if c.get('jar'):
        p.append('-b jar.txt -c jar.txt')
    m = c.get('m', 'GET')
    if m != 'GET' and not (m == 'POST' and ('json' in c or 'body' in c)):
        p.append('-X ' + m)
    if 'json' in c:
        data = json.dumps(c['json'], separators=(',', ':'), ensure_ascii=False)
        p.append('--json @big.json' if len(data) > 200 else f"--json '{data}'")
    for k, v in (c.get('h') or {}).items():
        v = re.sub(r'\{([A-Z_]+)\}', r'$\1', v)
        p.append(f'-H "{k}: {v}"')
    if 'body' in c:
        p.append(f"-d '{c['body']}'")
    url = 'localhost:3000' + re.sub(r'\{([A-Z_]+)\}', r'$\1', c['path'])
    p.append(f'"{url}"' if re.search(r'[?&*]', url) else url)
    return ' '.join(p)


def _call(port, c, saved, jar):
    put = lambda s: re.sub(r'\{([A-Z_]+)\}', lambda m: saved.get(m.group(1), m.group(0)), s)
    h = {k: put(v) for k, v in (c.get('h') or {}).items()}
    low = {k.lower() for k in h}
    data = None
    if 'json' in c:
        data = put(json.dumps(c['json'], separators=(',', ':'), ensure_ascii=False))
        if 'content-type' not in low:
            h['content-type'] = 'application/json'
    elif 'body' in c:
        data = c['body']
        if 'content-type' not in low:
            h['content-type'] = 'application/x-www-form-urlencoded'   # what curl -d sends
    if c.get('jar') and jar:
        h['cookie'] = '; '.join(f'{k}={v}' for k, v in jar.items())
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=c.get('limit', 60))
    t0 = time.time()
    try:
        conn.request(c.get('m', 'GET'), put(c['path']), body=data.encode() if data is not None else None, headers=h)
        r = conn.getresponse()
        body = r.read().decode('utf-8', 'replace')
    except (http.client.HTTPException, OSError) as e:
        name = {'RemoteDisconnected': 'curl: (52) Empty reply from server', 'ConnectionRefusedError': 'curl: (7) Failed to connect to localhost port 3000',
                'ConnectionResetError': 'curl: (56) Recv failure: Connection reset by peer', 'TimeoutError': '(the client gave up waiting and closed the connection)'}.get(type(e).__name__, type(e).__name__)
        return {'status': 0, 'reason': name, 'heads': [], 'body': '', 'ms': (time.time() - t0) * 1000}
    finally:
        conn.close()
    want = [x.lower() for x in c['show']] if 'show' in c else SHOW
    heads = [f'{k.lower()}: {v}' for k, v in r.getheaders() if k.lower() in want]
    if c.get('jar'):
        for k, v in r.getheaders():
            if k.lower() == 'set-cookie':
                n, _, rest = v.partition('=')
                val = rest.split(';')[0]
                jar.pop(n, None)
                if val and 'Max-Age=0' not in v:
                    jar[n] = val
    for name, field in (c.get('save') or {}).items():
        saved[name] = str(json.loads(body)[field])
    return {'status': r.status, 'reason': r.reason, 'heads': heads, 'body': body, 'ms': (time.time() - t0) * 1000}


def _serve(key, files, calls, pg, env):
    d, dev, run = _project(key, files, pg)
    r = subprocess.run(['cargo', 'build', '-q'], cwd=d, env=_env({'DATABASE_URL': dev} if pg else {}), capture_output=True, text=True, timeout=1800)
    if r.returncode:
        raise SystemExit(f'{key} does not compile:\n{_clean(r.stderr, d)[-7000:]}')
    if r.stderr.strip():
        print(f'{key}: the compiler warns\n{_clean(r.stderr, d)[-1500:]}')
    port = _port()
    e = _env(dict(env or {}, PORT=str(port)))
    if pg:
        e['DATABASE_URL'] = run
    logp = os.path.join(d, 'server.log')
    p = subprocess.Popen([os.path.join(TARGET, 'debug', 'library')], cwd=d, env=e, stdout=open(logp, 'w'), stderr=subprocess.STDOUT, start_new_session=True)
    pos = [0]

    def log():
        with open(logp, encoding='utf-8') as f:
            f.seek(pos[0])
            t = f.read()
            pos[0] = f.tell()
        return _clean(t, d, port)
    out, saved, jar, bg = [], {}, {}, {}
    try:
        for _ in range(400):
            with socket.socket() as s:
                if p.poll() is not None or s.connect_ex(('127.0.0.1', port)) == 0:
                    break
            time.sleep(0.025)
        time.sleep(0.25)
        out.append({'log': log(), 'dead': p.poll()})
        if p.poll() is None:
            for c in calls:
                row = {}
                if 'sleep' in c:
                    time.sleep(c['sleep'])
                elif 'sql' in c:
                    row = {'body': _psql(c['sql'], re.sub(r'\W', '_', f'{STATE["slug"]}_{key}') + '_run', flags=()).rstrip('\n')}
                elif 'sig' in c:
                    os.kill(p.pid, getattr(signal, 'SIG' + c['sig']))
                elif 'join' in c:
                    t, res = bg[c['join']]
                    t.join()
                    row = res[0]
                elif 'burst' in c:
                    res = []
                    ts = [threading.Thread(target=lambda: res.append(_call(port, c, saved, {}))) for _ in range(c['burst'])]
                    t0 = time.time()
                    [t.start() for t in ts]
                    [t.join() for t in ts]
                    n = {}
                    for x in res:
                        k = f'{x["status"]} {x["reason"]}' if x['status'] else x['reason']
                        n[k] = n.get(k, 0) + 1
                    row = {'counts': n, 'ms': (time.time() - t0) * 1000, 'slowest': max(x['ms'] for x in res), 'fastest': min(x['ms'] for x in res)}
                elif 'bg' in c:
                    res = []
                    t = threading.Thread(target=lambda c=c, res=res: res.append(_call(port, c, saved, jar)))
                    t.start()
                    bg[c['bg']] = (t, res)
                else:
                    row = _call(port, c, saved, jar)
                time.sleep(c.get('wait', 0.12))
                row = dict(row, log=log())
                if 'body' in row:
                    row['body'] = _clean(row['body'], d, port)
                    row['heads'] = [_clean(x, d, port) for x in row.get('heads', [])]
                out.append(row)
    finally:
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGINT)
                p.wait(10)
            except (subprocess.TimeoutExpired, ProcessLookupError):
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
    time.sleep(0.1)
    out.append({'log': log(), 'dead': p.returncode})
    return out


def serve(key, files, calls, notes=None, title='', pg=False, only=None, env=None, sub=(), end=False):
    """end=True also shows what the server writes when it is stopped with Ctrl+C."""
    if not active():
        return ''
    files = _norm(files)
    res = _cached('serve', [files, [{k: v for k, v in c.items() if k != 'note'} for c in calls], pg, env or {}], lambda: _serve(key, files, calls, pg, env))
    rows, plain = [], []

    def row(q, a, lg='', note='', cls=''):
        a, lg = _sub(a, sub), _sub(lg, sub)
        plain.append(f'{q}\n{a}' + (f'\n   server | ' + lg.replace('\n', '\n   server | ') if lg else ''))
        rows.append(f'<div class="ax-c {cls}">' + (f'<p class="ax-note">{note}</p>' if note else '') + (f'<pre class="ax-q">{_h.escape(q)}</pre>' if q else '')
                    + (f'<pre class="ax-a">{_h.escape(a)}</pre>' if a else '')
                    + (f'<div class="ax-log"><b>server log</b><pre>{_h.escape(lg)}</pre></div>' if lg else '') + '</div>')
    pre = ''.join(f'{k}="{v}" ' for k, v in (env or {}).items() if len(str(v)) < 40)
    first = res[0]
    row(f'$ {pre}cargo run', f'(the program ended with exit code {first["dead"]})' if first['dead'] is not None else '', first['log'])
    for c, r in zip(calls, res[1:]):
        note, lg = c.get('note', ''), r.get('log', '')
        if 'sleep' in c:
            row('', c.get('text', f'(wait {c["sleep"]} s)'), lg, note, 'ax-wait')
        elif 'sql' in c:
            row(f'$ psql library -c "{c["sql"]}"', r['body'], lg, note)
        elif 'sig' in c:
            row(f'$ kill -{c["sig"]} <pid of the server>', '', lg, note)
        elif 'burst' in c:
            a = '\n'.join(f'{n:4d} x {k}' for k, n in sorted(r['counts'].items()))
            if c.get('time', True):
                a += f'\nfirst answer after {round(r["fastest"], -1):.0f} ms, last after {round(r["slowest"], -1):.0f} ms'
            row(f'{c["burst"]} at the same time: {_curl(c)}', a, lg, note, 'ax-burst')
        elif 'bg' in c:
            row(f'$ {_curl(c)} &', '(still running in the background)', lg, note)
        else:
            q = f'(the answer of the request in the background)' if 'join' in c else '$ ' + _curl(c)
            if r['status']:
                b = r['body'].rstrip('\n')
                a = f'HTTP/1.1 {r["status"]} {r["reason"]}' + ''.join('\n' + x for x in r['heads']) + (f'\n\n{b if len(b) < 1600 else b[:1600] + " ..."}' if b else '')
            else:
                a = r['reason']
            if c.get('time'):
                a += f'\n\n(took {round(r["ms"], -1):.0f} ms)'
            row(q, a, lg, note, 'ax-bad' if not r['status'] or r['status'] >= 400 else 'ax-ok')
    if end and res[-1]['log']:
        row('^C', '', res[-1]['log'], 'Ctrl+C stops the server.')
    _say(key, '\n\n'.join(plain))
    return _box(key, files, notes, only, title, ''.join(rows), pg)


# ---------- text helpers ----------
def at(src, notes):
    """Notes for show() by a piece of the line instead of its number: show(name, src, at(src, {'let x': '...'}))"""
    return _resolve('show', 'the text', src, notes)


def story(title, when, text, src):
    if not src.startswith('https://'):
        raise SystemExit(f'story "{title}": give the https link of the source')
    return (f'<div class="ax-story"><div class="ax-sh"><b>{title}</b><small>{when}</small></div><div>{text}</div>'
            f'<a href="{_h.escape(src)}" target="_blank" rel="noopener">Read the source</a></div>')


def fill(text, **boxes):
    names = re.findall(r'\[\[([\w-]+)\]\]', text)
    if set(names) != set(boxes):
        raise SystemExit(f'fill() in {STATE["slug"]}: the text wants {sorted(set(names) - set(boxes))}, not used: {sorted(set(boxes) - set(names))}')
    return re.sub(r'\[\[([\w-]+)\]\]', lambda m: boxes[m.group(1)], text)


def spread(K):
    for i, q in enumerate(K.quizzes):
        if q['a'] != 0:
            raise SystemExit(f'spread(): quiz {i + 1} in {STATE["slug"]} does not have the right answer first')
        n, right, rest = len(q['o']), q['o'][0], q['o'][1:]
        at = (i * 3 + len(STATE['slug'])) % n if i % 4 else (i // 4 + 1) % n
        q['o'], q['a'] = rest[:at] + [right] + rest[at:], at
