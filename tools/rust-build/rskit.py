"""Boxes the Rust topic files use on top of cvkit, coreaikit, pykit, mlkit, cykit and gakit.

    RKit()                      cvkit.Kit for Rust. RKit.code(key, src, ...) takes Rust source and these options:
                                  fail=True    the example must NOT compile. The page shows the real compiler error
                                  panic=True   the program must stop with a panic. The page shows the panic message
                                  deps={...}   crates, built with Cargo, for example {'serde_json': '1'}
                                  trace=False  no line by line recording (threads and async are not recorded)
                                  long=True    the recording may stop at 600 steps
                                  app={...}    a real Cargo project run as a server with real requests, see
                                               axumkit.py and AXUM.md (the Axum in production part)
    chapter(slug)               call first in a topic file
    run(key)                    an example box with a "Download this program (.rs)" link
    local(key, why)             the same, for a program that needs your own computer (a server, real files, a database)
    show(title, src, notes, lang)
                                a listing that is not run here (Cargo.toml, a shell command), with line notes
    term(lines, title)          a terminal session
    files(what)                 the download card for this chapter's practice.rs and solutions.rs
    see(sid, tid, title, why)   a card that links to another chapter (checked against data/catalog.js, see PLANNED)
    setup, lab, stack           from gakit (setup steps, a hands on lab, a table of real tools)
    ossteps                     from mlkit (one setup task with a panel per operating system)
    talk                        from cykit (the background voice talk of a lesson)

Prose rules of the CV builder apply: no em dashes, en dashes, semicolons, emojis or stray backslashes outside
<code> and <pre>.
"""
import os
import re

from cvkit import Kit, code as _code, table  # noqa: F401
from gakit import setup, lab, stack  # noqa: F401
from mlkit import ossteps  # noqa: F401
from cykit import talk  # noqa: F401
from pykit import show as _show, term  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = {'slug': None, 'local': set()}
_cat = None
PLANNED = {'rs-' + s for s in (
    'intro setup vars types funcs control ownership borrow structs enums collections errors modules generics traits '
    'lifetimes closures iterators testing patterns smart threads sync async unsafe macros cli serde web db wasm cargo '
    'perf design embedded new careers axum-app axum-data axum-auth axum-test axum-ship').split()}


class RKit(Kit):
    def code(self, key, src, stdin='', long=False, fail=False, panic=False, deps=None, trace=True, flags=None, args=None, app=None):
        if key in self.codes:
            raise SystemExit(f'code block {key} is written twice')
        c = {'src': src.strip('\n'), 'stdin': stdin, 'long': long}
        if app is not None:
            # a real Cargo project that is compiled, started as a server and sent real requests (axumkit.py)
            c.update(app=app, slug=STATE['slug'], trace=False)
        for k, v in (('fail', fail), ('panic', panic), ('deps', deps), ('flags', flags), ('args', args)):
            if v:
                c[k] = v
        if not trace or threads(src):
            c['trace'] = False
        self.codes[key] = c

    def lesson(self, lid, title, html, *a, **k):
        # strings nested inside an f-string replacement field keep doubled braces, so a table cell written as
        # '<code>{{:?}}</code>' would show both. The lesson text never needs a literal {{, so fold them here.
        return super().lesson(lid, title, html.replace('{{', '{').replace('}}', '}'), *a, **k)

    def quiz(self, lv, q, o, a, hint, why, code=None):
        # an option that is a piece of Rust (it has a semicolon) is shown as code
        o = [f'<code>{x}</code>' if ';' in x and '<code>' not in x else x for x in o]
        super().quiz(lv, q, o, a, hint, why, code)
        if code:
            self.quizzes[-1]['lang'] = 'rs'


def threads(src):
    return bool(re.search(r'thread::spawn|thread::scope|async fn|\.await|tokio', src))


def chapter(slug):
    STATE.update(slug=slug, local=set())


def _dl(key, text='Download this program (.rs)'):
    return f'<a class="py-dl" href="./files/{STATE["slug"]}/{key}.rs" download>{text}</a>'


def run(key):
    return _code(key) + (f'<div class="py-dlrow">{_dl(key)}<span>Save it as <code>main.rs</code>, then run '
                         f'<code>rustc main.rs</code> and <code>./main</code>, or paste it into <code>src/main.rs</code> of a '
                         f'Cargo project and run <code>cargo run</code>.</span></div>')


def local(key, why):
    STATE['local'].add(key)
    return (_code(key).replace('"></div>', '" data-local="1"></div>', 1) + f'<div class="py-local"><b>Run this one on your own computer.</b> {why} '
            f'The output above comes from a real run with rustc when this page was built.</div>'
            f'<div class="py-dlrow">{_dl(key)}<span>Put it in <code>src/main.rs</code> of a Cargo project and run <code>cargo run</code>.</span></div>')


def show(title, src, notes=None, lang='rust'):
    return _show(title, src, notes, lang)


def files(what):
    s = STATE['slug']
    return (f'<div class="ck-nb"><div class="ck-nb-i">.rs</div><div class="ck-nb-t"><b>Practice files for this chapter</b>'
            f'<span>{what}</span><small>practice.rs has every assignment with its starter code and tests. solutions.rs has the model '
            f'answers. Run either one with <code>rustc practice.rs</code> and <code>./practice</code>. Each program of the lessons '
            f'also has its own download link under it.</small></div>'
            f'<span class="py-dl2"><a class="ck-nb-a" href="./files/{s}/practice.rs" download>Download practice.rs</a>'
            f'<a class="ck-nb-a alt" href="./files/{s}/solutions.rs" download>Download solutions.rs</a></span></div>')


def see(sid, tid, title, why):
    global _cat
    if _cat is None:
        _cat = open(os.path.join(ROOT, 'data', 'catalog.js'), encoding='utf-8').read()
    if not re.search(r'id: ["\']' + re.escape(tid) + r'["\']', _cat) and not (sid == 'rust' and tid in PLANNED):
        raise SystemExit(f'see(): topic {tid} of subject {sid} is not in data/catalog.js')
    return (f'<div class="ml-link ga-see"><div><b>{title}</b><span>{why}</span></div>'
            f'<a class="ck-nb-a" href="../../subject.html?s={sid}&amp;t={tid}" target="_top">Open that chapter</a></div>')


def compiler(text):
    """A box that explains how to read a compiler message."""
    return f'<div class="rs-cc"><b>Read the compiler like a teacher</b><div>{text}</div></div>'


def mem(text):
    """A box about what happens in memory."""
    return f'<div class="rs-mem"><b>In memory</b><div>{text}</div></div>'
