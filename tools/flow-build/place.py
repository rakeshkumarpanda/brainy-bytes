"""Place the control flow animations of assets/flowkit.js in the lessons that teach each concept.

    python3 tools/flow-build/place.py

For every page below it writes the widget tags into the page itself and into the topic file of its builder, at the
same spot, so a later rebuild keeps them. Running it again changes nothing: a widget that is already there is skipped.

Each page also gets a script tag for assets/flowkit.js before </body>.

Spots:
  ('end', id)       the end of a lesson: a CV builder lesson (K.lesson('id', ...) / <article id="id">) or a pathskin
                    section (part('id', ...) / <section id="id">)
  ('before', text)  just before a piece of text that is in both the page and the topic file
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INTRO = '<p class="cf-intro">Step through it. The box that runs lights up yellow, the road already taken turns green, and the road not taken fades.</p>'

PAGES = [
    ('content/python/py-conditions.html', 'tools/python-build/core-topics/05-py-conditions.py', 'python', [
        (('end', 'chain'), ['cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested']), (('end', 'match'), ['cf-switch'])]),
    ('content/python/py-loops.html', 'tools/python-build/core-topics/06-py-loops.py', 'python', [
        (('end', 'range'), ['cf-for', 'cf-foreach']), (('end', 'control'), ['cf-break', 'cf-continue']),
        (('end', 'nested'), ['cf-nested-loops']), (('end', 'whileuse'), ['cf-while', 'cf-dowhile', 'cf-infinite'])]),
    ('content/golang/go-control.html', 'tools/go-build/found-topics/04-go-control.py', 'go', [
        (('end', 'if'), ['cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested']), (('end', 'for'), ['cf-for', 'cf-while', 'cf-dowhile', 'cf-infinite']),
        (('end', 'range'), ['cf-foreach', 'cf-nested-loops', 'cf-break', 'cf-continue']), (('end', 'switch'), ['cf-switch'])]),
    ('content/rust/rs-control.html', 'tools/rust-build/found-topics/06-rs-control.py', 'rust', [
        (('end', 'if'), ['cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested']), (('end', 'match'), ['cf-switch']),
        (('end', 'loop'), ['cf-dowhile', 'cf-break', 'cf-infinite']), (('end', 'while'), ['cf-while', 'cf-for', 'cf-foreach', 'cf-nested-loops', 'cf-continue'])]),
    ('content/linux/conditions.html', 'tools/linux-build/script-topics/03-lx-conditions.py', 'bash', [
        (('end', 'if'), ['cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested']), (('end', 'case'), ['cf-switch'])]),
    ('content/linux/loops.html', 'tools/linux-build/script-topics/04-lx-loops.py', 'bash', [
        (('end', 'for'), ['cf-for', 'cf-foreach', 'cf-nested-loops']), (('end', 'while'), ['cf-while', 'cf-dowhile', 'cf-infinite']),
        (('end', 'control'), ['cf-break', 'cf-continue'])]),
    ('content/javascript/js-control-flow.html', 'tools/js-build/topics/03-js-control-flow.py', 'javascript typescript', [
        (('end', 'if-else'), ['cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested']), (('end', 'switch'), ['cf-switch']),
        (('before', '<h3>break, continue and labels</h3>'), ['cf-for', 'cf-while', 'cf-dowhile', 'cf-foreach', 'cf-nested-loops', 'cf-infinite']),
        (('end', 'loops'), ['cf-break', 'cf-continue'])]),
    ('content/java/flow-control.html', None, 'java', [
        (('end', 'if-else'), ['cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested']), (('end', 'switch'), ['cf-switch']),
        (('end', 'while'), ['cf-while', 'cf-infinite']), (('end', 'do-while'), ['cf-dowhile']), (('end', 'for'), ['cf-for', 'cf-nested-loops']),
        (('end', 'for-each'), ['cf-foreach']), (('end', 'break'), ['cf-break']), (('end', 'continue'), ['cf-continue'])]),
    ('content/java/cjs-control-flow.html', None, 'java', [
        (('before', '<div class="c3" data-k="cjc_grade"'), ['cf-if', 'cf-ifelse', 'cf-elif', 'cf-nested', 'cf-switch']),
        (('before', '<div class="c3" data-k="cjc_loops"'), ['cf-while', 'cf-dowhile', 'cf-for', 'cf-foreach', 'cf-nested-loops', 'cf-infinite']),
        (('before', '<div class="c3" data-k="cjc_break"'), ['cf-break', 'cf-continue'])]),
]
# voiceteach.js loads flowkit.js too, but a page that names it itself shows the animations even when a browser
# still holds an older cached voiceteach.js
TAG = '<script src="../../assets/flowkit.js" defer></script>'


def block(keys, lang):
    return '\n' + INTRO + '\n' + '\n'.join(f'<div class="viz" data-viz="pk" data-pk="{k}" data-lang="{lang}"></div>' for k in keys) + '\n'


def spot_html(html, spot):
    kind, val = spot
    if kind == 'before':
        return html.index(val)
    m = re.search(r'<(article|section)\b[^>]*\bid="%s"' % re.escape(val), html)
    if not m:
        raise SystemExit(f'no lesson {val}')
    tag = m.group(1)
    end = html.index(f'</{tag}>', m.end())
    if tag == 'article':                      # a CV lesson ends with its lesson nav
        nav = html.rfind('<nav class="cv-lnav">', m.end(), end)
        if nav != -1:
            end = nav
    return end


def spot_src(src, spot):
    kind, val = spot
    if kind == 'before':
        return src.index(val)
    m = re.search(r"(?:K\.lesson|part)\(\s*'%s'" % re.escape(val), src)
    if not m:
        raise SystemExit(f'no lesson {val} in source')
    a = src.index("'''", m.end())
    return src.index("'''", a + 3)


def main():
    for page, source, lang, spots in PAGES:
        p = ROOT / page
        html = p.read_text(encoding='utf-8')
        src_p = ROOT / source if source else None
        src = src_p.read_text(encoding='utf-8') if src_p else None
        # later spots first, so earlier positions stay right
        for spot, keys in sorted(spots, key=lambda s: -spot_html(html, s[0])):
            todo = [k for k in keys if f'data-pk="{k}"' not in html]
            if not todo:
                continue
            i = spot_html(html, spot)
            html = html[:i] + block(todo, lang) + html[i:]
        if src is not None:
            for spot, keys in sorted(spots, key=lambda s: -spot_src(src, s[0])):
                todo = [k for k in keys if f'data-pk="{k}"' not in src]
                if not todo:
                    continue
                i = spot_src(src, spot)
                src = src[:i] + block(todo, lang) + src[i:]
            src_p.write_text(src, encoding='utf-8')
        if TAG not in html:
            i = html.rindex('</body>')
            html = html[:i] + TAG + '\n' + html[i:]
        p.write_text(html, encoding='utf-8')
        print('placed', page)


if __name__ == '__main__':
    sys.exit(main())
