"""Boxes the Go topic files use on top of cvkit, coreaikit, pykit (show, term, grow), cykit (talk) and gakit (setup,
lab, stack).

    chapter(slug)            call first in a topic file (it also resets pykit's state)
    gorun(key, src, notes, stdin='', title='', local='')
                             a Go program. When the page is built it runs twice:
                               1. with the real Go toolchain (GOTOOLCHAIN=go1.27.0, go run), which gives the output shown
                               2. with the Go runner of the Code Playground (tools/go-runner, the yaegi interpreter), which
                                  records every line for the "Step line by line" viewer (assets/gostep.js)
                             When both print the same, the page gets the recording. When they differ (a feature the browser
                             runner does not have), the page shows the real output only and says so.
                             local='why' marks a program that needs your own computer (files, network, a real clock). It
                             still runs for real when the page is built.
                             notes = {line number: what this line does}
                             The program is also written to content/golang/files/<slug>/<key>.go for download.
    gofile(key, src, notes, title, lang='go')
                             a file that is shown and downloaded but not run here (go.mod, a test file, a Dockerfile, a
                             program that needs a third party module)
    gomodule(key, files, cmd, notes, title, want_error=False)
                             a small project of several files ({'go.mod': ..., 'shop/cart.go': ...}). The build writes it
                             to a temp folder and runs cmd (default go run .) with real Go, then shows every file and the
                             real terminal output. notes = {'path': {line: text}}. Files are saved for download.
    sh(lines, title)         a terminal session (pykit term)
    task(id, lv, title, text, starter, solution, want, hint)
                             a practice task: the starter code (Try it in the playground) and a model solution behind a
                             button. The build runs the solution with real Go and checks it prints want exactly.
    see(sid, tid, title, why)
                             a card that links to a chapter of another subject or a later chapter of this one
    GO_VERSION               the Go release the pages are checked with

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes outside
<pre> and <code>.
"""
import hashlib
import html as _h
import json
import os
import re
import subprocess
import tempfile

import pykit
from cvkit import table  # noqa: F401
from pykit import term, show  # noqa: F401
from gakit import setup, lab, stack  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RUNNER = os.path.join(ROOT, 'tools', 'go-runner')
CACHE = os.path.join(HERE, '.cache')
GO_VERSION = '1.27.4'
SUBJECT = 'golang'
STATE = {'slug': None, 'keys': set()}
_cat = None
PLANNED = set()


def chapter(slug):
    pykit.chapter(slug)
    STATE.update(slug=slug, keys=set())


def _cli():
    exe = os.path.join(RUNNER, 'gorun-cli')
    if not os.path.exists(exe):
        subprocess.run(['bash', os.path.join(RUNNER, 'build.sh'), 'cli-only'], check=True, stdout=subprocess.DEVNULL)
    return exe


def _runner_sig():
    h = hashlib.sha256()
    for sub in ('', 'sym'):
        for f in sorted(os.listdir(os.path.join(RUNNER, sub))):
            p = os.path.join(RUNNER, sub, f)
            if f.endswith(('.go', '.patch', '.py')):
                h.update(open(p, 'rb').read())
    return h.hexdigest()[:12]


_SIG = None


def _real(src, stdin):
    """go run with the real toolchain. Returns (stdout, stderr, exit code)."""
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, 'main.go'), 'w', encoding='utf-8').write(src)
        open(os.path.join(d, 'go.mod'), 'w').write('module example.com/demo\n\ngo 1.27\n')
        env = dict(os.environ, GOTOOLCHAIN='go' + GO_VERSION, GOFLAGS='-mod=mod', GO111MODULE='on')
        r = subprocess.run(['go', 'run', '.'], cwd=d, input=stdin, capture_output=True, text=True, timeout=180, env=env)
        err = r.stderr.replace(d + '/', '').replace(d, '.')
        # go run adds this line for a non zero exit, keep it as Go prints it
        return r.stdout, err, r.returncode


def _yaegi(src, stdin):
    r = subprocess.run([_cli(), '-trace', '-stdin', stdin], input=src, capture_output=True, text=True, timeout=120)
    if r.returncode:
        return None
    return json.loads(r.stdout)


def _run(src, stdin):
    global _SIG
    if _SIG is None:
        _SIG = _runner_sig()
    os.makedirs(CACHE, exist_ok=True)
    k = hashlib.sha256(f'{GO_VERSION}|{_SIG}|{stdin}|{src}'.encode()).hexdigest()[:24]
    path = os.path.join(CACHE, k + '.json')
    if os.path.exists(path):
        return json.load(open(path))
    out, err, code = _real(src, stdin)
    rec = _yaegi(src, stdin)
    res = {'out': out, 'err': err, 'code': code, 'trace': None, 'why': ''}
    if rec is None:
        res['why'] = 'the browser runner could not run it'
    elif rec.get('compile'):
        res['why'] = 'the browser runner does not support a feature it uses (' + rec['compile']['msg'][:80] + ')'
    else:
        yout = ''.join(p['s'] for p in rec['out'] if not p['e'])
        if yout != out:
            res['why'] = 'the browser runner prints something different for it'
        elif bool(code) != bool(rec.get('error') or rec.get('exit')):
            res['why'] = 'the browser runner ends it differently'
        else:
            res['trace'] = rec['trace']
            res['ycut'] = rec.get('stopped', '')
    json.dump(res, open(path, 'w'))
    return res


def _lines(src):
    return ''.join(f'<span class="ln">{_h.escape(t)}</span>\n' for t in src.split('\n'))


def _notes(notes):
    if not notes:
        return ''
    return '<ol class="pl-notes">' + ''.join(f'<li><b>Line {n}</b> {t}</li>' for n, t in sorted(notes.items())) + '</ol>'


def _save(key, src):
    d = os.path.join(ROOT, 'content', SUBJECT, 'files', STATE['slug'])
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, key)
    if not os.path.exists(p) or open(p, encoding='utf-8').read() != src:
        open(p, 'w', encoding='utf-8').write(src)


def gorun(key, src, notes=None, stdin='', title='', local='', want_error=False):
    src = src.strip('\n') + '\n'
    if key in STATE['keys']:
        raise SystemExit(f'gorun(): key {key} is used twice in {STATE["slug"]}')
    STATE['keys'].add(key)
    if '\t' not in src and re.search(r'^ {4}', src, re.M):
        raise SystemExit(f'gorun({key}): indent Go code with tabs, as gofmt does')
    r = _run(src, stdin)
    if r['code'] and not want_error:
        raise SystemExit(f'gorun({key}) in {STATE["slug"]} failed with real Go:\n{r["err"]}')
    if want_error and not r['code']:
        raise SystemExit(f'gorun({key}) in {STATE["slug"]} should stop with an error but it did not')
    _save(key + '.go', src)
    shown = r['out'] + (r['err'] if r['code'] else '')
    if len(shown) > 4000:
        shown = shown[:4000] + '\n...'
    trace = r['trace']
    if trace and len(trace) > 400:
        trace = trace[:400]
    step = ''
    if trace:
        data = _h.escape(json.dumps({'t': trace, 'o': r['out'] + (r['err'] if r['code'] else ''), 's': stdin}, separators=(',', ':')))
        step = f'<pre class="go-tr" hidden>{data}</pre>'
    else:
        step = f'<p class="go-nostep">Step by step is not shown for this program, because {r["why"] or "it has no recording"}. The output above is from real Go.</p>'
    inp = f'<div class="go-in"><b>Input typed in</b><pre>{_h.escape(stdin)}</pre></div>' if stdin else ''
    loc = (f'<div class="py-local"><b>Run this one on your own computer too.</b> {local} The output shown is from a real run '
           f'with Go {GO_VERSION} when this page was built.</div>') if local else ''
    head = title or f'{key}.go'
    notry = '' if r['trace'] else ' data-no-try="1"'
    return (f'<div class="go-run" data-k="{key}"><div class="pl-h"><span>{_h.escape(head)}</span><small>Go</small></div>'
            f'<pre class="src go-src"{notry}>{_lines(src.rstrip(chr(10)))}</pre>{_notes(notes)}{inp}'
            f'<div class="go-out"><b>Output from <code>go run</code> (Go {GO_VERSION})</b><pre>{_h.escape(shown.rstrip(chr(10))) or "(nothing printed)"}</pre></div>'
            f'{step}{loc}<div class="py-dlrow"><a class="py-dl" href="./files/{STATE["slug"]}/{key}.go" download>Download {key}.go</a>'
            f'<span>Run it with <code>go run {key}.go</code></span></div></div>')


def gofile(key, src, notes=None, title='', lang='go'):
    src = src.strip('\n') + '\n'
    _save(key, src)
    return (f'<div class="go-run go-file"><div class="pl-h"><span>{_h.escape(title or key)}</span><small>{lang}</small></div>'
            f'<pre class="go-src go-plain" data-no-try="1">{_lines(src.rstrip(chr(10)))}</pre>{_notes(notes)}'
            f'<div class="py-dlrow"><a class="py-dl" href="./files/{STATE["slug"]}/{key}" download>Download {key}</a></div></div>')


def _real_module(files, cmd):
    with tempfile.TemporaryDirectory() as d:
        for path, src in files.items():
            full = os.path.join(d, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            open(full, 'w', encoding='utf-8').write(src)
        env = dict(os.environ, GOTOOLCHAIN='go' + GO_VERSION, GOFLAGS='-mod=mod', GO111MODULE='on')
        out = ''
        code = 0
        for c in cmd:
            r = subprocess.run(c, cwd=d, capture_output=True, text=True, timeout=300, env=env)
            out += '$ ' + ' '.join(c) + '\n' + (r.stdout + r.stderr).replace(d + '/', '').replace(d, '.')
            code = r.returncode
            if code:
                break
        return out, code


def gomodule(key, files, cmd=(('go', 'run', '.'),), notes=None, title='', want_error=False):
    files = {k: v.strip('\n') + '\n' for k, v in files.items()}
    for k, v in files.items():
        if k.endswith('.go') and '\t' not in v and re.search(r'^ {4}', v, re.M):
            raise SystemExit(f'gomodule({key}): indent {k} with tabs')
    sig = hashlib.sha256(json.dumps([GO_VERSION, files, cmd], sort_keys=True).encode()).hexdigest()[:24]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, 'm' + sig + '.json')
    if os.path.exists(path):
        out, code = json.load(open(path))
    else:
        out, code = _real_module(files, [list(c) for c in cmd])
        json.dump([out, code], open(path, 'w'))
    if code and not want_error:
        raise SystemExit(f'gomodule({key}) in {STATE["slug"]} failed with real Go:\n{out}')
    if want_error and not code:
        raise SystemExit(f'gomodule({key}) in {STATE["slug"]} should fail but did not')
    notes = notes or {}
    parts = []
    for k, v in files.items():
        _save(key + '__' + k.replace('/', '__'), v)
        lang = 'Go' if k.endswith('.go') else k.rsplit('.', 1)[-1]
        parts.append(f'<div class="go-mf"><div class="pl-h"><span>{_h.escape(k)}</span><small>{_h.escape(lang)}</small></div>'
                     f'<pre class="go-src go-plain" data-no-try="1">{_lines(v.rstrip(chr(10)))}</pre>{_notes(notes.get(k))}</div>')
    tree = '\n'.join(sorted(files))
    return (f'<div class="go-run go-proj" data-k="{key}"><div class="pl-h"><span>{_h.escape(title or key)}</span><small>{len(files)} files</small></div>'
            f'<div class="go-tree"><b>Folder</b><pre>{_h.escape(tree)}</pre></div>{"".join(parts)}'
            f'<div class="go-out"><b>Real run with Go {GO_VERSION}</b><pre>{_h.escape(out.rstrip(chr(10)))}</pre></div></div>')


def sh(lines, title='Terminal'):
    return term(lines, title)


def task(id, lv, title, text, starter, solution, want, hint=''):
    starter = starter.strip('\n') + '\n'
    solution = solution.strip('\n') + '\n'
    r = _run(solution, '')
    if r['code'] or r['out'] != want:
        raise SystemExit(f'task {id} in {STATE["slug"]}: the model solution prints {r["out"]!r}{r["err"]} but the task wants {want!r}')
    s = _run(starter, '')
    if not s['code'] and s['out'] == want:
        raise SystemExit(f'task {id} in {STATE["slug"]}: the starter already prints the answer')
    _save(f'task-{id}.go', starter)
    _save(f'task-{id}-solution.go', solution)
    lvl = {'e': 'Easy', 'm': 'Medium', 'h': 'Hard'}[lv]
    return (f'<div class="go-task"><div class="go-task-h"><span class="go-lv go-lv-{lv}">{lvl}</span><b>Practice: {title}</b></div>'
            f'<div class="go-task-t">{text}</div>'
            f'<div class="go-want"><b>When it works, it prints</b><pre>{_h.escape(want.rstrip(chr(10)))}</pre></div>'
            f'<div class="go-run"><div class="pl-h"><span>Starter code</span><small>Go</small></div><pre class="src go-src">{_lines(starter.rstrip(chr(10)))}</pre></div>'
            + (f'<p class="go-hint"><b>Hint.</b> {hint}</p>' if hint else '') +
            f'<details class="go-sol"><summary>Show a model solution</summary><div class="go-run"><pre class="src go-src">{_lines(solution.rstrip(chr(10)))}</pre></div></details></div>')


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == SUBJECT and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')
