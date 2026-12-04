"""Boxes the k6 topic files use on top of cvkit, coreaikit, cykit and gakit.

    k6(key, title, src, args='', files=None, fail=False, expect=None, why='', lab=True, cut=None, env=None, exit=None)
        one k6 script. Each line may end with  ## explanation , which is cut off before the script runs and shown as the
        note for that line, so a reader can walk the script line by line. The script runs for real with k6 at build time
        against the Bytes Cafe practice app (practice/cafe.mjs on http://localhost:3333) and the page shows what k6
        printed. Results are saved in runs.json, so a rebuild without changes does not run k6 again.
          args    extra words for  k6 run  (for example '--vus 3 --duration 2s')
          files   {'users.csv': text, ...} files the script opens, shown above it
          fail    True when the run is meant to fail (for example a crossed threshold, exit code 99)
          exit    the exact exit code the run must end with
          expect  text the output must contain, a cheap check that the run did what the lesson says
          lab     True adds a button that opens the script in the in-page practice lab (assets/k6lab.js)
          cut     'summary' shows only the end of test summary, 'log' only the console lines, None shows both
          env     {'NAME': 'value'} environment variables for the run (shown on the page as -e flags)
    term(title, lines, out='')     terminal commands shown on the page, not run (install steps, CI, Docker)
    conf(title, text, lang)        a file such as a YAML pipeline or docker-compose.yml, highlighted, not run
    ostabs(rows)                   install steps per operating system: rows are (os name, html)
    see(sid, tid, title, why)      a card linking to another chapter (checked against data/catalog.js and PLANNED)
    setup, lab, stack              from gakit

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
import hashlib
import html as _h
import json
import os
import re
import socket
import subprocess
import tempfile
import time

from gakit import setup, lab, stack  # noqa: F401  (re-exported for the topic files)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BOX = os.path.join(HERE, 'box')
K6 = os.environ.get('K6_BIN') or os.path.join(BOX, 'bin', 'k6')
CACHE = os.path.join(HERE, 'runs.json')
STAMP = 'k6-2.4.0-cafe-1'
VERSION = 'k6 v2.4.0'
NOTE = re.compile(r'\s+## (.*)$')
BAD = (('—', 'em dash'), ('–', 'en dash'), (';', 'semicolon'))
USED = set()
FILES = {}          # key plus extension (.js or .ts) -> script source, written to content/k6/files by build.py
_cache = None
_server = None
_keys = set()
_cat = None
PLANNED = set()


def cache():
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    return _cache


def save():
    if _cache is not None:
        with open(CACHE, 'w', encoding='utf-8') as f:
            json.dump(dict(sorted(_cache.items())), f, indent=1, ensure_ascii=False)
            f.write('\n')


def _port(p):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(('127.0.0.1', p)) == 0


def cafe():
    """Start Bytes Cafe on port 3333 if it is not running yet."""
    global _server
    if _port(3333):
        return
    _server = subprocess.Popen(['node', os.path.join(HERE, 'practice', 'cafe.mjs'), '3333'], stdout=subprocess.DEVNULL)
    for _ in range(50):
        if _port(3333):
            return
        time.sleep(0.1)
    raise SystemExit('Bytes Cafe did not start on port 3333')


def stop():
    if _server:
        _server.terminate()


def _style(where, s):
    t = re.sub(r'<code>[\s\S]*?</code>|<[^>]+>|&[#\w]+;', ' ', s)
    for ch, label in BAD:
        if ch in t:
            raise SystemExit(f'{where}: {label} in note "{s}"')


def split(src, where):
    code, notes = [], []
    for i, line in enumerate(src.strip('\n').split('\n'), 1):
        m = NOTE.search(line)
        if m:
            _style(where, m.group(1))
            notes.append((i, m.group(1)))
            line = line[:m.start()]
        code.append(line.rstrip())
    return '\n'.join(code), notes


PROGRESS = re.compile(r'^(running \(|\S+\s+(✓|✗)?\s*\[|\s*$)')
LOGO = ('/\\', '/‾‾/', '\\  /', '/ __________', '|_|', '/    \\', '/  \\/', '/          \\', 'Grafana')


def clean(out, cut):
    lines = out.replace('\r', '\n').split('\n')
    keep = []
    for ln in lines:
        s = ln.rstrip()
        if s.lstrip().startswith(LOGO) or re.match(r'^\s*(/|\\|\|)', s) and ('‾' in s or '__' in s or '(‾)' in s):
            continue
        if re.match(r'^running \(', s) or re.match(r'^\S+\s+(✓ |✗ )?\[\s*\d+%', s):
            continue
        keep.append(s)
    txt = '\n'.join(keep)
    txt = re.sub(r'\n{3,}', '\n\n', txt).strip('\n')
    txt = re.sub(r'(file:///|/tmp/)\S*?/(script\.js)', r'\2', txt)
    txt = re.sub(r'/tmp/tmp\w+/', '', txt)
    if cut == 'log':
        txt = '\n'.join(l for l in txt.split('\n') if re.search(r'level=|^time=|^\s*(INFO|WARN|ERRO)', l))
    elif cut == 'summary':
        i = txt.find('█')
        txt = txt[txt.rfind('\n', 0, i) + 1:] if i >= 0 else txt
    return txt


def run(key, code, args, files, env, timeout=180, name='script.js'):
    h = hashlib.sha256(json.dumps([STAMP, code, args, files, env] + ([name] if name != 'script.js' else []), sort_keys=True).encode()).hexdigest()[:16]
    USED.add(key)
    c = cache()
    if key in c and c[key]['h'] == h:
        return c[key]['out'], c[key]['rc']
    cafe()
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
        open(os.path.join(d, name), 'w', encoding='utf-8').write(code + '\n')
        for fname, text in (files or {}).items():
            p = os.path.join(d, fname)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(text.strip('\n') + '\n')
        e = dict(os.environ, K6_NO_USAGE_REPORT='true', NO_COLOR='1')
        e.setdefault('K6_BROWSER_EXECUTABLE_PATH', '/opt/pw-browsers/chromium')
        e.setdefault('K6_BROWSER_ARGS', 'no-sandbox')  # the build container runs as root
        e.update(env or {})
        cmd = [K6, 'run', '--no-color', *(args.split() if args else []), name]
        print(f'  k6 run {key} ...', flush=True)
        r = subprocess.run(cmd, cwd=d, env=e, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout + ('\n' + r.stderr if r.stderr.strip() else '')).strip('\n')
    c[key] = {'h': h, 'out': out, 'rc': r.returncode}
    save()
    return out, r.returncode


def _file_html(path, code, notes, lang='js'):
    lines = ''.join(f'<span class="ln"{" data-n=" + chr(34) + str(i) + chr(34) if any(n == i for n, _ in notes) else ""}>{_h.escape(l) or " "}</span>'
                    for i, l in enumerate(code.split('\n'), 1))
    note_html = ''.join(f'<li data-n="{n}">{t}</li>' for n, t in notes)
    return (f'<div class="se-file" data-lang="{lang}"><div class="se-fname">{_h.escape(path)}</div>'
            f'<pre class="cc-src se-src">{lines}</pre><ol class="se-notes" hidden>{note_html}</ol></div>')


def k6(key, title, src, args='', files=None, fail=False, expect=None, why='', lab=True, cut=None, env=None, exit=None, name='script.js'):
    if key in _keys:
        raise SystemExit(f'example {key} is written twice')
    _keys.add(key)
    code, notes = split(src, f'example {key}')
    if not notes:
        raise SystemExit(f'example {key} has no line notes')
    out, rc = run(key, code, args, files, env, name=name)
    if exit is not None and rc != exit:
        raise SystemExit(f'example {key} should exit {exit} but exited {rc}:\n{out[-3000:]}')
    if exit is None and bool(rc) != bool(fail):
        raise SystemExit(f'example {key} exit code {rc} (fail={fail}):\n{out[-3000:]}')
    if expect and expect not in out:
        raise SystemExit(f'example {key}: the output does not contain {expect!r}:\n{out[-3000:]}')
    shown = clean(out, cut)
    ext = os.path.splitext(name)[1] or '.js'
    FILES[key + ext] = code
    extra = ''.join(_file_html(n, t.strip('\n'), [], 'text') for n, t in (files or {}).items())
    flags = ' '.join(f'-e {k}={v}' for k, v in (env or {}).items() if not k.startswith('K6_'))
    pre = ' '.join(f'{k}={v}' for k, v in (env or {}).items() if k.startswith('K6_'))
    cmd = ' '.join(x for x in [pre, 'k6 run', flags, args, name] if x)
    cap = f'Real {"result" if not rc else "result, exit code " + str(rc)} of <code>{_h.escape(cmd)}</code> against Bytes Cafe ({VERSION})'
    w = f'<div class="se-why">{why}</div>' if why else ''
    labbtn = (f'<button type="button" class="k6-try" data-k="{key}">Try it in the practice lab</button>' if lab else '')
    data = (f'<pre class="k6-src" hidden data-k="{key}" data-args="{_h.escape(args)}">{_h.escape(code)}</pre>' if lab else '')
    dl = f'<a class="k6-dl" href="./files/{key}{ext}" download>Download</a>'
    return (f'<div class="se-tri se-solo k6-ex" data-k="{key}"><div class="cc-bar se-bar"><span class="lbl">{_h.escape(title)}</span>'
            f'<span class="se-lts"><button type="button" class="se-lt on" data-lang="js" disabled>JavaScript</button></span><span class="grow"></span>'
            f'<button type="button" class="se-walk">Explain line by line</button>{labbtn}<button type="button" class="se-copy">Copy</button>{dl}</div>{w}'
            f'<div class="se-pane" data-lang="js">{extra}{_file_html(name, code, notes)}'
            f'<div class="cc-cap">{cap}</div><pre class="cc-out">{_h.escape(shown) or "(nothing printed)"}</pre></div>{data}</div>')


def term(title, src, out='', cap='What you will see'):
    lines = ''.join(f'<span class="ln">{_h.escape(l) or " "}</span>' for l in src.strip('\n').split('\n'))
    o = f'<div class="cc-cap">{cap}</div><pre class="cc-out">{_h.escape(out.strip(chr(10)))}</pre>' if out else ''
    return f'<div class="cv-code se-shell k6-term"><div class="cc-bar"><span class="lbl">{_h.escape(title)}</span></div><pre class="cc-src">{lines}</pre>{o}</div>'


def conf(title, text, lang='yaml'):
    return (f'<div class="se-snip k6-conf" data-lang="{lang}"><div class="se-fname">{_h.escape(title)}</div>'
            f'<pre class="cc-src se-hl" data-hl="{lang}">{_h.escape(text.strip(chr(10)))}</pre></div>')


def ostabs(rows):
    tabs = ''.join(f'<button type="button" class="k6-os{" on" if i == 0 else ""}" data-i="{i}">{_h.escape(n)}</button>' for i, (n, _) in enumerate(rows))
    panes = ''.join(f'<div class="k6-osp" data-i="{i}"{"" if i == 0 else " hidden"}>{b}</div>' for i, (_, b) in enumerate(rows))
    return f'<div class="k6-ostabs"><div class="k6-osbar" role="tablist">{tabs}</div>{panes}</div>'


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'k6' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def challenge(id, title, task, starter, goals, answer, args='', files=None):
    """A hands on challenge: the practice lab opens with the starter script, and goals are (text, JavaScript test) pairs
    checked against the lab result r, the script text src and the flags typed, args (r.options, r.M metrics, r.results thresholds, r.checks, r.exitCode, r.scen) and the
    script text src. The model answer is shown in a closed box under it."""
    data = json.dumps({'title': title, 'task': task, 'starter': starter.strip(chr(10)) + chr(10), 'args': args, 'files': files or {},
                       'goals': [{'t': t, 'test': x} for t, x in goals]}, ensure_ascii=False)
    return (f'<div class="k6-challenge" data-id="{id}"><b>Challenge: {title}</b><pre class="k6-goal" hidden>{_h.escape(data)}</pre>'
            f'<div class="k6-chost"></div><details class="k6-answer"><summary>Show one possible answer</summary>'
            f'<pre class="cc-src se-hl" data-hl="js">{_h.escape(answer.strip(chr(10)))}</pre></details></div>')


def playground(text='The plain JavaScript in these scripts (variables, functions, arrays, JSON) can be tried in the Code Playground.'):
    return (f'<div class="ml-link ga-see"><div><b>Practise plain JavaScript</b><span>{text}</span></div>'
            f'<a class="ck-nb-a" href="../code-playground/code-playground.html" target="_top">Open the Code Playground</a></div>')
