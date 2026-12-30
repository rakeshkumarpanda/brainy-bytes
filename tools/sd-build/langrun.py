"""Run the programs of langs/<slug>/ in Java, JavaScript, TypeScript, Go and Rust and record what they print.

  /tmp/sd-env/bin/python tools/sd-build/langrun.py <slug> [key ...] [--lang java] [--all]
  /tmp/sd-env/bin/python tools/sd-build/langrun.py --todo [slug ...]          what is still missing
  /tmp/sd-env/bin/python tools/sd-build/langrun.py --show <slug> <key>        the Python program with its output and servers

Only programs that changed since their last run are run (--all runs every one). Results go to langs/<slug>/out.json.
A program made with K.code must print what the Python program prints (langkit.norm() forgives None/null, quotes and
brackets), unless it has a //@varies line. Programs on real servers get the same servers as the Python ones, on the ports
of SD_PG_PORT, SD_REDIS_PORT, SD_HTTP_PORT and SD_KAFKA_PORT. Assignments: the model answer must give every result of the
Python tests. Each program is also tried in the runner that the page uses (play.js), so a Run button never shows for a
program that cannot run in a browser.

The compilers and packages live in $SD_LANGS (default /tmp/sdl), made by langs/_env/setup.sh.
"""
import concurrent.futures as cf
import difflib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
sys.path[:] = [x for x in sys.path if os.path.abspath(x or '.') != HERE]    # 'build' must stay the Computer Vision builder
_spec = importlib.util.spec_from_file_location('sdbuild', os.path.join(HERE, 'build.py'))
BUILD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BUILD)      # sets up sys.path for the kits
import langkit as L  # noqa: E402

B = BUILD.B
import sdkit  # noqa: E402
import lldkit  # noqa: E402

ENV = os.environ.get('SD_LANGS', '/tmp/sdl')
CLEAN = {k: v for k, v in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}


def load(slug):
    """the chapter from its topic file, with the outputs of its Python programs"""
    for P in BUILD.PARTS:
        folder = os.path.join(HERE, P['topics'])
        for f in sorted(os.listdir(folder)):
            if f.endswith('.py') and f[3:-3] == slug:
                with tempfile.TemporaryDirectory() as t:
                    os.symlink(os.path.join(folder, f), os.path.join(t, f))
                    B.CFG.clear()
                    B.CFG.update(BUILD.BASE)
                    B.CFG.update(P, topics=t, marker='x', widgets=[])
                    T = B.chapters()[0]
                return T
    raise SystemExit(f'no chapter {slug}')


def pyout(c):
    if c.get('out') is not None:
        return c['out']
    r = subprocess.run([sys.executable, '-I', '-c', c['src']], input=c.get('stdin', ''), capture_output=True, text=True, timeout=120)
    return r.stdout.rstrip('\n')


class Bad(Exception):
    pass


def prepare(lang, src, work, name, fmt=True):
    """write (and compile) one program, -> (command, folder)"""
    if lang == 'java':
        d = tempfile.mkdtemp(dir=work)
        f = os.path.join(d, 'Main.java')
        open(f, 'w', encoding='utf-8').write(src + '\n')
        r = subprocess.run(['javac', '-Xlint:all,-serial,-this-escape,-try,-processing', '-cp', f'{ENV}/java/lib/*', '-d', d, f], env=CLEAN, capture_output=True, text=True)
        if r.returncode or 'warning:' in r.stderr:
            raise Bad('javac says:\n' + r.stderr[-2500:])
        if r'public class Main' not in src and 'public final class Main' not in src:
            raise Bad('the Java program needs "public class Main"')
        return ['java', '-Xlog:disable', '-Xshare:auto', '-cp', f'{d}:{ENV}/java/lib/*', 'Main'], d
    if lang in ('javascript', 'typescript'):
        d = tempfile.mkdtemp(dir=os.path.join(ENV, 'node'), prefix='run-')
        f = os.path.join(d, 'main.' + L.EXT[lang])
        open(f, 'w', encoding='utf-8').write(src + '\n')
        open(os.path.join(d, 'package.json'), 'w').write('{"type": "module"}')
        if lang == 'typescript':
            r = subprocess.run([f'{ENV}/node/node_modules/.bin/tsc', '--noEmit', '--strict', '--target', 'es2024', '--lib', 'es2024,dom,dom.iterable,esnext.disposable', '--module', 'nodenext',
                                '--moduleResolution', 'nodenext', '--moduleDetection', 'force', '--erasableSyntaxOnly', '--skipLibCheck', '--types', 'node', f], cwd=d, capture_output=True, text=True)
            if r.returncode:
                raise Bad('tsc says:\n' + r.stdout[-2500:])
        return ['node', '--no-warnings', f], d
    if lang == 'go':
        d = tempfile.mkdtemp(dir=os.path.join(ENV, 'go'), prefix='run')
        f = os.path.join(d, 'main.go')
        open(f, 'w', encoding='utf-8').write(src + '\n')
        r = subprocess.run(['gofmt', '-l', f], capture_output=True, text=True)
        if fmt and (r.stdout.strip() or r.returncode):
            raise Bad('gofmt would change the Go program (indent with tabs, sort the imports). Run: gofmt -w on it.\n' + r.stderr[-800:])
        for cmd in (['go', 'vet', '.'], ['go', 'build', '-o', 'prog', '.']):
            r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, env=dict(CLEAN, GOFLAGS='-mod=mod'))
            if r.returncode:
                raise Bad(' '.join(cmd[:2]) + ' says:\n' + r.stderr[-2500:])
        return [os.path.join(d, 'prog')], d
    raise AssertionError(lang)


def rust_build(jobs):
    """compile all Rust programs together, -> {name: error text or ''}"""
    d = os.path.join(ENV, 'rust', 'src', 'bin')
    os.makedirs(d, exist_ok=True)
    for name, src in jobs.items():
        open(os.path.join(d, name + '.rs'), 'w', encoding='utf-8').write(src + '\n')
    cmd = ['cargo', 'build', '-q', '--keep-going', '--message-format=json']
    for name in jobs:
        cmd += ['--bin', name]
    r = subprocess.run(cmd, cwd=os.path.join(ENV, 'rust'), capture_output=True, text=True, env=CLEAN)
    errs = {n: '' for n in jobs}
    for ln in r.stdout.split('\n'):
        if ln.startswith('{'):
            m = json.loads(ln)
            if m.get('reason') == 'compiler-message' and m['target']['name'] in errs:
                errs[m['target']['name']] += m['message'].get('rendered') or ''
    for n in jobs:
        os.remove(os.path.join(d, n + '.rs'))
        if not errs[n] and not os.path.exists(os.path.join(ENV, 'rust', 'target', 'debug', n)):
            errs[n] = 'cargo says:\n' + r.stderr[-1500:]
    return errs


def play(lang, src):
    """(works with the Run button, works line by line in the playground), found by really trying it"""
    if L.deps(lang, src):
        return None
    if lang == 'rust':
        return {'run': True, 'step': False, 'out': None}
    with tempfile.NamedTemporaryFile('w', suffix='.' + L.EXT[lang], encoding='utf-8') as f:
        f.write(src + '\n')
        f.flush()
        try:
            r = subprocess.run(['node', '--no-warnings', os.path.join(HERE, 'play.js'), f.name, lang], capture_output=True, text=True, timeout=60,
                               env=dict(CLEAN, NODE_PATH=f'{ENV}/node/node_modules'))
            return json.loads(r.stdout)
        except (subprocess.TimeoutExpired, ValueError):
            return None


# ------------------------------------------------------------------------------------------------ assignments
def harness(lang, code, tests):
    """the learner's code plus a main that prints '#0 result' for every test. assets/sdlang.js builds the same program."""
    r = subprocess.run(['node', os.path.join(HERE, 'play.js'), '--harness', lang], input=json.dumps({'code': code, 'tests': tests}), capture_output=True, text=True)
    if r.returncode:
        raise Bad(r.stderr[-1500:])
    return r.stdout


def wants(text, n):
    got = dict(re.findall(r'^#(\d+) (.*)$', text, re.M))
    if len(got) != n:
        raise Bad(f'{len(got)} of {n} tests gave a result:\n{text[-1500:]}')
    return [got[str(i)] for i in range(n)]


# ------------------------------------------------------------------------------------------------ main
def one(slug, T, job, rust_err, work):
    key, lang, raw, kind = job
    if kind == 'assign':
        a = L.parse_assign(raw)
        A = next((x for x in T['assign'] if x['id'] == key), None)
        if not A:
            raise Bad(f'there is no assignment {key} in the topic file')
        if len(a['tests']) != len(A['tests']):
            raise Bad(f'the Python assignment has {len(A["tests"])} tests, this file has {len(a["tests"])}')
        src = harness(lang, a['solution'], a['tests'])
        starter = harness(lang, a['starter'], a['tests'])
        if lang == 'go':
            for part in ('starter', 'solution'):
                r = subprocess.run(['gofmt', '-d'], input='package main\n\n' + a[part] + '\n', capture_output=True, text=True)
                if r.stdout.strip() or r.returncode:
                    raise Bad(f'gofmt would change the {part}:\n{r.stdout[-1200:]}{r.stderr[-800:]}')
    else:
        p = L.parse(raw)
        src = p['src']
    if lang == 'rust':
        name = binname(slug, key, kind)
        if rust_err.get(name):
            raise Bad(rust_err[name][-3000:])
        cmd, d = [os.path.join(ENV, 'rust', 'target', 'debug', name)], tempfile.mkdtemp(dir=work)
    else:
        cmd, d = prepare(lang, src, work, key, kind != 'assign')
    try:
        if kind == 'assign':
            r = subprocess.run(cmd, cwd=d, env=CLEAN, capture_output=True, text=True, timeout=60)
            w = wants(r.stdout, len(a['tests']))
            for i, (g, t) in enumerate(zip(w, A['tests'])):
                if g.startswith('!') or L.norm(g) != L.norm(t['want']):
                    raise Bad(f'test {i + 1} {a["tests"][i]} gives {g}, Python gives {t["want"]!r}')
            if lang != 'rust':      # the starter must compile too, with wrong answers
                cmd2, d2 = prepare(lang, starter, work, key, False)
                shutil.rmtree(d2, ignore_errors=True)
            pl = play(lang, src)
            ok = bool(pl and pl['run'] and (pl['out'] is None or [L.norm(x) for x in wants(pl['out'], len(w))] == [L.norm(x) for x in w]))
            return {'wants': w, 'run': ok}, '' if ok else 'does not run in the browser runner' + (': ' + str(pl.get('why')) if pl else '')
        needs, want = (), None
        if key in T['codes']:
            want = pyout(T['codes'][key])
        elif key in sdkit.META.get(slug, {}):
            _, needs, want = sdkit.META[slug][key]
        elif key in lldkit.FOUR.get(slug, {}):
            want = lldkit.FOUR[slug][key]
        else:
            raise Bad(f'the chapter has no program {key}')
        if needs:
            out = sdkit._execute('python', '', needs, (), (cmd, d))
        else:
            r = subprocess.run(cmd, cwd=d, env=CLEAN, capture_output=True, text=True, timeout=180, input=T['codes'].get(key, {}).get('stdin', ''))
            if r.returncode:
                raise Bad(f'exit {r.returncode}\n{r.stdout[-800:]}\n{r.stderr[-2500:]}')
            out = r.stdout.rstrip('\n')
        same = L.norm(out) == L.norm(want)
        if not same and key not in sdkit.META.get(slug, {}) and not p['varies']:
            diff = '\n'.join(difflib.unified_diff([L.norm(x) for x in want.split('\n')], [L.norm(x) for x in out.split('\n')], 'python', lang, lineterm='', n=0))
            raise Bad('prints something else than Python (add //@varies only for random numbers or timings):\n' + diff[:2500])
        pl = None if needs or key in sdkit.META.get(slug, {}) else play(lang, src)
        res = {'out': out}
        note = ''
        if pl and pl['run'] and (pl['out'] is None or p['varies'] or pl['out'].rstrip('\n') == out):
            res['run'] = True
            res['step'] = bool(pl['step'])
        elif key in T['codes']:
            note = 'no Run button' + (f' ({pl.get("why") or "the browser runner prints something else"})' if pl else ' (needs packages or modules)')
        if needs and not same:
            note = 'output differs from Python, please read it'
        return res, note
    finally:
        shutil.rmtree(d, ignore_errors=True)


def binname(slug, key, kind='prog'):      # a program and an assignment of a chapter may have the same name
    return re.sub(r'\W', '_', f'{slug}_{key}' + ('_as' if kind == 'assign' else '')).lower()


def record(slug, keys, lang=None, everything=False):
    T = load(slug)
    progs, assigns = L.files(slug)
    old = L.results(slug)
    jobs = []
    for (key, lg), path in [*progs.items(), *(((('as:' + k), lg), p) for (k, lg), p in assigns.items())]:
        raw = open(path, encoding='utf-8').read()
        bare = key.removeprefix('as:')
        if (keys and bare not in keys) or (lang and lg != lang):
            continue
        if not everything and not keys and old.get(key, {}).get(lg, {}).get('sha') == L.sha(raw):
            continue
        jobs.append((bare, lg, raw, 'assign' if key.startswith('as:') else 'prog'))
    if not jobs:
        print(f'{slug}: nothing to run')
        return 0
    bad = 0
    work = tempfile.mkdtemp(prefix='sdl-')
    rust = {}
    for key, lg, raw, kind in jobs:
        if lg == 'rust':
            try:
                src = harness(lg, *(L.parse_assign(raw)[k] for k in ('solution', 'tests'))) if kind == 'assign' else L.parse(raw)['src']
                rust[binname(slug, key, kind)] = src
            except Bad:
                pass
    rust_err = rust_build(rust) if rust else {}

    def run(job):
        try:
            return job, *one(slug, T, job, rust_err, work)
        except Bad as e:
            return job, None, str(e)
        except SystemExit as e:
            return job, None, str(e)
        except subprocess.TimeoutExpired as e:
            return job, None, f'still running after {e.timeout} seconds'
    # programs on servers one after another, the others side by side
    served = [j for j in jobs if j[3] == 'prog' and j[0] in sdkit.META.get(slug, {})]
    done = []
    with cf.ThreadPoolExecutor(int(os.environ.get('SD_JOBS', '3'))) as ex:
        fs = [ex.submit(run, j) for j in jobs if j not in served]
        for j in served:
            done.append(run(j))
        done += [f.result() for f in fs]
    now = L.results(slug)
    for (key, lg, raw, kind), res, note in done:
        k = ('as:' if kind == 'assign' else '') + key
        if res is None:
            bad += 1
            print(f'FAIL {slug}/{key} {lg}: {note}\n')
            now.get(k, {}).pop(lg, None)
            continue
        print(f'ok   {slug}/{key} {lg}{"  (" + note + ")" if note else ""}')
        now.setdefault(k, {})[lg] = {'sha': L.sha(raw), **res}
    shutil.rmtree(work, ignore_errors=True)
    f = os.path.join(L.SRC, slug, 'out.json')
    json.dump({k: dict(sorted(v.items())) for k, v in sorted(now.items()) if v}, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'{slug}: {len(done) - bad} recorded, {bad} failed')
    return bad


def browser(slugs):
    """after a change of a browser runner: every recorded program once more in the runner only, the Run button follows the result"""
    bad = n = 0
    for slug in slugs or sorted(d for d in os.listdir(L.SRC) if d.startswith('sd-')):
        T = load(slug)
        progs, assigns = L.files(slug)
        res = L.results(slug)

        def go(key, lang):
            r, a = res[key][lang], key.startswith('as:')
            raw = open((assigns if a else progs)[(key.removeprefix('as:'), lang)], encoding='utf-8').read()
            if a:
                x = L.parse_assign(raw)
                pl = play(lang, harness(lang, x['solution'], x['tests']))
                try:
                    return bool(pl and pl['run'] and [L.norm(y) for y in wants(pl['out'], len(r['wants']))] == [L.norm(y) for y in r['wants']]), pl
                except Bad:
                    return False, pl
            p = L.parse(raw)
            pl = play(lang, p['src'])
            return bool(pl and pl['run'] and (p['varies'] or pl['out'].rstrip('\n') == r['out'])), pl
        jobs = [(k, lg) for k in res for lg in res[k] if lg != 'rust' and (k.startswith('as:') or k in T['codes'])]
        with cf.ThreadPoolExecutor(int(os.environ.get('SD_JOBS', '3'))) as ex:
            for (k, lg), (ok, pl) in zip(jobs, ex.map(lambda j: go(*j), jobs)):
                n += 1
                if ok != bool(res[k][lg].get('run')):
                    print(f'{slug}/{k} {lg}: Run button {"on" if ok else "OFF, " + str(pl and (pl.get("why") or "prints something else"))[:300]}')
                    bad += not ok
                    res[k][lg]['run'] = ok
        json.dump({k: dict(sorted(v.items())) for k, v in sorted(res.items()) if v}, open(os.path.join(L.SRC, slug, 'out.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'{n} programs in the browser runners, {bad} lost their Run button')
    return bad


def need(T):
    """[(name shown, key, languages needed)] of a chapter"""
    slug = T['slug']
    rows = [(k, k, list(L.LANGS)) for k, c in T['codes'].items() if not c.get('fail')]
    rows += [(k + ' (real servers: ' + (', '.join(v[1]) or 'none') + ')', k, list(L.LANGS)) for k, v in sdkit.META.get(slug, {}).items() if v[0] == 'python']
    rows += [(k + ' (four)', k, ['go', 'rust']) for k in lldkit.FOUR.get(slug, {})]
    rows += [('assignment ' + a['id'], 'as:' + a['id'], list(L.LANGS)) for a in T['assign']]
    return rows


def todo(slugs):
    total = left = 0
    for slug in slugs or [f[3:-3] for P in BUILD.PARTS for f in sorted(os.listdir(os.path.join(HERE, P['topics']))) if f.endswith('.py')]:
        T = load(slug)
        progs, assigns = L.files(slug)
        res = L.results(slug)
        miss = []
        for name, key, langs in need(T):
            total += len(langs)
            path = assigns if key.startswith('as:') else progs
            m = [x for x in langs if not ((key.removeprefix('as:'), x) in path and res.get(key, {}).get(x, {}).get('sha') == L.sha(open(path[(key.removeprefix('as:'), x)], encoding='utf-8').read()))]
            left += len(m)
            if m:
                miss.append(f'    {name}: {" ".join(L.EXT[x] for x in m)}')
        print(f'{slug}: {"complete" if not miss else ""}')
        if len(slugs) and miss:
            print('\n'.join(miss))
    print(f'{total - left} of {total} done, {left} to do')


def main():
    a = ARGS[:]
    if a[:1] == ['--todo']:
        return todo(a[1:])
    if a[:1] == ['--show']:
        T = load(a[1])
        for key in a[2:]:
            if key in T['codes']:
                print(f'===== {key} (browser program)\n{T["codes"][key]["src"]}\n----- output\n{pyout(T["codes"][key])}\n')
            elif key in sdkit.META.get(a[1], {}):
                kind, needs, out = sdkit.META[a[1]][key]
                print(f'===== {key} (real servers: {needs})\n{sdkit.REAL[a[1]][key + ".py"]}\n----- output\n{out}\n')
            else:
                x = next((x for x in T['assign'] if x['id'] == key), None)
                print(json.dumps(x, indent=1, ensure_ascii=False) if x else f'no program {key}')
        return 0
    if '--browser' in a:
        return browser([x for x in a if x != '--browser'])
    lang = None
    if '--lang' in a:
        i = a.index('--lang')
        lang = L.BY_EXT.get(a[i + 1], a[i + 1])
        del a[i:i + 2]
    everything = '--all' in a
    a = [x for x in a if x != '--all']
    return record(a[0], a[1:], lang, everything)


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
