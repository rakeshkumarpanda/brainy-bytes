"""Writes the Rust downloads of each chapter: files/<slug>/<key>.rs for every example, practice.rs (assignments with
starter code and the test program) and solutions.rs (the same with the model answers). The build runs every
solutions.rs and stops unless every test passes."""
import os
import re
import subprocess
import tempfile


LITERAL = re.compile(r"""^(?:\s|Ok|Err|Some|None|true|false|-?\d+(?:\.\d+)?|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)'|[()\[\],])*$""")


def wexpr(w):
    """Debug text of the wanted value. A want made only of literals (numbers, strings, chars, bools, Some, None, Ok,
    Err, lists) is written exactly as its Debug text, so it is compared as text. That avoids type inference trouble
    with bare None, [] or Ok(6). Anything else is evaluated and formatted with {:?}."""
    if LITERAL.match(w.strip()):
        return 'String::from(r#"' + w.strip() + '"#)'
    return f'format!("{{:?}}", {w})'

def header(T, what):
    return (f'// {T["badge"]} {T["title"]}\n// {what}\n'
            '// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)\n')


def practice(T, solved):
    parts = [header(T, 'Model answers for the assignments.' if solved else 'Assignments with starter code. Replace each todo!() and run the file.'),
             '#![allow(unused, dead_code)]\n// Every test prints ok when it passes.\n']
    seen = set()
    for n, a in enumerate(T['assign'], 1):
        code = a['solution'] if solved else a['starter']
        keep = []
        for chunk in code.strip('\n').split('\n\n'):
            if chunk.startswith('fn ') and 'todo!()' not in chunk and chunk in seen:
                code = code.replace(chunk, '', 1)  # a shared helper (like block_on) appears once per file
            elif chunk.startswith('fn ') and 'todo!()' not in chunk:
                seen.add(chunk)
        for line in code.rstrip('\n').split('\n'):
            if re.match(r'use [\w:{}, ]+;$', line):
                if line in seen:
                    continue  # two tasks importing the same thing would clash in one file
                seen.add(line)
            keep.append(line)
        parts.append(f'\n// ===== Task {n}: {a["title"]} =====\n' + '\n'.join(keep) + '\n')
    body = []
    for n, a in enumerate(T['assign'], 1):
        body.append(f'    println!("Task {n}: {a["title"]}");\n    {{')
        for i, t in enumerate(a['tests']):
            body.append(f'        {{ let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{{:?}}", {t["call"]}))); '
                        f'let w = {wexpr(t["want"])}; match g {{ Ok(g) if g == w => println!("  test {i + 1} ok"), '
                        f'Ok(g) => println!("  test {i + 1} FAILED, got {{}} want {{}}", g, w), Err(_) => println!("  test {i + 1} FAILED, it panicked") }} }}')
        body.append('    }')
    parts.append('\nfn main() {\n    std::panic::set_hook(Box::new(|_| {}));\n' + '\n'.join(body) + '\n}\n')
    return ''.join(parts)


def run_file(path):
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(['rustc', '--edition', '2024', '-A', 'warnings', path, '-o', os.path.join(d, 'p')], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'{path} does not compile:\n{r.stderr}')
        r = subprocess.run([os.path.join(d, 'p')], capture_output=True, text=True, timeout=60)
        if 'FAILED' in r.stdout or r.returncode:
            raise SystemExit(f'{path}: a model answer fails:\n{r.stdout}')


def write_all(chs, out_dir):
    n = 0
    for T in chs:
        d = os.path.join(out_dir, T['slug'])
        os.makedirs(d, exist_ok=True)
        for k, c in T['codes'].items():
            if k in ('practice', 'solutions'):
                raise SystemExit(f'{T["slug"]}: code key "{k}" clashes with the {k}.rs download, rename it')
            what = f'Example "{k}" from the lesson.'
            if c.get('fail'):
                what += ' It does NOT compile on purpose: read the error, then fix it.'
            if c.get('deps'):
                what += ' It needs these crates in Cargo.toml: ' + ', '.join(f'{a} = "{b}"' if not b.strip().startswith('{') else f'{a} = {b}' for a, b in c['deps'].items())
            open(os.path.join(d, k + '.rs'), 'w', encoding='utf-8').write(header(T, what) + '\n' + c['src'] + '\n')
            n += 1
        if T['assign']:
            open(os.path.join(d, 'practice.rs'), 'w', encoding='utf-8').write(practice(T, False))
            sp = os.path.join(d, 'solutions.rs')
            open(sp, 'w', encoding='utf-8').write(practice(T, True))
            run_file(sp)
            n += 2
    print(f'downloads: {n} .rs files written to {os.path.relpath(out_dir)}, and every solutions.rs passes')
