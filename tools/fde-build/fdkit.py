"""Boxes the Forward Deployed Engineer topic files use on top of cvkit, coreaikit, pykit, cykit and gakit.

    see(sid, tid, title, why)   a card that links to a chapter of another subject, or to a chapter of this one.
                                The (subject, topic) pair is checked against data/catalog.js loaded with Node, so a
                                bare id such as 'networking' must really be a topic of that subject. Chapters of this
                                subject that are not built yet are allowed when they are in PLANNED.
    ts(title, src, notes)       a TypeScript program with no imports. The build runs it with Node (type stripping) and
                                shows the real output. The page adds a Try button that opens it in the Code Playground.
    cfg(title, src, notes, lang)
                                a config file or command listing that is not a program: 'yaml', 'dockerfile', 'hcl',
                                'bash', 'json', 'sql', 'http', 'text'. YAML and JSON are parsed when the page is built,
                                so a broken file stops the build. Shell and Terraform are shown with notes only.
    field(title, rows)          a "what it looks like at a real customer" box: rows are (situation, what an FDE does)
    story(title, when, text, src)
                                a real incident told simply, with its date and a link to the source
    script(who, lines)          a short spoken dialogue (discovery call, demo, hard conversation): lines are
                                (speaker, words). Shown as a chat, read by the voice.
    tmpl(title, text)           a ready to copy template (email, design doc, SOW section, runbook)
    setup, lab, stack, api      from gakit (software setup steps, a hands on lab, a table of real tools, a listing that
                                calls a paid API and is never run here)

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes in prose.
"""
import hashlib
import html as _h
import json
import os
import re
import subprocess
import tempfile

from gakit import setup, lab, stack, api  # noqa: F401  (re-exported for the topic files)
from pykit import show

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(HERE, '.runs.json')
_pairs = None
_cache = None
# chapters of this subject: links to them are allowed before they are built, and the final full build checks every one
PLANNED = {'fd-' + s for s in (
    'role engage onsite stakehold writing discover sysmap usecase decomp scope proto demo sysdesign llmapp ragfield '
    'agentint evals network identity secreview comply dataaccs integrate pipeline containers cloud onprem deliver '
    'observe incident handover feedback reuse career interview capstone pushback models text2sql voice adopt').split()}

_LOADER = r'''
const fs = require('fs'), vm = require('vm');
const w = {};
const ctx = { window: w };
for (const f of ['fdRoleModules', 'fdDiscModules', 'fdBuildModules', 'fdEnvModules', 'fdShipModules', 'fdGrowModules']) ctx[f] = () => [];
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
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
    ok = base in _catalog_pairs().get(sid, set()) or (sid == 'fde' and base in PLANNED)
    if not ok:
        raise SystemExit(f'see(): topic {base} is not a topic of subject {sid} in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def _load():
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    return _cache


def _notes(notes):
    nl = ''.join(f'<li><b>Line {n}</b> {t}</li>' for n, t in sorted((notes or {}).items()))
    return f'<ol class="pl-notes">{nl}</ol>' if nl else ''


def ts(title, src, notes=None):
    src = src.strip('\n')
    if re.search(r'^\s*(import|export)\s', src, re.M) or re.search(r'\benum\s+\w+', src):
        raise SystemExit(f'ts "{title}": no imports, exports or enums, so it runs in Node and in the Code Playground')
    n = len(src.split('\n'))
    for k in (notes or {}):
        if not 1 <= k <= n:
            raise SystemExit(f'ts "{title}": a note points at line {k}, but the program has {n} lines')
    c = _load()
    k = hashlib.sha256(src.encode()).hexdigest()[:24]
    if k not in c:
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'main.ts')
            open(f, 'w', encoding='utf-8').write(src + '\n')
            r = subprocess.run(['node', '--experimental-strip-types', '--no-warnings', f], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise SystemExit(f'ts "{title}" failed:\n{r.stderr[-1500:]}')
        c[k] = r.stdout.rstrip('\n')
        # another writer may have added runs since this build started, so merge before saving
        disk = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
        disk.update(c)
        json.dump(disk, open(CACHE, 'w', encoding='utf-8'))
    return (f'<div class="pl rg-ts"><div class="pl-h"><span>{title}</span><small>TypeScript</small></div>'
            f'<pre class="src">{_h.escape(src)}</pre>'
            f'<div class="rg-tsout"><b>Output (Node.js, recorded when this page was built)</b><pre>{_h.escape(c[k])}</pre></div>'
            f'{_notes(notes)}</div>')


LANGS = {'yaml': 'YAML', 'dockerfile': 'Dockerfile', 'hcl': 'Terraform (HCL)', 'bash': 'Shell', 'json': 'JSON',
         'sql': 'SQL', 'http': 'HTTP', 'text': 'Text', 'ini': 'Config'}


def cfg(title, src, notes=None, lang='yaml'):
    if lang not in LANGS:
        raise SystemExit(f'cfg "{title}": lang must be one of {sorted(LANGS)}')
    src = src.strip('\n')
    n = len(src.split('\n'))
    for k in (notes or {}):
        if not 1 <= k <= n:
            raise SystemExit(f'cfg "{title}": a note points at line {k}, but the listing has {n} lines')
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


def field(title, rows):
    items = ''.join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in rows)
    return (f'<div class="fd-field"><b>At a real customer: {title}</b><div class="tw"><table><thead><tr><th>What happens</th>'
            f'<th>What a good FDE does</th></tr></thead><tbody>{items}</tbody></table></div></div>')


def story(title, when, text, src):
    if not src.startswith('https://'):
        raise SystemExit(f'story "{title}": give the https link of the source')
    return (f'<div class="fd-story"><div class="fd-sh"><b>{title}</b><small>{when}</small></div><div>{text}</div>'
            f'<a href="{_h.escape(src)}" target="_blank" rel="noopener">Read the source</a></div>')


def script(who, lines):
    rows = ''.join(f'<div class="fd-line{" fd-me" if i % 2 else ""}"><b>{s}</b><span>{t}</span></div>' for i, (s, t) in enumerate(lines))
    return f'<div class="fd-script"><div class="fd-sh"><b>{who}</b></div>{rows}</div>'


def tmpl(title, text):
    return (f'<div class="fd-tmpl"><div class="fd-sh"><b>Template: {title}</b><small>copy and adapt</small></div>'
            f'<pre>{_h.escape(text.strip(chr(10)))}</pre></div>')
