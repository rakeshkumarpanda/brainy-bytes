"""Boxes the Zero Trust and Cloud Identity topic files use on top of cvkit, coreaikit, pykit, mlkit, cykit and gakit.

    poly(key, title, py=None, js=None, ts=None, notes=None, expect=None)
                                one example in up to three languages, shown as language tabs. Every language runs for
                                real when the page is built: Python with CPython, JavaScript with Node.js, TypeScript is
                                first checked by tsc in strict mode (browser types only, no Node.js types) and then run
                                by Node.js. The page shows the real output under each tab. All three print the same
                                lines, and the build stops if they do not (unless notes say why). The code only uses
                                what a browser also has (Web Crypto, TextEncoder, btoa), so the reader can press
                                "Try it in the playground" and run it, or step it line by line, in the Code Playground.
                                The files are written to content/zero-trust/files/<chapter>/<key>.py, .js and .ts.
    see(sid, tid, title, why)   a card that links to a chapter of another subject, or a chapter of this one
                                (checked against data/catalog.js, see PLANNED)
    risk(text)                  the one plain paragraph that names what an attack puts at risk
    controls(rows)              defences: rows are (control, what it does, where it lives)
    detect(rows)                what to watch for: rows are (signal, where it shows up, what to do)
    case(name, when, what, lesson)
                                a real incident: what happened (from public reports) and the identity lesson
    std(rows)                   a dated table of standards: rows are (name, number or date, what it covers)
    flow(title, rows)           a numbered message flow: rows are (from, to, what is sent)
    setup, lab, stack           from gakit (software setup steps, a hands on lab, a table of real tools)

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
import hashlib
import html as _h
import json
import os
import re
import subprocess
import sys
import tempfile

from cvkit import table
from gakit import setup, lab, stack  # noqa: F401  (re-exported for the topic files)
import pykit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(HERE, 'runs.json')
STAMP = 'zt-1'
TSC = os.environ.get('ZT_TSC') or '/tmp/claude-0/tsbox/node_modules/.bin/tsc'
LANGS = (('py', 'Python', 'py'), ('js', 'JavaScript', 'js'), ('ts', 'TypeScript', 'ts'))
FILES = {}
_cache = None
_cat = None
PLANNED = {'zt-' + s for s in (
    'intro principles models crypto lab passwords mfa webauthn passkeys sessions proofing oauth authcode tokens jwt oidc '
    'grants oauthsec saml access aws azure gcp workload iga device ztna policy data agents roadmap itdr breaches wallets '
    'careers').split()}


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'zero-trust' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def risk(text):
    return f'<div class="zt-risk"><b>What is at risk</b><div>{text}</div></div>'


def controls(rows):
    return table(['Defence', 'What it does', 'Where it lives'], [list(r) for r in rows], 'zt-ctl')


def detect(rows):
    return table(['Signal', 'Where it shows up', 'What the defender does'], [list(r) for r in rows], 'zt-det')


def std(rows):
    return table(['Standard', 'Number or date', 'What it covers'], [list(r) for r in rows], 'zt-std')


def case(name, when, what, lesson):
    return (f'<div class="zt-case"><div class="zt-case-h"><b>Real incident: {name}</b><span>{when}</span></div>'
            f'<div class="zt-case-b">{what}</div><div class="zt-case-l"><b>The identity lesson</b> {lesson}</div></div>')


def flow(title, rows):
    lis = ''.join(f'<li><span class="zt-fl-w"><b>{a}</b> to <b>{b}</b></span><span class="zt-fl-m">{m}</span></li>' for a, b, m in rows)
    return f'<div class="zt-flow"><div class="zt-flow-h">{title}</div><ol>{lis}</ol></div>'


# ---------- running the three languages ----------
def _load():
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    return _cache


def _save():
    json.dump(_cache, open(CACHE, 'w'), indent=0, sort_keys=True, ensure_ascii=False)


def _run(lang, src):
    with tempfile.TemporaryDirectory() as d:
        if lang == 'py':
            f = os.path.join(d, 'main.py')
            open(f, 'w', encoding='utf-8').write(src + '\n')
            r = subprocess.run([sys.executable, '-I', f], capture_output=True, text=True, timeout=60)
        elif lang == 'js':
            f = os.path.join(d, 'main.mjs')
            open(f, 'w', encoding='utf-8').write(src + '\n')
            r = subprocess.run(['node', f], capture_output=True, text=True, timeout=60)
        else:
            f = os.path.join(d, 'main.ts')
            open(f, 'w', encoding='utf-8').write(src + '\n')
            json.dump({'compilerOptions': {'strict': True, 'noEmit': True, 'target': 'es2022', 'module': 'esnext', 'moduleDetection': 'force',
                                           'lib': ['es2022', 'dom', 'dom.iterable'], 'types': [], 'skipLibCheck': True}, 'files': ['main.ts']},
                      open(os.path.join(d, 'tsconfig.json'), 'w'))
            t = subprocess.run([TSC, '-p', d], capture_output=True, text=True, timeout=120)
            if t.returncode:
                return 1, '', 'tsc: ' + (t.stdout + t.stderr).replace(d + '/', '')
            r = subprocess.run(['node', '--experimental-strip-types', '--no-warnings', f], capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout.rstrip('\n'), r.stderr.replace(d + '/', '')


def _out(key, lang, src):
    c = _load()
    h = hashlib.sha1(json.dumps([STAMP, lang, src]).encode()).hexdigest()
    if h in c:
        return c[h]
    code, out, err = _run(lang, src)
    if code:
        raise SystemExit(f'poly example {key} ({lang}) failed:\n{err}\n{out}')
    c[h] = out
    _save()
    return out


def poly(key, title, py=None, js=None, ts=None, notes=None, same=True):
    slug = pykit.STATE['slug']
    srcs = {k: v.strip('\n') for k, v in (('py', py), ('js', js), ('ts', ts)) if v}
    outs = {k: _out(key, k, v) for k, v in srcs.items()}
    if same and len(set(outs.values())) > 1:
        raise SystemExit(f'poly example {key}: the languages print different output:\n' + json.dumps(outs, indent=1))
    tabs, panes = '', ''
    for i, (k, name, ext) in enumerate(l for l in LANGS if l[0] in srcs):
        FILES.setdefault(slug, {})[f'{key}.{ext}'] = srcs[k] + '\n'
        run_with = {'py': f'python3 {key}.py', 'js': f'node {key}.js', 'ts': f'node --experimental-strip-types {key}.ts (Node.js 22.6 or newer)'}[k]
        made = {'py': 'CPython', 'js': 'Node.js', 'ts': 'Node.js after a strict tsc check'}[k]
        tabs += f'<button type="button" class="zt-pt{" on" if i == 0 else ""}" data-zl="{k}">{name}</button>'
        panes += (f'<div class="zt-pp" data-zl="{k}"{"" if i == 0 else " hidden"}><pre class="code zt-src">{_h.escape(srcs[k])}</pre>'
                  f'<div class="zt-cap">Real output, from {made} when this page was built</div><pre class="zt-out" data-no-try="1">{_h.escape(outs[k])}</pre>'
                  f'<div class="py-dlrow"><a class="py-dl" href="./files/{slug}/{key}.{ext}" download>Download {key}.{ext}</a>'
                  f'<span>Run it with <code>{run_with}</code>, or press Try it in the playground to step through it line by line.</span></div></div>')
    nl = ''.join(f'<li><b>Line {n}</b> {t}</li>' for n, t in sorted((notes or {}).items()))
    nb = f'<ol class="pl-notes">{nl}</ol>' if nl else ''
    return (f'<div class="zt-poly" data-k="{key}"><div class="zt-ph"><b>{title}</b><div class="zt-tabs" role="tablist">{tabs}</div></div>'
            f'{panes}{nb}</div>')


def write_files(base):
    for slug, files in FILES.items():
        d = os.path.join(base, slug)
        os.makedirs(d, exist_ok=True)
        for name, text in files.items():
            open(os.path.join(d, name), 'w', encoding='utf-8').write(text)
