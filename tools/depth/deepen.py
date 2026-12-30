"""Rewrite the lesson texts of a chapter without retyping its code, tables, animations and quizzes.

The chapters of the CV builder family (tools/<x>-build/*-topics/*.py) hold one K.lesson(id, title, f'''...''', kw=[...])
per lesson. This tool takes the new texts from a plain file and puts them into the topic file. The boxes that are
already there (tables, animations, programs, notes) stay in Python and are only named in the text.

    python3 tools/depth/deepen.py --show  <topic.py>              every lesson with the names of its boxes
    python3 tools/depth/deepen.py --write <topic.py> <text.txt>   puts the new texts in
    python3 tools/depth/deepen.py --words <page.html> ...         words of visible text per lesson

The text file:

    === lesson-id | New title (the title is optional)
    ## A subheading

    A paragraph. A blank line ends it. `code` becomes <code>. HTML is allowed.

    [[viz]]                      a box of the old lesson, by its name from --show ([[table]], [[table2]], [[run:tiny]])
    [[= note('...', 'tip')]]     a new box, any Python expression that the topic file can evaluate
    - a list item

    drop: talk, table            boxes that are left out on purpose. Every other box must be used, talk() is always dropped

    === new-id | Title | after old-id | keyword, keyword        a lesson that did not exist before
"""
import html
import re
import sys

START = re.compile(r"^K\.lesson\('([\w-]+)', '((?:[^'\\]|\\.)*)', f'''\n?", re.M)


def lessons(src):
    out = []
    for m in START.finditer(src):
        end = src.index("\n''', kw=", m.end() - 1)
        tail = src.index('\n', end + 2)
        # the keyword list may run over several lines, and a keyword such as '[ ' may itself hold a bracket
        bare = lambda t: re.sub(r"'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"", '', t[t.find('kw='):])
        while bare(src[end:tail]).count('[') != bare(src[end:tail]).count(']'):
            tail = src.index('\n', tail + 1)
        out.append({'id': m[1], 'title': m[2], 'a': m.start(), 'b': tail, 'body': src[m.end():end], 'kw': src[end + 6:tail]})
    return out


def boxes(body):
    """the top level {...} expressions of an f-string body, with a name each"""
    out, i, seen = {}, 0, {}
    while i < len(body):
        if body.startswith('{{', i) or body.startswith('}}', i):
            i += 2
            continue
        if body[i] != '{':
            i += 1
            continue
        j, depth, quote = i, 0, ''
        while True:
            c = body[j]
            if quote:
                if c == '\\':
                    j += 1
                elif body.startswith(quote, j):
                    j += len(quote) - 1
                    quote = ''
            elif c in '\'"':
                quote = c * 3 if body.startswith(c * 3, j) else c
                j += len(quote) - 1
            elif c in '{[(':
                depth += 1
            elif c in '}])':
                depth -= 1
                if not depth:
                    break
            j += 1
        expr = body[i:j + 1]
        fn = re.match(r'\{\s*([\w.]+)', expr)[1]
        name = f"run:{re.search(chr(39) + r'([^' + chr(39) + ']+)', expr)[1]}" if fn == 'run' else fn
        seen[name] = seen.get(name, 0) + 1
        out[name if seen[name] == 1 else f'{name}{seen[name]}'] = expr
        i = j + 1
    return out


STORY = '<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>'


def render(text, have, where):
    used, out, items = set(), [], []

    def flush():
        if items:
            out.append('<ul>' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>')
            items.clear()

    def inline(t):
        parts = re.split(r'(<[^>]+>|`[^`]+`)', t)            # curly quotes, but not inside tags and code
        parts[::2] = [re.sub(r'"([^"]*)"', r'&ldquo;\1&rdquo;', x).replace("'", '&rsquo;') for x in parts[::2]]
        t = ''.join(parts)
        t = re.sub(r'`([^`]+)`', lambda m: '<code>' + html.escape(m[1], quote=False) + '</code>', t)
        return t.replace('\\', '\\\\').replace('{', '{{').replace('}', '}}').replace("'''", "\\'\\'\\'")

    dropped = {'talk'}
    for block in re.split(r'\n\s*\n', text.strip()):
        block = block.strip()
        if not block:
            continue
        if block.startswith('drop:'):
            dropped |= {x.strip() for x in block[5:].split(',')}
            continue
        if re.match(r'- ', block):
            items += [inline(' '.join(x.split())) for x in re.split(r'(?m)^- ', block) if x.strip()]
            continue
        flush()
        m = re.fullmatch(r'\[\[(.*)\]\]', block, re.S)
        if m:
            if m[1].startswith('='):
                out.append('{' + m[1][1:].strip() + '}')
            elif m[1] in have:
                used.add(m[1])
                out.append(have[m[1]])
            else:
                raise SystemExit(f'{where}: there is no box {m[1]}, only {", ".join(have)}')
        elif block.startswith('## '):
            out.append(f'<h3>{inline(block[3:])}</h3>')
            if block.startswith('## A second example'):          # readers must not take the people for real
                out.append(STORY)
        elif re.match(r'<(p|ul|ol|div|h[34]|pre|blockquote)\b', block):
            out.append(inline(block))
        else:
            out.append(f"<p>{inline(' '.join(block.split()))}</p>")
    flush()
    left = [n for n in have if n not in used and n not in dropped and not re.fullmatch(r'talk\d*', n)]
    if left:
        raise SystemExit(f'{where}: not used and not dropped: {", ".join(left)}')
    return '\n'.join(out)


def write(topic, textfile):
    src = open(topic, encoding='utf-8').read()
    text = open(textfile, encoding='utf-8').read()
    bad = re.findall(r'.{20}[\u2013\u2014;].{0,20}', re.sub(r'&[#\w]+;|\[\[=.*?\]\]|`[^`]*`', '', text, flags=re.S))
    if bad:
        raise SystemExit('no dashes and no semicolons in the text: ' + ' | '.join(bad[:5]))
    for part in re.split(r'(?m)^=== ', text)[1:]:
        head, _, body = part.partition('\n')
        lid, *rest = [x.strip() for x in head.split('|')]
        all_ = lessons(src)
        old = next((x for x in all_ if x['id'] == lid), None)
        title = (rest[0].replace("'", "\\'") if rest and rest[0] else old and old['title'])
        if old:
            new = render(body, boxes(old['body']), f'{topic} {lid}')
            src = src[:old['a']] + f"K.lesson('{lid}', '{title}', f'''\n{new}\n''', {old['kw']}" + src[old['b']:]
        else:
            at = next((x for x in all_ if len(rest) > 1 and rest[1] == 'after ' + x['id']), None)
            if not at:
                raise SystemExit(f'{lid} is new, so give it "| Title | after <id> | keywords"')
            kw = [k.strip() for k in rest[2].split(',')]
            src = src[:at['b']] + f"\n\nK.lesson('{lid}', '{title}', f'''\n{render(body, {}, lid)}\n''', kw={kw!r})" + src[at['b']:]
    compile(src, topic, 'exec')
    open(topic, 'w', encoding='utf-8').write(src)
    print(topic, 'written')


def words(pages):
    from bs4 import BeautifulSoup
    for f in pages:
        s = BeautifulSoup(open(f, encoding='utf-8').read(), 'html.parser')
        for x in s(['script', 'style', 'pre', 'svg', 'table']):
            x.decompose()
        n = [(sum(len(p.get_text(' ').split()) for p in a.find_all('p')), a.find('h2').get_text(' ', strip=True)) for a in s.select('.cv-lesson')]
        print(f'{sum(k for k, _ in n):6d}  {f}')
        for k, t in n:
            print(f'   {k:5d}  {t}')


if __name__ == '__main__':
    cmd, *a = sys.argv[1:] or ['--help']
    if cmd == '--show':
        for x in lessons(open(a[0], encoding='utf-8').read()):
            print(f"=== {x['id']} | {x['title']}")
            for n, e in boxes(x['body']).items():
                print(f'  [[{n}]]  {e if "--full" in a else " ".join(e.split())[:150]}')
            if '<p>' in re.sub(r'\{.*?\}', '', x['body'], flags=re.S):
                print('  has paragraphs of its own')
    elif cmd == '--write':
        write(*a)
    elif cmd == '--words':
        words(a)
    else:
        print(__doc__)
