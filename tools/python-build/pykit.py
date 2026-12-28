"""Extra boxes for the Python topic files, on top of tools/cv-build/cvkit.py and tools/ai-build/coreaikit.py.

    chapter(slug)              call first in a topic file. Download links and the LeetCode list belong to this chapter
    run(key)                   a Python example (cvkit code()) with a "Download this program" link under it
    local(key, why)            the same, for a program that needs your own computer (threads, sockets, a web server).
                               The build still runs it with CPython and shows the real output
    server(key, why, needs)    a program that talks to a real PostgreSQL 16 or redis-server. The build runs it on the build
                               machine against fresh servers (services.py), caches the output and shows it. Edit and run
                               is off, because the browser's Python cannot reach a database server
    show(title, src, notes)    a listing that is not run here (a Django project file, a tkinter window, a shell command).
                               notes = {line number: what this line does}
    fill(text, name=box)       lesson text with [[name]] where the box goes. Easier than an f-string, no doubled braces
    lines(src, notes)          a Line by line list under a program that runs. notes = [(text on the line, what it does)]
    spread(K, seed)            shuffles the quiz options, so you can write the right answer first
    term(lines)                a terminal session: commands and what they print
    lc(num, title, slug, level, pattern, hint, solution, tests)
                               one LeetCode problem. The page shows the number, title, link, level, pattern and a hint.
                               The solution goes only into files/<slug>/leetcode.py, which the build runs against tests
    leet()                     the LeetCode table for this chapter with the download card
    files(what)                the download card for this chapter's practice files
    grow(levels)               a short "beginner, intermediate, expert" ladder made of three short paragraphs
    compare(...)               coreaikit.versus with a Python flavoured title

The prose rules of the CV builder apply: no em dashes, en dashes, semicolons or emojis, and no backslashes outside
<pre> and <code>.
"""
import html as _h

import os

from cvkit import code, table, note

STATE = {'slug': None, 'leet': [], 'local': set(), 'gui': {}}
LEVEL = {'e': 'Easy', 'm': 'Medium', 'h': 'Hard'}


def chapter(slug):
    STATE.update(slug=slug, leet=[], local=set(), gui={})


def _dl(key, text='Download this program (.py)'):
    return f'<a class="py-dl" href="./files/{STATE["slug"]}/{key}.py" download>{text}</a>'


def run(key):
    return code(key) + f'<div class="py-dlrow">{_dl(key)}<span>Save it, open it in any editor and run it with <code>python3 {key}.py</code>.</span></div>'


def local(key, why):
    STATE['local'].add(key)
    return (code(key).replace('"></div>', '" data-local="1"></div>', 1) + f'<div class="py-local"><b>Run this one on your own computer.</b> {why} The output above comes from a real run '
            f'with CPython when this page was built.</div><div class="py-dlrow">{_dl(key)}<span>Run it with <code>python3 {key}.py</code>.</span></div>')


NEED = {'pg': 'PostgreSQL 16', 'redis': 'redis-server', 'http': 'uvicorn server'}


def server(key, why='', needs=('pg',)):
    """A program that needs a real database, Redis or a real uvicorn server. needs holds 'pg', 'redis' and 'http'."""
    STATE['local'].add(key)
    what = ' and '.join(NEED[n] for n in needs)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prod-topics', 'src', key + '.py')
    text = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    db = [v for v in ('DATABASE_URL', 'PG_DSN') if v in text] or ['DATABASE_URL']      # the name that this program really reads
    env = ' and '.join({'pg': ' or '.join(f'<code>{v}</code>' for v in db), 'redis': '<code>REDIS_URL</code>', 'http': '<code>APP_PORT</code>'}[n] for n in needs)
    fresh = [w for n, w in (('pg', 'a new empty database'), ('redis', 'an empty Redis'), ('http', 'a free port')) if n in needs]
    box = code(key).replace('"></div>', f'" data-local="1" data-server="{",".join(needs)}"></div>', 1)
    return (box + f'<div class="py-local py-srv"><b>Ran on the build machine with a real {what}.</b> {why} The Python inside this page cannot '
            f'open a connection to a server, so Edit and run is off here. The output above is real: the build gave this program '
            f'{" and ".join(fresh)}, ran it, and saved what it printed. On your own computer it reads {env} and falls back to '
            f'localhost.</div><div class="py-dlrow">{_dl(key)}<span>Start the servers it needs first (see the setup lesson), then run '
            f'<code>python3 {key}.py</code>.</span></div>')


def show(title, src, notes=None, lang='python'):
    lines = src.strip('\n').split('\n')
    notes = notes or {}
    body = ''.join(f'<span class="pl-r"><span class="pl-n">{i}</span><span class="pl-c">{_h.escape(t) or " "}</span></span>'
                   for i, t in enumerate(lines, 1))
    nl = ''.join(f'<li><b>Line {n}</b> {t}</li>' for n, t in sorted(notes.items()))
    nb = f'<ol class="pl-notes">{nl}</ol>' if nl else ''
    return f'<div class="pl"><div class="pl-h"><span>{title}</span><small>{lang}</small></div><pre class="pl-b">{body}</pre>{nb}</div>'


def gui(key, src, notes=None, img='', caption=''):
    """A program that opens a window (tkinter). It cannot run in the page, so the page shows the listing with line
    notes, a real screenshot taken under Xvfb with guishot.py (content/python/img/<slug>/<img>), and a
    download link. pyfiles.py writes <key>.py and checks that it compiles."""
    STATE['gui'][key] = src.strip('\n')
    fig = (f'<figure class="py-shot"><img src="./img/{STATE["slug"]}/{img}" alt="{_h.escape(caption)}" loading="lazy">'
           f'<figcaption>{caption}</figcaption></figure>') if img else ''
    return (show(f'{key}.py', src, notes) + fig + '<div class="py-local"><b>Run this one on your own computer.</b> A window needs a real screen, '
            'so it cannot run inside this page. The picture is a real screenshot of this program, taken with Python 3.14 and Tk 9.0 on Linux. '
            'On Windows and macOS the window looks a little different.</div>'
            f'<div class="py-dlrow">{_dl(key)}<span>Run it with <code>python3 {key}.py</code>. Close the window to end the program.</span></div>')


def gui_files():
    return dict(STATE['gui'])


def fill(text, **parts):
    """Put boxes into lesson text: [[name]] becomes parts['name']. The text is a plain string, so { } need no doubling.
    The build stops when a name has no part or a part is never used."""
    import re
    used = set()

    def put(m):
        used.add(m.group(1))
        return parts[m.group(1)]
    out = re.sub(r'\[\[(\w+)\]\]', put, text)
    if set(parts) - used:
        raise SystemExit(f'{STATE["slug"]}: boxes never placed in the text: {sorted(set(parts) - used)}')
    return out


def lines(src, notes, title='Line by line'):
    """Notes for lines of a program that is shown above. notes = [(text that occurs on the line, what it does), ...].
    The line number is looked up, so it stays right when the program changes. The build stops when a text is missing."""
    rows = src.strip('\n').split('\n')
    out = []
    for want, what in notes:
        n = next((i for i, t in enumerate(rows, 1) if want in t), None)
        if n is None:
            raise SystemExit(f'{STATE["slug"]}: no line of the program has {want!r}')
        out.append(f'<li><b>Line {n}</b> <code>{_h.escape(want)}</code> {what}</li>')
    return f'<div class="pl"><div class="pl-h"><span>{title}</span></div><ol class="pl-notes">{"".join(out)}</ol></div>'


def spread(K, seed):
    """Move the right quiz answers away from the first place. Write every question with the right answer first (a = 0)."""
    import random
    r = random.Random(seed)
    for q in K.quizzes:
        good = q['o'][q['a']]
        r.shuffle(q['o'])
        q['a'] = q['o'].index(good)


def term(lines, title='Terminal'):
    body = '\n'.join(_h.escape(t) for t in lines)
    return f'<div class="pl pl-t"><div class="pl-h"><span>{title}</span><small>shell</small></div><pre class="pl-b">{body}</pre></div>'


def lc(num, title, slug, level, pattern, hint, solution, tests):
    STATE['leet'].append({'num': num, 'title': title, 'slug': slug, 'level': level, 'pattern': pattern, 'hint': hint,
                          'solution': solution.strip('\n') + '\n', 'tests': [{'call': c, 'want': w} for c, w in tests]})


def leet(intro=''):
    rows = [[f'{p["num"]}', f'<a href="https://leetcode.com/problems/{p["slug"]}/" target="_blank" rel="noopener">{p["title"]}</a>',
             f'<span class="lc-{p["level"]}">{LEVEL[p["level"]]}</span>', p['pattern'], p['hint']] for p in STATE['leet']]
    card = (f'<div class="ck-nb"><div class="ck-nb-i">.py</div><div class="ck-nb-t"><b>Solutions to these LeetCode problems</b>'
            f'<span>One simple solution per problem, with the idea, the time and space cost, and tests you can run.</span>'
            f'<small>Try each problem on leetcode.com first. Open the file only when you are stuck. Run it with python3 leetcode.py to see every test pass.</small></div>'
            f'<a class="ck-nb-a" href="./files/{STATE["slug"]}/leetcode.py" download>Download solutions</a></div>')
    return (intro or '<p>These problems use exactly what this chapter teaches. The page gives only a hint. Write your own answer on LeetCode first, then compare with the downloadable solution.</p>') + \
        table(['No.', 'Problem', 'Level', 'Pattern', 'Hint'], rows, 'lc-t') + card


def files(what):
    s = STATE['slug']
    return (f'<div class="ck-nb"><div class="ck-nb-i">.py</div><div class="ck-nb-t"><b>Practice files for this chapter</b>'
            f'<span>{what}</span><small>practice.py has every assignment with its starter code and tests. solutions.py has the model answers. '
            f'Each program of the lessons also has its own download link under it.</small></div>'
            f'<span class="py-dl2"><a class="ck-nb-a" href="./files/{s}/practice.py" download>Download practice.py</a>'
            f'<a class="ck-nb-a alt" href="./files/{s}/solutions.py" download>Download solutions.py</a></span></div>')


def grow(beginner, middle, expert):
    return ('<div class="py-grow">' + ''.join(f'<div class="pg-c pg-{k}"><b>{t}</b><div>{v}</div></div>' for k, t, v in
            (('b', 'Beginner', beginner), ('m', 'Intermediate', middle), ('x', 'Expert', expert))) + '</div>')


def leet_items():
    return list(STATE['leet'])


def local_keys():
    return sorted(STATE['local'])
