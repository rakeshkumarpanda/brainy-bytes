"""Boxes the RAG and Vector Databases topic files use on top of cvkit, coreaikit, pykit, cykit and gakit.

    see(sid, tid, title, why)   a card that links to a chapter of another subject, or to a chapter of this one
                                (checked against data/catalog.js, see PLANNED)
    pg(title, src, notes, setup='', errors=0)
                                a runnable PostgreSQL plus pgvector example. The build runs it in PGlite with
                                pgvector (tools/rag-build/pgrun.mjs) and stores the real output. In the page the
                                reader can edit it, Run all, Step one statement at a time and Reset (assets/pgvlab.js).
                                setup is hidden SQL that runs first. errors is how many statements may fail on purpose.
    pglab(title, task, starter, solution, setup='', ordered=True, hint='')
                                a checked SQL exercise. The model answer runs at build time and its rows become the
                                expected rows. The starter must not already give them.
    ts(title, src, notes)       a TypeScript program with no imports. The build runs it with Node (type stripping) and
                                shows the real output. The page adds a Try button that opens it in the Code Playground,
                                where it runs line by line.
    setup, lab, stack, api      from gakit (software setup steps, a hands on lab, a table of real tools, a listing that
                                calls a paid API and is never run here)

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes.
"""
import hashlib
import html as _h
import json
import os
import re
import subprocess
import tempfile

from gakit import setup, lab, stack, api  # noqa: F401  (re-exported for the topic files)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(HERE, '.pgcache.json')
_cat = None
_cache = None
# chapters of this subject: links to them are allowed before they are built, and the final full build checks every one
PLANNED = {'rg-' + s for s in (
    'intro keyword embed similar lab knn ivf hnsw quant bench filter pgvector pgindex pgapp pinecone vdbs scale '
    'sparse hybrid rerank query metrics ingest chunk pipeline eval graph fresh perf secure observe project careers').split()}


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'rag' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def _load():
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    return _cache


def _save():
    json.dump(_cache, open(CACHE, 'w', encoding='utf-8'))


def _key(*parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:24]


def run_sql(src, setup_sql=''):
    """Run SQL in PGlite with pgvector. Returns {'out': [...], 'pg': version, 'vec': version}."""
    c = _load()
    k = _key('pg', setup_sql, src)
    if k not in c:
        if not os.path.isdir(os.path.join(HERE, 'node_modules', '@electric-sql', 'pglite-pgvector')):
            raise SystemExit('run "npm ci" (or npm i) in tools/rag-build first: the SQL examples run in PGlite')
        r = subprocess.run(['node', os.path.join(HERE, 'pgrun.mjs')], input=json.dumps([{'setup': setup_sql, 'src': src}]),
                           capture_output=True, text=True, cwd=HERE, timeout=180)
        if r.returncode:
            raise SystemExit(f'pgrun failed:\n{r.stderr[-2000:]}')
        res = json.loads(r.stdout)[0]
        if 'setupError' in res:
            raise SystemExit(f'SQL setup failed: {res["setupError"]}')
        c[k] = res
        _save()
    return c[k]


def _notes(notes):
    nl = ''.join(f'<li><b>Line {n}</b> {t}</li>' for n, t in sorted((notes or {}).items()))
    return f'<ol class="pl-notes">{nl}</ol>' if nl else ''


def _block(title, src, data, notes, lab_html='', buttons=''):
    # The SQL and its recorded output travel as JSON inside a hidden <pre>, which assets/pgvlab.js turns into the
    # editor and the result tables. A <pre> keeps the code out of the prose style check, like every other listing.
    data = dict(data, src=src)
    return (f'<div class="pgv{" pgv-lab" if lab_html else ""}" data-no-try="1">'
            f'<div class="pgv-h"><span>{title}</span><small>PostgreSQL {data.get("pg", "19")} with pgvector, live in your browser</small></div>'
            f'{lab_html}<div class="pgv-edw"></div>'
            f'<div class="pgv-bar">{buttons}<button type="button" class="pgv-run">Run all</button>'
            f'<button type="button" class="pgv-step">Step one statement</button><button type="button" class="pgv-reset">Reset</button>'
            f'<span class="pgv-st" role="status"></span></div>'
            f'<div class="pgv-out"></div>{notes}'
            f'<pre class="pgv-json" hidden>{_h.escape(json.dumps(data, ensure_ascii=False))}</pre></div>')


EXT = 'CREATE EXTENSION IF NOT EXISTS vector;\n'   # every example gets pgvector, so a fresh schema never lacks it


def pg(title, src, notes=None, setup_sql='', errors=0):
    src = src.strip('\n')
    setup_sql = EXT + setup_sql
    res = run_sql(src, setup_sql)
    bad = [r for r in res['out'] if 'err' in r]
    if len(bad) != errors:
        raise SystemExit(f'SQL example "{title}": {len(bad)} statements failed, {errors} expected\n' +
                         '\n'.join(r['sql'][:200] + '\n  ' + r['err'] for r in bad))
    data = {'setup': setup_sql, 'out': res['out'], 'pg': res['pg'], 'vec': res['vec']}
    return _block(title, src, data, _notes(notes))


def pglab(title, task, starter, solution, setup_sql='', ordered=True, hint=''):
    starter, solution = starter.strip('\n'), solution.strip('\n')
    setup_sql = EXT + setup_sql
    want = run_sql(solution, setup_sql)
    if any('err' in r for r in want['out']):
        raise SystemExit(f'SQL lab "{title}": the model answer fails: {[r for r in want["out"] if "err" in r]}')
    last = [r for r in want['out'] if 'cols' in r]
    if not last or not last[-1]['rows']:
        raise SystemExit(f'SQL lab "{title}": the model answer must end with a query that returns rows')
    w = {'cols': last[-1]['cols'], 'rows': last[-1]['rows']}
    got = run_sql(starter, setup_sql)
    gl = [r for r in got['out'] if 'cols' in r]
    if gl and not any('err' in r for r in got['out']) and len(gl[-1]['cols']) == len(w['cols']) and \
            (gl[-1]['rows'] == w['rows'] if ordered else sorted(gl[-1]['rows']) == sorted(w['rows'])):
        raise SystemExit(f'SQL lab "{title}": the starter already gives the expected rows')
    data = {'setup': setup_sql, 'lab': {'want': w, 'ordered': ordered}, 'pg': want['pg'], 'vec': want['vec']}
    hint_html = f'<div class="pgv-hint"><b>Hint</b> {hint}</div>' if hint else ''
    head = f'<div class="pgv-task"><b>Your task</b><div>{task}</div>{hint_html}</div>'
    ans = (f'<div class="pgv-ans" hidden><b>One model answer</b><pre>{_h.escape(solution)}</pre></div>'
           '<div class="pgv-verdict"></div>')
    btns = '<button type="button" class="pgv-check">Check</button><button type="button" class="pgv-show">Show the answer</button>'
    return _block('SQL lab: ' + title, starter, data, ans, head, btns)


def ts(title, src, notes=None):
    src = src.strip('\n')
    if re.search(r'^\s*(import|export)\s', src, re.M) or re.search(r'\benum\s+\w+', src):
        raise SystemExit(f'ts "{title}": no imports, exports or enums, so it runs in Node and in the Code Playground')
    c = _load()
    k = _key('ts', src)
    if k not in c:
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'main.ts')
            open(f, 'w', encoding='utf-8').write(src + '\n')
            r = subprocess.run(['node', '--experimental-strip-types', '--no-warnings', f], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise SystemExit(f'ts "{title}" failed:\n{r.stderr[-1500:]}')
        c[k] = r.stdout.rstrip('\n')
        _save()
    return (f'<div class="pl rg-ts"><div class="pl-h"><span>{title}</span><small>TypeScript</small></div>'
            f'<pre class="src">{_h.escape(src)}</pre>'
            f'<div class="rg-tsout"><b>Output (Node.js, recorded when this page was built)</b><pre>{_h.escape(c[k])}</pre></div>'
            f'{_notes(notes)}</div>')
