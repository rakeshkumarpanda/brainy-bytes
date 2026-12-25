"""Build the Rust programming subject (content/rust/) from the topic files in this folder.

Six sections, each a tab on the learning path (see 'parts' of the subject in data/catalog.js):
  Foundations               found-topics/   what Rust is, installing rustup and Cargo, variables, types, functions,
                                            control flow
  Ownership and data        own-topics/     ownership, borrowing and slices, structs, enums and match, collections,
                                            error handling
  Building abstractions     abs-topics/     modules and crates, generics, traits, lifetimes, closures, iterators,
                                            testing, patterns
  Memory and concurrency    sys-topics/     smart pointers, threads, shared state, async with Tokio, unsafe and FFI,
                                            macros
  Real world Rust           apps-topics/    command line tools, files and serde, web APIs, databases, WebAssembly,
                                            the Cargo toolchain
  Axum in production        axum-topics/    an Axum service for real: extractors, state, errors and tower layers, sqlx with
                                            Postgres, auth (more chapters later: testing and shipping). Every example is
                                            a real Cargo project that is compiled, started and sent real requests at build
                                            time (axumkit.py, read AXUM.md)
  Pro level and careers     pro-topics/     performance, idiomatic design, no_std and embedded, what is new,
                                            careers and revision

The pages use the layout, checks and tabs of tools/cv-build/build.py (like tools/aisec-build), with Rust in place of
Python:
  - every example is compiled with rustc (edition 2024) and run when the page is built, and its real output is shown.
    Examples marked fail=True must NOT compile, and the page shows the real compiler error instead.
  - every example without crates is also recorded line by line with GDB (gdbrec.py in this folder). The recording has
    the shape of tools/py-build/pytrace.py, so assets/cv.js replays it in the same "Run line by line" viewer.
  - examples with crates (deps={...}) are built with Cargo in a shared project under the cache folder.
  - assignments are Rust functions. Each test is (Rust expression, expected Rust value), compared by their Debug text.
    The build runs the same test program that assets/rsplay.js sends to the Rust Playground: the model solution must
    pass every test and the starter code must not.
  - in the browser, assets/rsplay.js runs edited code and assignment tests on the official Rust Playground.

Needs rustc and cargo 1.100 or newer (rustup update stable) and GDB with rust-gdb.
  python3 tools/rust-build/build.py [--part found|own|abs|sys|apps|pro] [--fast] [slug ...]
--fast skips the cheatsheet PDFs. The search index:  node tools/search-build/build.js rust
The interview page:  python3 tools/interview-build/build.py rust
"""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ['RUST_BACKTRACE'] = '0'   # panics print the short message a learner sees by default
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'cv-build'))
import build as B  # noqa: E402

for d in ('ai-build', 'python-build', 'ml-build', 'cyber-build', 'genai-build'):
    sys.path.append(os.path.join(TOOLS, d))
sys.path.append(HERE)  # after the import above, so that 'build' still means the Computer Vision builder

SUBJECT = 'rust'
WIDGETS = ['cvviz.js', 'aiwidgets.js', 'mlwidgets.js', 'cywidgets.js', 'cywidgets4.js', 'rsplay.js', 'rswidgets.js']
BASE = {'builder': 'tools/rust-build/build.py', 'css': ['cv.css', 'ai.css', 'python.css', 'ml.css', 'genai.css', 'rust.css'],
        'body': 'cvp aip caip pyp mlp gap rsp', 'widgets': WIDGETS, 'subject': SUBJECT, 'badge': 'RS',
        'name': 'Rust', 'min_calc': 6, 'min_assign': 0, 'lang': 'rs'}
PARTS = [
    {'part': 'found', 'part_name': 'Foundations', 'topics': 'found-topics', 'func': 'rsFoundModules'},
    {'part': 'own', 'part_name': 'Ownership and data', 'topics': 'own-topics', 'func': 'rsOwnModules'},
    {'part': 'abs', 'part_name': 'Building abstractions', 'topics': 'abs-topics', 'func': 'rsAbsModules'},
    {'part': 'sys', 'part_name': 'Memory and concurrency', 'topics': 'sys-topics', 'func': 'rsSysModules'},
    {'part': 'apps', 'part_name': 'Real world Rust', 'topics': 'apps-topics', 'func': 'rsAppsModules'},
    {'part': 'axum', 'part_name': 'Axum in production', 'topics': 'axum-topics', 'func': 'rsAxumModules'},
    {'part': 'pro', 'part_name': 'Pro level and careers', 'topics': 'pro-topics', 'func': 'rsProModules'},
]
COMPACT_MAX = 14
CACHE = os.environ.get('RS_CACHE', os.path.join(tempfile.gettempdir(), 'rust-build-cache'))
GDBREC = os.path.join(HERE, 'gdbrec.py')
STAMP = 2   # bump to rerun every example after changing how examples are run


def version():
    return subprocess.run(['rustc', '--version'], capture_output=True, text=True).stdout.strip()


RUSTC = None


def clean(text, d):
    """Compiler and panic messages without the temporary folder, so pages do not change between builds."""
    text = text.replace(d + '/', '').replace(d, '.')
    text = re.sub(r'/[^\s:]*/registry/src/[^/]+/', '~/.cargo/registry/src/index.crates.io/', text)
    text = re.sub(r'note: run with `RUST_BACKTRACE=1`[^\n]*\n?', 'note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace\n', text)
    return text.rstrip('\n')


def cargo_dir(deps):
    """One Cargo project per set of crates, kept in the cache so crates download and compile only once."""
    key = hashlib.sha1(json.dumps(deps, sort_keys=True).encode()).hexdigest()[:12]
    d = os.path.join(CACHE, 'cargo-' + key)
    if not os.path.exists(os.path.join(d, 'Cargo.toml')):
        os.makedirs(os.path.join(d, 'src'), exist_ok=True)
        lines = ['[package]', 'name = "example"', 'version = "0.1.0"', 'edition = "2024"', '', '[dependencies]']
        for name, spec in deps.items():
            lines.append(f'{name} = {spec}' if spec.strip().startswith('{') else f'{name} = "{spec}"')
        open(os.path.join(d, 'Cargo.toml'), 'w').write('\n'.join(lines) + '\n')
    return d


def compile_run(src, c):
    """Returns (ok to compile, output text, exe path or None, workdir)."""
    d = tempfile.mkdtemp(prefix='rs-')
    if c.get('deps'):
        proj = cargo_dir(c['deps'])
        open(os.path.join(proj, 'src', 'main.rs'), 'w').write(src + '\n')
        r = subprocess.run(['cargo', 'build', '-q'] + (['--offline'] if os.environ.get('RS_OFFLINE') else []),
                           cwd=proj, capture_output=True, text=True, timeout=900)
        if r.returncode:
            return False, clean(r.stderr, proj), None, d
        exe = os.path.join(d, 'main')
        shutil.copy(os.path.join(proj, 'target', 'debug', 'example'), exe)
    else:
        open(os.path.join(d, 'main.rs'), 'w').write(src + '\n')
        flags = c.get('flags', [])
        r = subprocess.run(['rustc', '--edition', '2024', '-g', '-C', 'opt-level=0', *flags, 'main.rs', '-o', 'main'],
                           cwd=d, capture_output=True, text=True, timeout=120)
        if r.returncode:
            return False, clean(r.stderr, d), None, d
        exe = os.path.join(d, 'main')
    return True, '', exe, d


def run_code(key, c):
    global RUSTC
    RUSTC = RUSTC or version()
    if c.get('app') is not None:
        import axumkit
        cf = os.path.join(CACHE, 'run', 'app-' + axumkit.cache_key(c['slug'], key, dict(c, rustc=RUSTC)) + '.json')
        if os.path.exists(cf):
            return tuple(json.load(open(cf)))
        out, rec = axumkit.run_app(c['slug'], key, c)
        os.makedirs(os.path.dirname(cf), exist_ok=True)
        json.dump([out, rec], open(cf, 'w'))
        return out, rec
    h = hashlib.sha1(json.dumps([STAMP, RUSTC, c['src'], c['stdin'], c.get('fail'), c.get('panic'), c.get('deps'),
                                 c.get('trace', True), c.get('flags'), c.get('args')] + (['stderr'] if 'dbg!' in c['src'] or 'eprint' in c['src'] else [])).encode()).hexdigest()
    cf = os.path.join(CACHE, 'run', h + '.json')
    if os.path.exists(cf):
        out, rec = json.load(open(cf))
        return out, rec
    ok, err, exe, d = compile_run(c['src'], c)
    try:
        if c.get('fail'):
            if ok:
                raise SystemExit(f'example {key} is marked fail=True but it compiled')
            if 'error' not in err:
                raise SystemExit(f'example {key}: no compiler error text')
            out, rec = err, {'steps': [], 'tail': '', 'err': None, 'cut': False}
        else:
            if not ok:
                raise SystemExit(f'example {key} does not compile:\n{err}')
            r = subprocess.run([exe, *c.get('args', [])], input=c['stdin'], capture_output=True, text=True, timeout=60, cwd=d)
            if r.returncode and not c.get('panic'):
                raise SystemExit(f'example {key} failed (exit {r.returncode}):\n{r.stdout}\n{r.stderr}')
            if c.get('panic') and not r.returncode:
                raise SystemExit(f'example {key} is marked panic=True but it finished normally')
            out = r.stdout.rstrip('\n')
            if c.get('panic'):
                out = (out + '\n' + clean(r.stderr, d)).strip('\n')
            elif r.stderr.strip():
                out = (out + '\n\n[standard error]\n' + clean(r.stderr, d).rstrip('\n')).strip('\n')
            rec = {'steps': [], 'tail': '', 'err': None, 'cut': False}
            if c.get('trace', True) and not c.get('deps') and not c.get('args'):
                try:
                    rec = record(key, exe, c, d)
                except SystemExit as e:
                    # GDB can crash on some std types (for example Box<dyn Fn> in deep frames). The page then shows
                    # the program and its output without a line by line recording. Mark it trace=False to silence this.
                    print(f'warning: no line by line recording for {key}: {str(e).splitlines()[0]}')
    finally:
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.dirname(cf), exist_ok=True)
    json.dump([out, rec], open(cf, 'w'))
    return out, rec


def record(key, exe, c, d):
    env = dict(os.environ, RS_OUT=os.path.join(d, 'rec-out.txt'), RS_IN=os.path.join(d, 'rec-in.txt'),
               RS_REC=os.path.join(d, 'rec.json'), RS_MAX='600', RS_SRC=c['src'])
    open(env['RS_IN'], 'w').write(c['stdin'])
    r = subprocess.run(['rust-gdb', '-batch', '-nx', '-x', GDBREC, exe], cwd=d, env=env, capture_output=True, text=True, timeout=300)
    if not os.path.exists(env['RS_REC']):
        raise SystemExit(f'recording {key} failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}')
    rec = json.load(open(env['RS_REC']))
    if rec['cut'] and not c.get('long'):
        raise SystemExit(f'the recording of {key} was cut at 600 steps, make the example shorter or pass long=True')
    if not rec['steps']:
        raise SystemExit(f'the recording of {key} has no steps')
    if rec.get('err'):
        rec['err'] = clean(rec['err'], d)
    return rec


# ---------- assignments ----------
LITERAL = re.compile(r"""^(?:\s|Ok|Err|Some|None|true|false|-?\d+(?:\.\d+)?|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)'|[()\[\],])*$""")


def wexpr(w):
    """Debug text of the wanted value. A want made only of literals (numbers, strings, chars, bools, Some, None, Ok,
    Err, lists) is written exactly as its Debug text, so it is compared as text. That avoids type inference trouble
    with bare None, [] or Ok(6). Anything else is evaluated and formatted with {:?}."""
    if LITERAL.match(w.strip()):
        return 'String::from(r#"' + w.strip() + '"#)'
    return f'format!("{{:?}}", {w})'


def harness(code, tests):
    """The test program. assets/rsplay.js builds exactly the same text in the browser (keep the two in step)."""
    body = []
    for i, t in enumerate(tests):
        body.append(f'    {{ let __g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{{:?}}", {t["call"]}))); '
                    f'let __w = {wexpr(t["want"])}; match __g {{ Ok(g) if g == __w => println!("@@T{i} ok"), '
                    f'Ok(g) => println!("@@T{i} got {{}}", g), Err(_) => println!("@@T{i} panic") }} }}')
    return ('#![allow(unused, dead_code, unused_variables, unused_mut, unused_imports)]\n' + code.rstrip('\n') +
            '\n\nfn main() {\n    std::panic::set_hook(Box::new(|_| {}));\n' + '\n'.join(body) + '\n}\n')


def run_tests(code, tests, deps=None):
    src = harness(code, tests)
    ok, err, exe, d = compile_run(src, {'deps': deps} if deps else {})
    try:
        if not ok:
            return 'error', err
        r = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        res = []
        for i in range(len(tests)):
            m = re.search(rf'^@@T{i} (.*)$', r.stdout, re.M)
            res.append(bool(m) and m.group(1) == 'ok')
        return 'ok', res
    finally:
        shutil.rmtree(d, ignore_errors=True)


def check_assign(a):
    st, res = run_tests(a['solution'], a['tests'])
    if st != 'ok' or not all(res):
        raise SystemExit(f'assignment {a["id"]}: the model solution fails its tests: {res}')
    st, res = run_tests(a['starter'], a['tests'])
    if st != 'ok':
        raise SystemExit(f'assignment {a["id"]}: the starter code must compile:\n{res}')
    if all(res):
        raise SystemExit(f'assignment {a["id"]}: the starter code already passes every test')


B.run_code = run_code
B.check_assign = check_assign


def drop_placeholder(fn):
    path = os.path.join(B.ROOT, 'data', 'catalog.js')
    text = open(path, encoding='utf-8').read()
    stub = ('\n/* placeholder until the first chapter of this section is built by tools/rust-build/build.py */\n'
            f'function {fn}() {{ return []; }}\n')
    if stub in text:
        open(path, 'w', encoding='utf-8').write(text.replace(stub, ''))


def main():
    try:
        _main()
    finally:
        if 'axumkit' in sys.modules:
            sys.modules['axumkit'].pg_down()   # only stops a Postgres that the build itself started


def _main():
    v = re.search(r'rustc 1\.(\d+)', version())
    if not v or int(v.group(1)) < 100:
        raise SystemExit(f'{version() or "no rustc"}: the pages need rustc 1.100 or newer, see tools/rust-build/AXUM.md')
    args = sys.argv[1:]
    only, fast = None, False
    if '--fast' in args:
        fast = True
        args.remove('--fast')
    if args[:1] == ['--part']:
        only, args = args[1], args[2:]
    import rsfiles
    every = []
    for P in PARTS:
        folder = os.path.join(HERE, P['topics'])
        if not os.path.isdir(folder) or not [f for f in os.listdir(folder) if f.endswith('.py')]:
            continue
        B.CFG.clear()
        B.CFG.update(BASE)
        B.CFG.update(P, topics=folder, marker='rs-' + P['part'] + '-build')
        if (only and P['part'] != only) or (args and not any(a in ' '.join(os.listdir(folder)) for a in args)):
            chs = B.chapters()
            for T in chs:
                T['part'], T['part_name'] = P['part'], P['part_name']
        else:
            drop_placeholder(P['func'])
            chs = B.build(args)
            rsfiles.write_all([T for T in chs if not args or T['slug'] in args], os.path.join(B.ROOT, 'content', SUBJECT, 'files'))
        every += chs
    pages = sorted(glob.glob(os.path.join(B.ROOT, 'content', SUBJECT, '*.html')))
    if pages:
        subprocess.run([sys.executable, os.path.join(TOOLS, 'md3-build', 'inject.py'), *pages], check=True,
                       stdout=subprocess.DEVNULL)
    if fast or not every:
        return
    import cheatsheet
    cheatsheet.write(every, dict(BASE, compact_max=COMPACT_MAX), B.ROOT)


if __name__ == '__main__':
    main()
