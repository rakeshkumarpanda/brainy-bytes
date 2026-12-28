"""Real Go services at build time, for the "Go services" part (svc-topics/). Read SERVICES.md in this folder first.

The browser Go runner (yaegi in assets/playground/gorun.wasm) cannot run Gin, pgx or any program that needs a third
party module, a network port or a database. These helpers run such programs with the real Go toolchain on the machine
that builds the page, record what really happened, and show it with a clear "Run on the build machine" label.

    svcmod(key, files, cmds, notes, title, pg=False, show=(), want_error=False, env=None, pre=(), only=None, sub=())
        A module of several files. It is written to a temp folder, `go mod tidy` fills go.sum (quietly), then each
        command in cmds runs and its real output is shown (default: go run .). pg=True gives the program a fresh,
        empty Postgres database in DATABASE_URL. show=['db/query.sql.go'] also shows files that a command made
        (sqlc generate). pre=[cmd, ...] runs before go mod tidy, for code generators. The command 'sqlc' is the sqlc binary that this kit installs once with go install.
        A command is a list, or one string that bash runs (pipes and && work, and the page shows the string).
    goserve(key, files, calls, notes, title, pg=False, env=None, setup=(), log=True, only=None, sub=())
        A server. `go run .` starts it with PORT set to a free port in the task's range, the kit waits until the port
        answers, sends every call as a real HTTP request (calls are dicts: m, path, body, h, show, note, save,
        or {'sleep': seconds}). save={'ADMIN': 'token'} keeps the JSON field token of that reply, and a later header
        value with {ADMIN} in it gets that value (the curl line shows $ADMIN). Then it sends SIGINT to the process group (graceful shutdown) and kills it after 10 s.
        The page shows each request as a curl line with the real status, chosen headers and body, then the server's
        own log. setup=[cmd, ...] runs before the server starts (sqlc generate, goose up).
    env={'ADMIN_PORT': '{PORT2}'} gives goserve a second free port in that variable. Calls with 'admin': True go there. The page shows it as 6060.
    only=['main.go']    show only these files on the page. The folder list still names all of them, and each stays downloadable.
    sub=[(regex, text)] change the recorded output before it is shown, for values that differ in each run
    pg_url(db)  the URL of a fresh database on the task's Postgres (starts that Postgres if it is not running)

Where things live, set by environment variables so that parallel builds do not collide (defaults in brackets):
    GO_SVC_TASK        name used in every /tmp path                  [go-svc]
    GO_SVC_PG_PORT     Postgres 16 port, data in /tmp/<task>-pg       [5505]
    GO_SVC_PORT_FROM   first of the ports for the servers             [21000]
    GO_SVC_PORTS       how many ports the servers may use              [100]
    GO_SVC_PRINT       1 = print every output as text while a topic file loads (tools/go-build/try.py sets it)
    GOMODCACHE         /tmp/<task>-gomodcache, so module downloads are cached between builds and kept apart from
                       the default cache that the browser runner build uses
Results are cached in .cache/ (s<hash>.json) by the files, calls and Go version, so a rebuild is quick and stable.
Delete the matching cache file, or the whole .cache folder, to run them again.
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
import tempfile
import time

import gokit
from gokit import STATE, CACHE, _lines, _notes, _save

TASK = os.environ.get('GO_SVC_TASK', 'go-svc')
PG_PORT = int(os.environ.get('GO_SVC_PG_PORT', '5505'))
PORT_FROM = int(os.environ.get('GO_SVC_PORT_FROM', '21000'))
PORTS = int(os.environ.get('GO_SVC_PORTS', '100'))
PRINT = os.environ.get('GO_SVC_PRINT') == '1'
MODCACHE = f'/tmp/{TASK}-gomodcache'
PGDATA = f'/tmp/{TASK}-pg'
BIN = f'/tmp/{TASK}-bin'
SQLC = 'v1.32.0'
PG_BIN = '/usr/lib/postgresql/16/bin'
SHOW_HEADERS = ('Content-Type', 'Location', 'X-Request-Id', 'Retry-After', 'Allow', 'WWW-Authenticate',
                'Access-Control-Allow-Origin', 'Access-Control-Allow-Methods', 'Access-Control-Allow-Headers',
                'Access-Control-Allow-Credentials', 'Access-Control-Max-Age', 'Vary', 'X-Ratelimit-Remaining')
_GOV = None


def go_version():
    """The real toolchain the services run with, for example go1.27.5 (GOTOOLCHAIN=local)."""
    global _GOV
    if _GOV is None:
        _GOV = subprocess.run(['go', 'env', 'GOVERSION'], capture_output=True, text=True,
                              env=dict(os.environ, GOTOOLCHAIN='local')).stdout.strip()
    return _GOV


def _env(extra=None):
    os.makedirs(MODCACHE, exist_ok=True)
    e = dict(os.environ, GOMODCACHE=MODCACHE, GOTOOLCHAIN='local', GOFLAGS='-mod=mod', GO111MODULE='on',
             GIN_MODE=os.environ.get('GIN_MODE', 'debug'), PATH=BIN + os.pathsep + os.environ.get('PATH', ''))
    e.pop('DATABASE_URL', None)
    e.update(extra or {})
    return e


# ---------- Postgres ----------
def _pg_ready():
    return subprocess.run([PG_BIN + '/pg_isready', '-h', '/tmp', '-p', str(PG_PORT)], capture_output=True).returncode == 0


def _pg_start():
    if _pg_ready():
        return
    as_pg = ['su', 'postgres', '-c'] if os.geteuid() == 0 else ['bash', '-c']
    if not os.path.exists(os.path.join(PGDATA, 'PG_VERSION')):
        os.makedirs(PGDATA, exist_ok=True)
        if os.geteuid() == 0:
            shutil.chown(PGDATA, 'postgres')
        subprocess.run(as_pg + [f'{PG_BIN}/initdb -D {PGDATA} -U postgres -A trust >/dev/null'], check=True)
    subprocess.run(as_pg + [f'{PG_BIN}/pg_ctl -D {PGDATA} -o "-p {PG_PORT} -k /tmp" -l {PGDATA}/log.txt start >/dev/null'], check=True)
    for _ in range(50):
        if _pg_ready():
            return
        time.sleep(0.2)
    raise SystemExit(f'Postgres on port {PG_PORT} did not start, see {PGDATA}/log.txt')


def _psql(sql, db='postgres'):
    r = subprocess.run(['psql', '-h', '/tmp', '-p', str(PG_PORT), '-U', 'postgres', '-d', db, '-v', 'ON_ERROR_STOP=1',
                        '-qtAc', sql], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('psql failed: ' + r.stderr)
    return r.stdout


def pg_version():
    _pg_start()
    return _psql('show server_version').strip().split()[0]


def pg_url(db):
    """Drop and create database db, return its URL. Shown on pages as postgres://postgres@localhost:5432/<db>."""
    _pg_start()
    db = re.sub(r'[^a-z0-9_]', '_', db.lower())
    _psql(f'DROP DATABASE IF EXISTS {db} WITH (FORCE)')
    _psql(f'CREATE DATABASE {db}')
    return f'postgres://postgres@localhost:{PG_PORT}/{db}?sslmode=disable'


def _scrub(text, d, port=None):
    text = text.replace(d + '/', '').replace(d, '.')
    text = text.replace(MODCACHE, '$GOMODCACHE').replace(f'localhost:{PG_PORT}', 'localhost:5432')
    text = text.replace(f'port={PG_PORT}', 'port=5432')
    if port:
        text = text.replace(f'localhost:{port}', 'localhost:8080').replace(f':{port}', ':8080')
    return text


# ---------- tools ----------
def _sqlc():
    exe = os.path.join(BIN, 'sqlc')
    if not os.path.exists(exe):
        os.makedirs(BIN, exist_ok=True)
        r = subprocess.run(['go', 'install', f'github.com/sqlc-dev/sqlc/cmd/sqlc@{SQLC}'], capture_output=True, text=True,
                           env=_env({'GOBIN': BIN, 'CGO_ENABLED': '1'}), timeout=1200)
        if r.returncode:
            raise SystemExit('could not install sqlc: ' + r.stderr[-2000:])
    return exe


def _write(d, files):
    for path, src in files.items():
        full = os.path.join(d, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'w', encoding='utf-8').write(src)


def _tidy(d, env):
    r = subprocess.run(['go', 'mod', 'tidy'], cwd=d, capture_output=True, text=True, timeout=600, env=env)
    if r.returncode:
        raise SystemExit(f'go mod tidy failed in {STATE["slug"]}:\n{r.stderr[-3000:]}')


def _shown(c):
    return c if isinstance(c, str) else ' '.join(c)


def _cmd(c, d, env, timeout=600):
    if isinstance(c, str):
        if 'sqlc ' in c:
            _sqlc()
        c = ['bash', '-c', c]
    c = list(c)
    if c[0] == 'sqlc':
        c[0] = _sqlc()
    r = subprocess.run(c, cwd=d, capture_output=True, text=True, timeout=timeout, env=env)
    return r.stdout + r.stderr, r.returncode


def fmt_go(src, what='a Go file'):
    """gofmt the source, so topic files may indent Go with spaces. The page shows gofmt's output."""
    r = subprocess.run(['gofmt'], input=src, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'gofmt failed for {what} in {STATE["slug"]}:\n{r.stderr}')
    return r.stdout


def _check(files, key):
    for k, v in files.items():
        if k.endswith('.go'):
            files[k] = fmt_go(v, f'{key}/{k}')


def _cached(kind, payload):
    os.makedirs(CACHE, exist_ok=True)
    sig = hashlib.sha256(json.dumps([kind, go_version(), payload], sort_keys=True).encode()).hexdigest()[:24]
    return os.path.join(CACHE, 's' + sig + '.json')


def _badge(extra=''):
    pg = f' and PostgreSQL {pg_version()}' if 'pg' in extra else ''
    need = [w for w, k in (('third party modules', ''), ('a network port', 'port'), ('a real database', 'pg')) if k in extra]
    need = ', '.join(need[:-1]) + ' and ' + need[-1] if len(need) > 1 else need[0]
    return (f'<div class="py-local go-bm"><b>Run on the build machine.</b> The browser Go runner of this site cannot run '
            f'this program, because it needs {need}. It ran for real with {go_version()}{pg} on the machine '
            f'that built this page, and the output below is copied from that run. The build used spare ports, which the page '
            f'shows as 8080 for the server and 5432 for Postgres, the ports you use at home. Run it yourself with the '
            f'steps in the setup box of this chapter.</div>')


def _resolve(key, name, src, notes):
    """Line notes may name a line by its number or by a piece of text on it (the first line that holds it)."""
    out, lines = {}, src.split('\n')
    for at, text in (notes or {}).items():
        if isinstance(at, int):
            out[at] = text
            continue
        hit = [i + 1 for i, ln in enumerate(lines) if at in ln]
        if not hit:
            raise SystemExit(f'{key}/{name} in {STATE["slug"]}: no line holds {at!r} for its note')
        out[hit[0]] = text
    return out


def _files_html(key, files, notes, only=None):
    parts = []
    notes = {k: _resolve(key, k, files[k], v) for k, v in (notes or {}).items()}
    for k, v in files.items():
        _save(key + '__' + k.replace('/', '__'), v)
        if only is not None and k not in only:
            continue
        lang = 'Go' if k.endswith('.go') else k.rsplit('.', 1)[-1]
        parts.append(f'<div class="go-mf"><div class="pl-h"><span>{_h.escape(k)}</span><small>{_h.escape(lang)}</small></div>'
                     f'<pre class="go-src go-plain" data-no-try="1">{_lines(v.rstrip(chr(10)))}</pre>{_notes((notes or {}).get(k))}</div>')
    return ''.join(parts)


def svcmod(key, files, cmds=(('go', 'run', '.'),), notes=None, title='', pg=False, show=(), want_error=False, env=None, pre=(), only=None, sub=()):
    files = {k: v.strip('\n') + '\n' for k, v in files.items()}
    _check(files, key)
    cmds = [c if isinstance(c, str) else list(c) for c in cmds]
    pre = [c if isinstance(c, str) else list(c) for c in pre]
    path = _cached('mod', [files, cmds, pg, list(show), env or {}, pre])
    if os.path.exists(path):
        res = json.load(open(path))
    else:
        with tempfile.TemporaryDirectory(prefix=TASK + '-') as d:
            _write(d, files)
            e = _env(env)
            if pg:
                e['DATABASE_URL'] = pg_url(f'{STATE["slug"]}_{key}')
            out, code = '', 0
            for c in pre:  # before go mod tidy (sqlc generate), shown like the other commands
                o, code = _cmd(c, d, e)
                out += '$ ' + _shown(c) + '\n' + o
                if code:
                    break
            if not code:
                _tidy(d, e)
            for c in (cmds if not code else []):
                o, code = _cmd(c, d, e)
                out += '$ ' + _shown(c) + '\n' + o
                if code:
                    break
            made = {}
            for f in show:
                p = os.path.join(d, f)
                made[f] = open(p, encoding='utf-8').read() if os.path.exists(p) else '(not made)'
            res = {'out': _scrub(out, d), 'code': code, 'made': made}
        if bool(res['code']) == bool(want_error):
            json.dump(res, open(path, 'w'))
    for a, b in sub:
        res['out'] = re.sub(a, b, res['out'], flags=re.M)
    if PRINT:
        print(f'\n===== {key}\n{res["out"]}' + ''.join(f'\n--- {k}\n{v}' for k, v in res['made'].items()))
    if res['code'] and not want_error:
        raise SystemExit(f'svcmod({key}) in {STATE["slug"]} failed:\n{res["out"][-4000:]}')
    if want_error and not res['code']:
        raise SystemExit(f'svcmod({key}) in {STATE["slug"]} should fail but did not')
    made = ''.join(f'<div class="go-mf"><div class="pl-h"><span>{_h.escape(k)} (made by the run)</span><small>Go</small></div>'
                   f'<pre class="go-src go-plain" data-no-try="1">{_lines(v.rstrip(chr(10)))}</pre></div>' for k, v in res['made'].items())
    tree = '\n'.join(sorted(list(files) + list(res['made'])))
    return (f'<div class="go-run go-proj go-svc" data-k="{key}"><div class="pl-h"><span>{_h.escape(title or key)}</span><small>{len(files)} files</small></div>'
            f'<div class="go-tree"><b>Folder</b><pre>{_h.escape(tree)}</pre></div>{_files_html(key, files, notes, only)}'
            f'<div class="go-out"><b>Real run on the build machine ({go_version()})</b><pre>{_h.escape(res["out"].rstrip(chr(10)))}</pre></div>'
            f'{made}{_badge("pg" if pg else "")}</div>')


def _free_port(skip=0):
    for p in range(PORT_FROM, PORT_FROM + PORTS):
        if p == skip:
            continue
        with socket.socket() as s:
            try:
                s.bind(('127.0.0.1', p))
                return p
            except OSError:
                continue
    raise SystemExit(f'no free port in {PORT_FROM} to {PORT_FROM + PORTS - 1}')


def _wait(port, proc, secs=240):
    end = time.time() + secs
    while time.time() < end:
        if proc.poll() is not None:
            return False
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.2)
    return False


def _curl(c):
    parts = ['curl -i']
    if c.get('m', 'GET') != 'GET':
        parts.append('-X ' + c['m'])
    url = ('localhost:6060' if c.get('admin') else 'localhost:8080') + c['path']
    parts.append(f"'{url}'" if re.search(r'[?&*\[\]]', url) else url)
    for k, v in (c.get('h') or {}).items():
        v = re.sub(r'\{([A-Z_]+)\}', r'$\1', v)
        parts.append(f'-H "{k}: {v}"' if '$' in v else f"-H '{k}: {v}'")
    if c.get('body') is not None:
        parts.append(f"-d '{c['body']}'")
    return ' '.join(parts)


def _call(port, c):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
    h = dict(c.get('h') or {})
    body = c.get('body')
    if body is not None and 'Content-Type' not in h:
        h['Content-Type'] = 'application/json'
    conn.request(c.get('m', 'GET'), c['path'], body=body.encode() if body is not None else None, headers=h)
    r = conn.getresponse()
    data = r.read().decode('utf-8', 'replace')
    want = set(SHOW_HEADERS) | set(c.get('show') or ())
    heads = [f'{k}: {v}' for k, v in r.getheaders() if k.lower() in {w.lower() for w in want}]
    conn.close()
    return {'status': r.status, 'reason': r.reason, 'heads': heads, 'body': data}


def goserve(key, files, calls, notes=None, title='', pg=False, env=None, setup=(), log=True, only=None, sub=()):
    files = {k: v.strip('\n') + '\n' for k, v in files.items()}
    _check(files, key)
    setup = [c if isinstance(c, str) else list(c) for c in setup]
    path = _cached('serve', [files, [{k: v for k, v in c.items() if k != 'note'} for c in calls], pg, setup, env or {}, log])
    if os.path.exists(path):
        res = json.load(open(path))
    else:
        res = _serve(key, files, calls, pg, env, setup)
        if not res.get('fail'):
            json.dump(res, open(path, 'w'))
    if res.get('fail'):
        raise SystemExit(f'goserve({key}) in {STATE["slug"]} failed: {res["fail"]}\n{res.get("log", "")[-4000:]}')
    for a, b in sub:
        res['log'] = re.sub(a, b, res['log'], flags=re.M)
        for r in res['calls']:
            if r:
                r['body'] = re.sub(a, b, r['body'], flags=re.M)
                r['heads'] = [re.sub(a, b, x) for x in r['heads']]
    if PRINT:
        print(f'\n===== {key}')
        for c, r in zip(calls, res['calls']):
            print(f'(wait {c["sleep"]} s)' if 'sleep' in c else f'$ {_curl(c)}\n{r["status"]} {r["heads"]}\n{r["body"]}')
        print('--- log\n' + res['log'])
    rows = []
    for c, r in zip(calls, res['calls']):
        if 'sleep' in c:
            rows.append(f'<div class="go-call go-wait">(the client waits {c["sleep"]} s)</div>')
            continue
        st = 'ok' if r['status'] < 400 else 'bad'
        note = f'<p class="go-cn">{c["note"]}</p>' if c.get('note') else ''
        resp = f'HTTP/1.1 {r["status"]} {r["reason"]}' + ''.join('\n' + x for x in r['heads']) + ('\n\n' + r['body'].rstrip('\n') if r['body'] else '')
        rows.append(f'<div class="go-call go-{st}"><pre class="go-req">$ {_h.escape(_curl(c))}</pre>'
                    f'<pre class="go-resp">{_h.escape(resp)}</pre>{note}</div>')
    pre = ''.join(f'$ {_shown(c)}\n{o}' for c, o in res['setup'])
    logbox = (f'<div class="go-out"><b>The server\'s own log during the run</b><pre>{_h.escape(res["log"].rstrip(chr(10))) or "(nothing logged)"}</pre></div>'
              if log else '')
    setupbox = f'<div class="go-out"><b>Before the server starts</b><pre>{_h.escape(pre.rstrip(chr(10)))}</pre></div>' if setup else ''
    tree = '\n'.join(sorted(files))
    return (f'<div class="go-run go-proj go-svc" data-k="{key}"><div class="pl-h"><span>{_h.escape(title or key)}</span><small>{len(files)} files</small></div>'
            f'<div class="go-tree"><b>Folder</b><pre>{_h.escape(tree)}</pre></div>{_files_html(key, files, notes, only)}{setupbox}'
            f'<div class="go-out go-calls"><b>Real requests to the running server (<code>go run .</code>, {go_version()})</b>{"".join(rows)}</div>'
            f'{logbox}{_badge("port pg" if pg else "port")}</div>')


def _serve(key, files, calls, pg, env, setup):
    with tempfile.TemporaryDirectory(prefix=TASK + '-') as d:
        _write(d, files)
        port = _free_port()
        second = _free_port(port) if '{PORT2}' in (env or {}).values() else port
        e = _env(dict({k: str(second) if v == '{PORT2}' else v for k, v in (env or {}).items()}, PORT=str(port)))
        if pg:
            e['DATABASE_URL'] = pg_url(f'{STATE["slug"]}_{key}')
        done = []
        for c in setup:  # before go mod tidy, so that code made by sqlc generate is there for tidy to see
            o, code = _cmd(c, d, e)
            done.append([c, _scrub(o, d)])
            if code:
                return {'fail': 'setup ' + _shown(c), 'log': o}
        _tidy(d, e)
        # build first, so the wait below is only the start of the server
        o, code = _cmd(['go', 'build', '-o', os.devnull, '.'], d, e)
        if code:
            return {'fail': 'go build', 'log': _scrub(o, d)}
        logf = open(os.path.join(d, '.server.log'), 'w+')
        proc = subprocess.Popen(['go', 'run', '.'], cwd=d, env=e, stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
        out = []
        try:
            if not _wait(port, proc):
                logf.seek(0)
                return {'fail': 'the server did not open its port', 'log': logf.read()}
            saved = {}
            for c in calls:
                if 'sleep' in c:
                    time.sleep(c['sleep'])
                    out.append({})
                    continue
                c2 = json.loads(json.dumps(c))
                for name, val in saved.items():
                    c2['h'] = {k: v.replace('{' + name + '}', val) for k, v in (c2.get('h') or {}).items()}
                r = _call(second if c.get('admin') else port, c2)
                for name, field in (c.get('save') or {}).items():
                    saved[name] = str(json.loads(r['body'])[field])
                out.append(r)
        finally:
            try:
                os.killpg(proc.pid, signal.SIGINT)
                proc.wait(10)
            except (subprocess.TimeoutExpired, ProcessLookupError):
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
        logf.seek(0)
        text = logf.read()
        text = re.sub(r'^exit status \d+\n?', '', text, flags=re.M)
        for r in out:
            if r:
                r['body'] = _scrub(r['body'], d, port)
                r['heads'] = [_scrub(h, d, port) for h in r['heads']]
        text = _scrub(text, d, port)
        if second != port:
            text = text.replace(f':{second}', ':6060')
        return {'calls': out, 'log': text, 'setup': done}


# serve.go: the same small file in every server of this part. It reads PORT (8080 when unset), serves the handler and
# shuts down gracefully on Ctrl+C (SIGINT) or SIGTERM, which is also how goserve() stops the server.
SERVE_GO = """
package main

import (
	"context"
	"errors"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

// serve runs h on PORT until Ctrl+C or SIGTERM, then gives open requests 5 seconds to finish.
func serve(h http.Handler) {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	srv := &http.Server{Addr: ":" + port, Handler: h, ReadHeaderTimeout: 5 * time.Second}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	go func() {
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			log.Fatal(err)
		}
	}()
	log.Printf("listening on :%s", port)
	<-ctx.Done()
	shut, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	if err := srv.Shutdown(shut); err != nil {
		log.Printf("shutdown: %v", err)
	}
	log.Print("stopped cleanly")
}
"""


def gomod(name, *reqs):
    """A go.mod for module example.com/<name> with the given 'path version' requirements."""
    req = ''.join(f'\t{r}\n' for r in reqs)
    return f'module example.com/{name}\n\ngo 1.27\n' + (f'\nrequire (\n{req})\n' if reqs else '')


def story(title, when, text, src):
    """A real incident or release with its date and a link to the primary source (the company's own post or the advisory)."""
    if not src.startswith('https://'):
        raise SystemExit(f'story "{title}": give the https link of the source')
    return (f'<div class="go-story"><div class="go-sh"><b>{title}</b><small>{when}</small></div><div>{text}</div>'
            f'<a href="{_h.escape(src)}" target="_blank" rel="noopener">Read the source</a></div>')


def fill(text, **boxes):
    """Put boxes (programs, animations, tables) into plain lesson text, where it says [[name]]. Unlike an f-string, the
    text may hold braces. The build stops when a name is missing or a box is never used."""
    names = re.findall(r'\[\[([\w-]+)\]\]', text)
    if set(names) != set(boxes):
        raise SystemExit(f'fill() in {STATE["slug"]}: the text wants {sorted(set(names) - set(boxes))}, not used: {sorted(set(boxes) - set(names))}')
    return re.sub(r'\[\[([\w-]+)\]\]', lambda m: boxes[m.group(1)], text)


def spread(K):
    """Write every quiz question with the right answer first (index 0). This moves the right answers to other places, the same
    way in each build. Call it once after the last K.quiz()."""
    for i, q in enumerate(K.quizzes):
        if q['a'] != 0:
            raise SystemExit(f'spread(): quiz {i + 1} in {STATE["slug"]} does not have the right answer first')
        n, right = len(q['o']), q['o'][0]
        rest = q['o'][1:]
        at = (i * 3 + len(STATE['slug'])) % n if i % 4 else (i // 4 + 1) % n
        q['o'] = rest[:at] + [right] + rest[at:]
        q['a'] = at


def sol(title, html):
    """A model solution behind a button."""
    return f'<details class="go-sol"><summary>{title}</summary><div>{html}</div></details>'
