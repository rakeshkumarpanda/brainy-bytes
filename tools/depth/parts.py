"""Rewrite the texts of the chapters built from part(id, emoji, title, '''html''') without retyping their boxes.

deepen.py does this for the K.lesson chapters. This tool does it for the Claude, JavaScript, Java, Playwright and
maths builders, where a part is plain HTML. Everything at the top level of a part that is not a plain paragraph or
an h3 is a box: a code block ([[key]] of CODES), a table, a tip, an animation, a list of steps.

    python3 tools/depth/parts.py --show  <topic.py> [--full]     every part with the names of its boxes
    python3 tools/depth/parts.py --write <topic.py> <text.txt>   puts the new texts in
    python3 tools/depth/parts.py --words <page.html> ...         words of visible text per part

The text file has the format of deepen.py, with === part-id at the start of each part. A paragraph that starts with
KEY: is the one sentence to keep. The Summary tab and the cheatsheet show it instead of the first paragraph.
"""
import ast
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deepen import STORY  # noqa: E402

VOID = {'br', 'img', 'hr', 'input', 'source', 'wbr', 'col', 'meta', 'link'}
SHORT = {'tw': 'table', 'jt': 'table', 'cl-put': 'put', 'cl-name': 'name', 'scenario': 'scene'}


def flat(h, src, code):
    """the text of a string, an f-string or a sum of both. Python code in it becomes a mark that holds its number"""
    def mark(e, text):
        f = getattr(e, 'func', e)
        name = getattr(f, 'attr', getattr(f, 'id', None)) or 'code'
        code.append((name, text))
        return f'\u27e6{len(code) - 1}\u27e7'
    if isinstance(h, ast.Constant):
        return h.value
    if isinstance(h, ast.BinOp) and isinstance(h.op, ast.Add):
        return flat(h.left, src, code) + flat(h.right, src, code)
    if isinstance(h, ast.JoinedStr):
        return ''.join(v.value if isinstance(v, ast.Constant) else
                       mark(v.value, f'str({ast.get_source_segment(src, v.value)})' if v.conversion == -1 and not v.format_spec
                            else ast.unparse(ast.JoinedStr([v]))) for v in h.values)
    return mark(h, ast.get_source_segment(src, h))


def literal(h, code):
    """the way back: one long string, or strings and code joined with plus"""
    lit = lambda t: "'''" + t.replace('\\', '\\\\').replace("'''", "\\'\\'\\'") + "'''"  # noqa: E731
    x = re.split('\u27e6(\\d+)\u27e7', '\n' + h + '\n')
    x[::2] = [lit(t) for t in x[::2]]
    x[1::2] = [code[int(k)][1] for k in x[1::2]]
    return ' + '.join(x)


def parts(src):
    lines = src.encode().split(b'\n')
    start = [0]
    for ln in lines:
        start.append(start[-1] + len(ln) + 1)
    out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'part' and len(n.args) >= 4:
            h, code = n.args[3], []
            text = flat(h, src, code)
            out.append({'id': n.args[0].value, 'title': n.args[2].value, 'html': text, 'code': code,
                        'a': start[h.lineno - 1] + h.col_offset, 'b': start[h.end_lineno - 1] + h.end_col_offset})
    return sorted(out, key=lambda p: p['a'])


def pieces(body, code=()):
    """the top level pieces of the HTML: (name or None for prose, text)"""
    i, out = 0, []
    while i < len(body):
        m = re.compile(r'\s+').match(body, i)
        if m:
            i = m.end()
            continue
        m = re.compile(r'\[\[([\w-]+)\]\]').match(body, i)
        if m:
            out.append((m[1], m[0]))
            i = m.end()
            continue
        m = re.compile('\u27e6(\\d+)\u27e7').match(body, i)
        if m:
            out.append((code[int(m[1])][0], m[0]))
            i = m.end()
            continue
        m = re.compile(r'<([a-zA-Z][\w-]*)([^>]*)>').match(body, i)
        if not m:
            j = re.compile('<[a-zA-Z]|\\[\\[|\u27e6').search(body, i + 1)
            j = j.start() if j else len(body)
            out.append((None, body[i:j]))
            i = j
            continue
        tag, end = m[1], m.end()
        if tag not in VOID:
            depth = 1
            for k in re.compile(rf'<(/?){tag}\b[^>]*>').finditer(body, end):
                depth += -1 if k[1] else 1
                if not depth:
                    end = k.end()
                    break
        cls = re.search(r'class="([^"]+)"', m[2])
        cls = cls[1].split()[0] if cls else ''
        name = None if tag in ('p', 'h3', 'h4') and not cls else SHORT.get(cls, cls) or {'ul': 'list', 'ol': 'steps'}.get(tag, tag)
        out.append((name, body[i:end]))
        i = end
    return out


def boxes(body, code=()):
    out, seen = {}, {}
    for name, text in pieces(body, code):
        if name:
            seen[name] = seen.get(name, 0) + 1
            out[name if seen[name] == 1 else f'{name}{seen[name]}'] = text
    return out


def inline(t):
    x = re.split(r'(<[^>]+>|`[^`]+`)', t)
    x[::2] = [re.sub(r'"([^"]*)"', r'&ldquo;\1&rdquo;', y).replace("'", '&rsquo;') for y in x[::2]]
    t = re.sub(r'\*\*([^*\n]+?)\*\*', r'<b>\1</b>', ''.join(x))
    return re.sub(r'`([^`]+)`', lambda m: '<code>' + html.escape(m[1], quote=False) + '</code>', t)


def render(text, have, where):
    used, out, items, dropped = set(), [], [], set()

    def flush():
        if items:
            out.append('<ul>' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>')
            items.clear()

    for block in re.split(r'\n\s*\n', text.strip()):
        block = block.strip()
        if not block:
            continue
        if block.startswith('drop:'):
            dropped |= {x.strip() for x in block[5:].split(',')}
            continue
        if block.startswith('- '):
            items += [inline(' '.join(x.split())) for x in re.split(r'(?m)^- ', block) if x.strip()]
            continue
        flush()
        m = re.fullmatch(r'\[\[([\w-]+)\]\]', block)
        if m:
            if m[1] not in have:
                raise SystemExit(f'{where}: there is no box {m[1]}, only {", ".join(have)}')
            if m[1] in used:
                raise SystemExit(f'{where}: box {m[1]} is placed twice')
            used.add(m[1])
            out.append(have[m[1]])
        elif block.startswith('## '):
            out.append(f'<h3>{inline(block[3:])}</h3>')
            if block.startswith('## A second example'):
                out.append(STORY)
        elif block.startswith('KEY: '):                             # shown in the Summary tab and on the cheatsheet
            out.append(f"<p class=\"key\">{inline(' '.join(block[5:].split()))}</p>")
        else:
            out.append(f"<p>{inline(' '.join(block.split()))}</p>")
    flush()
    left = [n for n in have if n not in used and n not in dropped]
    if left:
        raise SystemExit(f'{where}: not used and not dropped: {", ".join(left)}')
    return '\n'.join(out)


def sections(textfile):
    text = open(textfile, encoding='utf-8').read()
    bad = re.findall(r'.{20}[\u2013\u2014;].{0,20}', re.sub(r'&[#\w]+;|`[^`]*`', '', text))
    if bad:
        raise SystemExit('no dashes and no semicolons in the text: ' + ' | '.join(bad[:5]))
    return {s.partition('\n')[0].strip(): s.partition('\n')[2] for s in re.split(r'(?m)^=== ', text)[1:]}


def write(topic, textfile):
    src = open(topic, encoding='utf-8').read()
    new = sections(textfile)
    all_ = parts(src)
    unknown = set(new) - {p['id'] for p in all_}
    missing = [p['id'] for p in all_ if p['id'] not in new]
    if unknown or missing:
        raise SystemExit(f'{topic}: unknown parts {sorted(unknown)}, parts without a text {missing}')
    raw = src.encode()
    for p in reversed(all_):
        h = render(new[p['id']], boxes(p['html'], p['code']), f"{topic} {p['id']}")
        lit = literal(h, p['code'])
        assert p['code'] or ast.literal_eval(lit).strip() == h.strip()
        raw = raw[:p['a']] + lit.encode() + raw[p['b']:]
    compile(raw, topic, 'exec')
    open(topic, 'wb').write(raw)
    n = sum(len(re.sub(r'(?m)^\[\[.*?\]\]$|^drop:.*$', '', t).split()) for t in new.values())
    print(topic, 'written,', n, 'words')


def words(pages):
    from bs4 import BeautifulSoup
    for f in pages:
        s = BeautifulSoup(open(f, encoding='utf-8').read(), 'html.parser')
        for x in s(['script', 'style', 'pre', 'svg', 'table']):
            x.decompose()
        n = [(sum(len(p.get_text(' ').split()) for p in a.find_all(['p', 'li'])), a.get('id')) for a in s.select('section.jsec')]
        print(f'{sum(k for k, _ in n):6d}  {f}  ' + ' '.join(f'{t}:{k}' for k, t in n))


if __name__ == '__main__':
    cmd, *a = sys.argv[1:] or ['--help']
    if cmd == '--show':
        for p in parts(open(a[0], encoding='utf-8').read()):
            print(f"=== {p['id']} | {p['title']}")
            for n, e in boxes(p['html'], p['code']).items():
                print(f"  [[{n}]]  {e if '--full' in a else ' '.join(e.split())[:150]}")
    elif cmd == '--write':
        write(*a)
    elif cmd == '--words':
        words(a)
    else:
        print(__doc__)
