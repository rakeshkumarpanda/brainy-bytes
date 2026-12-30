"""One program in the four languages of the DSA subject (Java, JavaScript, Python, TypeScript) for the object oriented
and low level design chapters.

    four(key, title, {'python': src, 'java': src, 'javascript': src, 'typescript': src}, notes={'python': {line: note}})

All four really run when the page is built (Python, java <file>.java, Node), and the build stops when their outputs are not
exactly the same. The page shows them as four tabs with one output below. The Java source needs one public class whose
name is written as 'Main'. TypeScript runs with Node's type stripping, so no enum and no parameter properties.
Results are kept in .runs.json like those of sdkit.real(). Each file can be downloaded from files/<slug>/.
"""
import hashlib
import html as _h
import os
import subprocess
import sys
import tempfile

import sdkit
from pykit import show, STATE

NAMES = {'python': 'Python', 'java': 'Java', 'javascript': 'JavaScript', 'typescript': 'TypeScript'}
# what every four() program prints, for its Go and Rust versions in langs/<slug>/ (see langkit.py): {slug: {key: output}}
FOUR = {}
EXT = {'python': 'py', 'java': 'java', 'javascript': 'js', 'typescript': 'ts'}
RUN = {'python': 'python3 {f}', 'java': 'java {f}', 'javascript': 'node {f}', 'typescript': 'node {f}'}


def _run(lang, src):
    k = f'four:{lang}:' + hashlib.sha256(src.encode()).hexdigest()[:24]
    c = sdkit._load()
    if k not in c or os.environ.get('SD_RERUN'):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'Main.' + EXT[lang])
            open(f, 'w', encoding='utf-8').write(src + '\n')
            cmd = {'python': [sys.executable, '-I', f], 'java': ['java', '-Xlog:disable', f], 'javascript': ['node', f],
                   'typescript': ['node', '--experimental-strip-types', '--no-warnings', f]}[lang]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=d)
        if r.returncode:
            raise SystemExit(f'the {lang} program failed:\n{r.stdout[-800:]}\n{r.stderr[-2500:]}')
        sdkit._save(k, r.stdout.rstrip('\n'))
    return sdkit._load()[k]


def four(key, title, srcs, notes=None):
    slug = STATE['slug']
    if set(srcs) != set(NAMES):
        raise SystemExit(f'four {key}: give all of {sorted(NAMES)}')
    out, tabs, panes = None, '', ''
    folder = os.path.join(sdkit.ROOT, 'content', 'system-design', 'files', slug)
    os.makedirs(folder, exist_ok=True)
    for i, lang in enumerate(NAMES):
        src = srcs[lang].strip('\n')
        got = _run(lang, src)
        if out is not None and got != out:
            raise SystemExit(f'four {key}: {lang} prints something else than Python\n--- python\n{out}\n--- {lang}\n{got}')
        out = got
        n = (notes or {}).get(lang)
        sdkit._check_notes(f'four {key} {lang}', src, n)
        name = f'{key}.{EXT[lang]}'
        mark = '#' if lang == 'python' else '//'
        open(os.path.join(folder, name), 'w', encoding='utf-8').write(
            f'{mark} Program "{key}" in {NAMES[lang]}, from the Brainy Bytes System Design subject.\n\n{src}\n')
        tabs += f'<button type="button" class="ld-t{"" if i else " on"}" data-ld="{lang}">{NAMES[lang]}</button>'
        panes += (f'<div class="ld-p" data-ld="{lang}"{" hidden" if i else ""}>{show(name, src, n, NAMES[lang])}'
                  f'<div class="py-dlrow"><a class="py-dl" href="./files/{slug}/{name}" download>Download this program (.{EXT[lang]})</a>'
                  f'<span>Run it with <code>{RUN[lang].format(f=name)}</code>.</span></div></div>')
    import langkit
    FOUR.setdefault(slug, {})[key] = out
    done = langkit.results(slug).get(key, {})
    for lang in ('go', 'rust'):
        path = langkit.files(slug)[0].get((key, lang))
        if not path or done.get(lang, {}).get('sha') != langkit.sha(open(path, encoding='utf-8').read()):
            continue
        p = langkit.parse(open(path, encoding='utf-8').read())
        name = f'{key}.{langkit.EXT[lang]}'
        inst, run = langkit.howto(lang, name, p['src'])
        open(os.path.join(folder, name), 'w', encoding='utf-8').write(
            f'// Program "{key}" in {langkit.LANGS[lang]}, from the Brainy Bytes System Design subject.\n\n{p["src"]}\n')
        tabs += f'<button type="button" class="ld-t" data-ld="{lang}">{langkit.LANGS[lang]}</button>'
        panes += (f'<div class="ld-p" data-ld="{lang}" hidden>{show(name, p["src"], dict(p["notes"]), langkit.LANGS[lang])}'
                  f'<div class="py-dlrow"><a class="py-dl" href="./files/{slug}/{name}" download>Download this program (.{langkit.EXT[lang]})</a>'
                  f'<span>{inst} {run}</span></div></div>')
    return (f'<div class="ladder sd-four"><div class="ld-h">{title}</div><div class="ld-tabs" role="tablist">{tabs}</div>{panes}</div>'
            f'<div class="sd-out"><b>Output (the programs in all the languages above really ran, and each printed exactly this)</b>'
            f'<pre>{_h.escape(out)}</pre></div>')
