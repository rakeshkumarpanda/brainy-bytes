"""Rewrite the texts of finished chapter pages (section.jsec with plain HTML) that have no topic file per chapter.

Manual Testing, the older Java chapters and similar pages are kept as HTML. The texts live next to their builder
in deep/<page>.txt, in the format of parts.py, and this tool puts them into the page. Running it twice gives the
same page, so a builder can call it at its end.

    python3 tools/depth/pages.py --show  <page.html>               the parts with their boxes, tables and diagrams as text
    python3 tools/depth/pages.py --check <page.html> <text.txt>    boxes placed, one KEY line and a heading in each part
    python3 tools/depth/pages.py --write <page.html> <text.txt>    puts the texts in
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts as P  # noqa: E402

OURS = {'key', 'story-note', 'txt'}      # written by this tool, so they are no boxes of the page
SEC = re.compile(r'(<section class="card reveal jsec[^"]*" id="([\w-]+)"[^>]*>.*?</h2>)(.*?)(</section>)', re.S)


def body(h):
    return ''.join(t for n, t in P.pieces(h) if n not in OURS)


def secs(s):
    return [(m[2], re.sub('<[^>]+>', '', m[1].split('</div>', 1)[-1]).strip(), m) for m in SEC.finditer(s)]


def check(page, textfile):
    t, bad = P.sections(textfile), []
    all_ = secs(open(page, encoding='utf-8').read())
    for i, _, m in all_:
        x = t.get(i)
        if x is None:
            bad.append(f'{i}: no text')
            continue
        want = P.boxes(body(m[3]))
        have = re.findall(r'(?m)^\[\[([\w-]+)\]\]$', x)
        drop = [d.strip() for z in re.findall(r'(?m)^drop:(.*)$', x) for d in z.split(',')]
        for what, l in (('missing', [b for b in want if b not in have + drop]), ('extra', [b for b in have if b not in want]),
                        ('double', [b for b in set(have) if have.count(b) > 1])):
            if l:
                bad.append(f'{i}: {what} {l}')
        # table2 before table would swap their names in the next run
        for b in {re.sub(r'\d+$', '', w) for w in want if re.search(r'\d+$', w) and re.sub(r'\d+$', '', w) in want}:
            if [h for h in have if re.fullmatch(b + r'\d*', h) and h in want] != [w for w in want if re.fullmatch(b + r'\d*', w) and w in have]:
                bad.append(f'{i}: keep the order of the {b} boxes')
        if len(re.findall(r'(?m)^KEY: ', x)) != 1:
            bad.append(f'{i}: needs one KEY line')
        if not re.match(r'\s*(drop:.*\s+)*## ', x):
            bad.append(f'{i}: starts without a heading')
        if '*' in re.sub('`[^`]*`', '', x):
            bad.append(f'{i}: asterisk')
    bad += [f'{i}: no such part' for i in set(t) - {i for i, _, _ in all_}]
    n = sum(len(re.sub(r'(?m)^\[\[.*?\]\]$|^drop:.*$', '', v).split()) for v in t.values())
    print(os.path.basename(textfile), 'FIX ' + ' | '.join(bad) if bad else 'OK', n, 'words')
    return not bad


def write(page, textfile):
    s, t = open(page, encoding='utf-8').read(), P.sections(textfile)
    ids = {i for i, _, _ in secs(s)}
    if ids != set(t):
        raise SystemExit(f'{page}: parts without a text {sorted(ids - set(t))}, unknown parts {sorted(set(t) - ids)}')

    def put(m):
        x = re.sub(r'(?m)^(\[\[[\w-]+\]\])\n(?=\[\[)', r'\1\n\n', t[m[2]])
        # a box that was dropped earlier is gone from the page, so a second run must not ask for it
        # a list that belongs to the page stays a box, only the lists of the text are marked
        box = {k: v.replace('<ul><li>', '<ul ><li>') for k, v in P.boxes(body(m[3])).items()}
        h = P.render(x, box, f'{page} {m[2]}').replace('<ul><li>', '<ul class="txt"><li>').replace('<ul ><li>', '<ul><li>')
        return m[1] + '\n' + h + '\n' + m[4]
    s = SEC.sub(put, s)
    n = sum(len(re.sub('<[^>]+>', ' ', m[3]).split()) for _, _, m in secs(s))
    s = re.sub(r'About \d+ min read', f'About {round(n / 200)} min read', s, count=1)
    open(page, 'w', encoding='utf-8').write(s)
    print(page, 'written,', n, 'words on the page')


def text(h):
    h = re.sub(r'</t[hd]>\s*<t[hd][^>]*>', ' | ', h)
    h = re.sub(r'</(tr|li|h4|p|div)>', '\n', h)
    return re.sub(r'\s*\n\s*', '\n', html.unescape(re.sub('<[^>]+>', '', h))).strip()


def page_data(s):
    i = s.find('const PAGE = ')
    return json.JSONDecoder().raw_decode(s, i + 13)[0] if i > 0 else {}


def show(page):
    s = open(page, encoding='utf-8').read()
    dg = page_data(s).get('dg', {})
    print('########', page, '|', re.sub('<[^>]+>', '', re.search(r'<p class="lead">(.*?)</p>', s, re.S)[1]))
    for i, title, m in secs(s):
        print(f'\n=== {i} | {title}')
        seen = {}
        for n, h in P.pieces(body(m[3])):
            if not n:
                print('  T:', text(h).replace('\n', ' '))
                continue
            seen[n] = seen.get(n, 0) + 1
            print(f'  [[{n if seen[n] == 1 else n + str(seen[n])}]]', text(h).replace('\n', '\n      '), end='')
            k = re.search(r'data-k="([^"]+)"', h) if n == 'viz' else None
            v = re.search(r'data-viz="([^"]+)"', h) if n == 'viz' else None
            if v:
                print(' ', v[1], k[1] if k else '', end='')
            if k and k[1] in dg:
                d = dg[k[1]]
                print(' |', d.get('t'), '|', ' ; '.join(f'{x[0]}={x[5]}' + (f" ({x[6].get('sub', '')}: {x[6].get('i', '')})" if len(x) > 6 else '') for x in d.get('n', [])))
                for st in d.get('st', []):
                    print('        step:', re.sub('<[^>]+>', '', st[1]), end='')
            print()


if __name__ == '__main__':
    cmd, *a = sys.argv[1:] or ['--help']
    if cmd == '--show':
        show(a[0])
    elif cmd == '--check':
        sys.exit(not check(*a))
    elif cmd == '--write':
        write(*a)
    else:
        print(__doc__)
