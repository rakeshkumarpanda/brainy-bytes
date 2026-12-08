"""Boxes the AI Agents and Agentic Workflows topic files use on top of cvkit, coreaikit, pykit, mlkit, cykit and gakit.

    see(sid, tid, title, why)   a card that links to a chapter of another subject, or a later chapter of this one
                                (checked against data/catalog.js, see PLANNED)
    tsrun(key, src, notes)      a TypeScript program with no imports. It is compiled with tsc --strict and run with
                                Node when the page is built, the real output is shown under it, and the page's Try
                                button opens it in the Code Playground, where it runs line by line. The file is also
                                written to files/<slug>/<key>.ts for download
    sdk(title, src, notes, lang)
                                a listing that uses a real SDK or calls a real model (gakit.api). The browser cannot
                                run it, so it has no Try button, and the page says how to run it at home
    local(title, src, notes)    a listing that uses a real SDK but needs no model or key (an MCP server, a client)
    flow(rows)                  a protocol exchange table: rows are (who sends, message, what it carries)
    setup, lab, stack           from gakit (software setup steps, a hands on lab, a table of real tools)

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
import hashlib
import html as _h
import json
import os
import re
import shutil
import subprocess
import tempfile

from cvkit import table
from pykit import STATE
from gakit import setup, lab, stack, api  # noqa: F401  (re-exported for the topic files)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.path.join(tempfile.gettempdir(), 'agkit-ts-cache')
_cat = None
# chapters of this subject that later sections add: links to them are allowed before they are built, and the final
# full build checks every one of them against the catalog again
PLANNED = {'ag-' + s for s in (
    'intro loop when history lab tools toolloop structured sandbox computer mcp mcpserver mcpclient mcpauth mcpnew skills '
    'context memory plan patterns hitl durable multi orch handoff a2a frameworks eval graders bench observe security cost careers').split()}
USED = set()
TS = {}


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'agents' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    if sid == 'agents':
        USED.add(tid)
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def check_planned():
    cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    missing = [t for t in sorted(USED) if not re.search(r'id: ["\']' + re.escape(t) + r'["\']', cat)]
    if missing:
        raise SystemExit('see() links to chapters that were never built: ' + ', '.join(missing))


def _ts_run(src):
    h = hashlib.sha256(src.encode()).hexdigest()[:20]
    os.makedirs(CACHE, exist_ok=True)
    hit = os.path.join(CACHE, h + '.json')
    if os.path.exists(hit):
        return json.load(open(hit))
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'main.ts')
        open(f, 'w', encoding='utf-8').write(src)
        tsc = shutil.which('tsc')
        r = subprocess.run([tsc, '--strict', '--target', 'es2022', '--module', 'commonjs', '--lib', 'es2022,dom',
                            '--noUnusedLocals', '--outDir', d, f], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise SystemExit('TypeScript example does not compile:\n' + r.stdout + r.stderr)
        n = subprocess.run(['node', os.path.join(d, 'main.js')], capture_output=True, text=True, timeout=60)
        if n.returncode:
            raise SystemExit('TypeScript example failed:\n' + n.stderr)
    out = n.stdout.rstrip('\n')
    json.dump(out, open(hit, 'w'))
    return out


def tsrun(key, src, notes=None):
    src = src.strip('\n') + '\n'
    if re.search(r'^\s*import\s|\brequire\(', src, re.M):
        raise SystemExit(f'tsrun {key}: a runnable TypeScript example must not import anything')
    out = _ts_run(src)
    TS[key] = (STATE['slug'], src)
    notes = notes or {}
    nl = ''.join(f'<li><b>Line {n}</b> {t}</li>' for n, t in sorted(notes.items()))
    lines = src.rstrip('\n').split('\n')
    nums = ''.join(f'<span>{i}</span>' for i in range(1, len(lines) + 1))
    return (f'<div class="pl ag-ts"><div class="pl-h"><span>{key}.ts</span><small>typescript</small></div>'
            f'<div class="ag-tsb"><div class="ag-ln" aria-hidden="true">{nums}</div><pre class="src">{_h.escape(src.rstrip())}</pre></div>'
            + (f'<ol class="pl-notes">{nl}</ol>' if nl else '') + '</div>' +
            f'<div class="ag-out"><b>Output</b> <small>from a real run (tsc --strict, then Node 22) when this page was built</small><pre>{_h.escape(out)}</pre></div>'
            f'<div class="py-dlrow"><a class="py-dl" href="./files/{STATE["slug"]}/{key}.ts" download>Download this program (.ts)</a>'
            '<span>Press <b>Try</b> on the listing to run it line by line in the Code Playground, or run it at home with '
            f'<code>npx tsx {key}.ts</code>.</span></div>')


def write_ts(out_dir, only=None):
    for key, (slug, src) in TS.items():
        if only and slug not in only:
            continue
        d = os.path.join(out_dir, slug)
        os.makedirs(d, exist_ok=True)
        head = ('// From the Brainy Bytes AI Agents and Agentic Workflows subject.\n'
                f'// Run it with: npx tsx {key}.ts   (or compile with tsc and run the .js with node)\n'
                '// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.\n\n')
        open(os.path.join(d, key + '.ts'), 'w', encoding='utf-8').write(head + src)


def sdk(title, src, notes=None, lang='python'):
    return f'<div data-no-try>{api(title, src, notes, lang)}</div>'


def local(title, src, notes=None, lang='python', how='Run this one on your own computer. It needs the SDK installed (see the setup box), and it was tested with the real SDK when this page was written.'):
    """A listing that uses a real SDK but no model and no API key, such as an MCP server. No Try button."""
    from pykit import show
    return f'<div data-no-try>{show(title, src, notes, lang)}<div class="py-local"><b>On your computer.</b> {how}</div></div>'


def flow(rows):
    return table(['Who sends it', 'Message', 'What it carries'], [list(r) for r in rows], 'ag-flow')
