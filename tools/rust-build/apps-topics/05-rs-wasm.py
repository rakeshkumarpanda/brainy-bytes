# Real world Rust 4.5: WebAssembly. Follows the Rust and WebAssembly book (the Game of Life tutorial, linear memory,
# keeping data on the wasm side), the wasm-bindgen guide (#[wasm_bindgen], strings and JsValue, web-sys), the wasm-pack
# docs (wasm-pack build --target web), MDN WebAssembly pages (WebAssembly.instantiate, Memory), and the W3C, which made
# WebAssembly 1.0 a Recommendation on 5 December 2019. Figma wrote in June 2017 that moving to WebAssembly cut its
# load time by 3 times. The wasm build below is made with rustc for wasm32-unknown-unknown and run with Node.js
# when the page is built, so the sizes and output are real.
import os
import subprocess
import tempfile
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack, local

chapter('rs-wasm')
K = RKit()

WASM_SRC = r'''// lib.rs: three functions exported to JavaScript with the C calling convention
#[unsafe(no_mangle)]
pub extern "C" fn add(a: i32, b: i32) -> i32 {
    a + b
}

#[unsafe(no_mangle)]
pub extern "C" fn collatz_steps(mut n: u64) -> u32 {
    let mut steps = 0;
    while n > 1 {
        n = if n % 2 == 0 { n / 2 } else { 3 * n + 1 };
        steps += 1;
    }
    steps
}

#[unsafe(no_mangle)]
pub extern "C" fn sum_primes_below(limit: u32) -> u64 {
    let mut sieve = vec![true; limit as usize];
    let mut total = 0u64;
    for i in 2..limit as usize {
        if sieve[i] {
            total += i as u64;
            let mut j = i * i;
            while j < limit as usize {
                sieve[j] = false;
                j += i;
            }
        }
    }
    total
}
'''

JS_SRC = r'''// run.mjs: load the .wasm file and call the Rust functions from JavaScript
import { readFile } from 'node:fs/promises';
const bytes = await readFile('calc.wasm');
const { instance } = await WebAssembly.instantiate(bytes);
const { add, collatz_steps, sum_primes_below } = instance.exports;
console.log('add(2, 3) =', add(2, 3));
console.log('collatz_steps(27n) =', collatz_steps(27n));
console.log('sum_primes_below(1000000) =', sum_primes_below(1000000));
console.log('wasm file size:', bytes.length, 'bytes');
'''


def wasm_run():
    """Builds lib.rs for wasm32 and runs it with Node, so the lesson shows real output."""
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, 'lib.rs'), 'w').write(WASM_SRC)
        open(os.path.join(d, 'run.mjs'), 'w').write(JS_SRC)
        r = subprocess.run(['rustc', '--edition', '2024', '--target', 'wasm32-unknown-unknown', '--crate-type', 'cdylib',
                            '-C', 'opt-level=s', '-C', 'strip=symbols', '-C', 'panic=abort', 'lib.rs', '-o', 'calc.wasm'],
                           cwd=d, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('wasm build failed (rustup target add wasm32-unknown-unknown):\n' + r.stderr)
        r = subprocess.run(['node', 'run.mjs'], cwd=d, capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise SystemExit('node could not run the wasm:\n' + r.stderr)
        return r.stdout.strip().split('\n')


OUT = wasm_run()
SIZE = next(l for l in OUT if l.startswith('wasm file size')).split(':')[1].split()[0]

K.code('life', r'''
// The heart of the Rust and WebAssembly book's Game of Life, run natively here.
// In the browser the same struct sits in WebAssembly memory and JavaScript only draws it.
#[derive(Clone, PartialEq)]
struct Universe {
    w: usize,
    h: usize,
    cells: Vec<bool>,
}

impl Universe {
    fn live_neighbours(&self, r: usize, c: usize) -> u8 {
        let mut n = 0;
        for dr in [self.h - 1, 0, 1] {
            for dc in [self.w - 1, 0, 1] {
                if dr == 0 && dc == 0 { continue }
                let (rr, cc) = ((r + dr) % self.h, (c + dc) % self.w);   // the edges wrap around
                n += self.cells[rr * self.w + cc] as u8;
            }
        }
        n
    }

    fn tick(&mut self) {
        let mut next = self.cells.clone();
        for r in 0..self.h {
            for c in 0..self.w {
                let alive = self.cells[r * self.w + c];
                next[r * self.w + c] = matches!((alive, self.live_neighbours(r, c)), (true, 2) | (true, 3) | (false, 3));
            }
        }
        self.cells = next;
    }

    fn draw(&self) -> String {
        self.cells.chunks(self.w).map(|row| row.iter().map(|&a| if a { '#' } else { '.' }).collect::<String>()).collect::<Vec<_>>().join("\n")
    }
}

fn main() {
    let mut u = Universe { w: 6, h: 6, cells: vec![false; 36] };
    for (r, c) in [(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)] {   // a glider
        u.cells[r * 6 + c] = true;
    }
    for step in 0..3 {
        println!("generation {step}\n{}\n", u.draw());
        u.tick();
    }
}
''', long=True)

K.lesson('why', 'Rust in the browser', f'''
{talk('Browsers have run JavaScript for decades. Since 2017 every major browser also runs WebAssembly, wasm for short, a compact binary format that runs at close to native speed. Rust can compile to it. That means heavy work like image editing, games, maps, video, or a whole physics engine can run inside a web page, written in Rust, while JavaScript handles the page itself.')}
{scene('Figma', '<p>Figma is a design tool that runs completely in the browser. Its rendering engine was compiled to WebAssembly, and in June 2017 the team wrote that this cut the load time of documents by 3 times. Since then many apps have done the same: Google Earth, AutoCAD on the web, Photoshop on the web, and Rust based tools such as the Ruff playground and parts of 1Password.</p>')}
{versus('JavaScript or WebAssembly', ['', 'JavaScript', 'WebAssembly from Rust'], [
    ['Good for', 'Pages, buttons, the DOM', 'Heavy maths, image and audio work, games'],
    ['Speed', 'Fast after warming up', 'Steady, close to native'],
    ['Can touch the page directly', 'Yes', 'Through JavaScript (web-sys does it for you)'],
    ['Download', 'Text', 'Compact binary'],
], 'WebAssembly 1.0 became a W3C Recommendation on 5 December 2019. It also runs outside browsers, in Node.js, Cloudflare Workers and tools like wasmtime.')}
''', kw=['WebAssembly', 'wasm', 'browser', 'Figma', 'W3C', 'near native speed'])

K.lesson('first', 'Your first wasm module', f'''
{talk('The simplest wasm module needs no extra tools at all. Mark functions no mangle and extern C so JavaScript can find them, and build for the wasm32 target. Below, the same Rust file was really compiled and run with Node.js when this page was built. Numbers cross the boundary directly. A u64 arrives in JavaScript as a BigInt, which is why 27n has an n.')}
{show('lib.rs', WASM_SRC, {2: 'no_mangle keeps the name add so JavaScript can find it.', 3: 'extern "C" uses a calling convention that wasm understands.', 9: 'A u64 becomes a BigInt in JavaScript.', 19: 'Memory for the Vec lives inside the module’s own linear memory.'})}
{show('run.mjs', JS_SRC, {3: 'Read the compiled file.', 4: 'Compile and start it.', 5: 'The Rust functions are now plain JavaScript functions.'}, 'javascript')}
{term(['$ rustup target add wasm32-unknown-unknown', '$ rustc --target wasm32-unknown-unknown --crate-type cdylib -C opt-level=s -C strip=symbols -C panic=abort lib.rs -o calc.wasm', '$ node run.mjs'] + OUT, 'Real output, built when this page was made')}
{note(f'The whole module is only {SIZE} bytes. opt-level=s optimises for size, strip removes debug names, and panic=abort leaves out the unwinding code. Size matters on the web because every byte is downloaded.', 'tip')}
''', kw=['wasm32-unknown-unknown', 'no_mangle', 'extern "C"', 'cdylib', 'WebAssembly.instantiate', 'BigInt', 'size'])

K.lesson('memory', 'Linear memory and strings', f'''
{talk('A wasm module has one big array of bytes called linear memory. Numbers can be passed directly, but a string or an array cannot. JavaScript must copy the bytes into the module’s memory, then pass where they start and how long they are. The result comes back the same way. Copying costs time, so fast apps keep big data, like the Game of Life grid, inside wasm memory and let JavaScript only read it to draw.')}
{viz('rswasm')}
{run('life')}
{mem('In the browser version of Game of Life, the Vec of cells lives in wasm memory. JavaScript asks for a pointer to it once and reads the bytes straight from memory.buffer each frame, so nothing is copied while the animation runs.')}
''', kw=['linear memory', 'pointer', 'length', 'copying', 'Game of Life', 'memory.buffer', 'UTF-8'])

K.lesson('bindgen', 'wasm-bindgen and wasm-pack', f'''
{talk('Copying strings by hand gets tiring. wasm-bindgen writes that glue for you: mark a function with wasm bindgen and it can take and return Strings, structs and even JavaScript objects. wasm-pack builds the module and a small JavaScript package around it, ready for a web page or npm. web-sys gives typed access to browser APIs like the document, canvas and fetch.')}
{show('src/lib.rs with wasm-bindgen', 'use wasm_bindgen::prelude::*;\n\n#[wasm_bindgen]\npub fn greet(name: &str) -> String {\n    format!("Hello, {name}, from Rust!")\n}\n\n#[wasm_bindgen]\npub fn shout(text: &str) -> String {\n    text.to_uppercase()\n}', {3: 'This attribute generates the JavaScript glue.', 4: 'A &amp;str parameter: wasm-bindgen copies the text in for you.', 5: 'The returned String is copied back out as a JavaScript string.'})}
{steps('Build it for a web page', [
    'Install the tool: <code>cargo install wasm-pack</code> (on Windows, macOS and Linux).',
    '<code>cargo new --lib hello-wasm</code>, then in Cargo.toml add <code>[lib]</code> with <code>crate-type = ["cdylib"]</code>.',
    '<code>cargo add wasm-bindgen</code> and write the code above in src/lib.rs.',
    '<code>wasm-pack build --target web</code> makes a pkg folder with the .wasm and a .js wrapper.',
    'In index.html: <code>import init, {{ greet }} from "./pkg/hello_wasm.js"</code>, then <code>await init()</code> and <code>greet("Asha")</code> inside a script of type module.',
    'Serve the folder with any local web server, for example <code>python3 -m http.server</code>, and open it in the browser.'])}
{stack([
    ['wasm-bindgen', 'Glue between Rust and JavaScript types', 'Every browser project'],
    ['wasm-pack', 'Builds and packages for the web and npm', 'Publishing a library'],
    ['web-sys and js-sys', 'Browser and JavaScript APIs from Rust', 'Canvas, DOM, fetch'],
    ['Leptos, Yew, Dioxus', 'Full front end frameworks in Rust', 'Whole web apps in Rust'],
    ['Trunk', 'Build tool and dev server for Rust web apps', 'Yew and Leptos apps'],
])}
{ladder(
    '<p>WebAssembly runs fast binary code in the browser. Rust compiles to it.</p>',
    '<p>Export functions with no_mangle and extern "C", build for wasm32-unknown-unknown, load with WebAssembly.instantiate.</p>',
    '<p>Strings and arrays are copied through linear memory as pointer and length. wasm-bindgen and wasm-pack do it for you.</p>',
    '<p>Keep big data in wasm memory and read it from JavaScript without copying. WASI and the component model run wasm outside browsers with access to files and networks.</p>')}
''', kw=['wasm-bindgen', 'wasm-pack', 'web-sys', 'Leptos', 'Yew', 'Dioxus', 'Trunk', 'WASI'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>WebAssembly</b> runs compiled code in every major browser at near native speed.',
    'Build with <b>--target wasm32-unknown-unknown</b> and <b>crate-type cdylib</b>.',
    'Numbers pass directly. Strings and arrays go through <b>linear memory</b> as pointer and length.',
    '<b>wasm-bindgen</b> writes the glue, <b>wasm-pack</b> packages it.',
    'Keep heavy data inside wasm, let JavaScript draw.'],
    'Real world Rust 4.6: Cargo like a pro.')}
{files('Three tasks: count live neighbours, one Game of Life step, and uppercase text inside a byte buffer like wasm memory.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is WebAssembly?', ['A JavaScript library', 'A compact binary format that browsers run at near native speed', 'A Rust crate', 'A web server'], 1, 'Binary format.', 'Rust compiles to it.')
K.quiz('e', 'Which target builds Rust for the browser?', ['x86_64-unknown-linux-gnu', 'wasm32-unknown-unknown', 'arm-none', 'js32'], 1, 'wasm32.', 'rustup target add it first.')
K.quiz('e', 'Which attribute keeps a function’s name for JavaScript?', ['#[inline]', '#[unsafe(no_mangle)]', '#[test]', '#[derive]'], 1, 'no_mangle.', 'With extern "C".')
K.quiz('m', 'How does a string get into a wasm function?', ['Directly as a value', 'Copied into linear memory, then passed as pointer and length', 'Through a file', 'It cannot'], 1, 'Pointer and length.', 'wasm-bindgen automates it.')
K.quiz('m', 'A Rust u64 arrives in JavaScript as what?', ['A Number', 'A BigInt', 'A String', 'An Array'], 1, 'BigInt.', 'Number cannot hold all 64 bit values exactly.')
K.quiz('m', 'Which tool builds a wasm package for the web or npm?', ['cargo-expand', 'wasm-pack', 'clippy', 'rustfmt'], 1, 'wasm-pack.', 'wasm-pack build --target web.')
K.quiz('m', 'Why does opt-level=s help on the web?', ['Faster compiling', 'It makes the file smaller to download', 'It adds debugging', 'No reason'], 1, 'Size.', 'Every byte is downloaded.')
K.quiz('h', 'Why keep the Game of Life grid in wasm memory?', ['It is required', 'JavaScript can read it directly each frame with no copying', 'It is smaller', 'For security only'], 1, 'No copies.', 'Copying is the slow part.')
K.quiz('h', 'Which crate gives Rust typed access to the DOM and canvas?', ['serde', 'web-sys', 'tokio', 'clap'], 1, 'web-sys.', 'js-sys covers JavaScript built ins.')
K.quiz('h', 'Which of these is a Rust front end framework?', ['axum', 'Leptos', 'sqlx', 'rayon'], 1, 'Leptos.', 'Yew and Dioxus too.')
K.quiz('x', 'When did WebAssembly 1.0 become a W3C Recommendation?', ['2015', 'December 2019', '2022', '2024'], 1, '5 December 2019.', 'All major browsers shipped it in 2017.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'What does add(2, 3) return?', '5', 'Add.', ['2 + 3.', 'Computed inside wasm.', eq('5')], check=5)
K.calc('e', 'How many Collatz steps does 6 take to reach 1?', '8', 'Follow the rule.', ['6, 3, 10, 5, 16, 8, 4, 2, 1.', 'Count the arrows.', eq('8')], check=8)
K.calc('m', 'The text "héllo" is how many UTF-8 bytes? (é takes 2)', '6', 'Count bytes.', ['h, l, l, o are 1 each = 4.', 'é is 2.', eq('6')], check=6)
K.calc('m', 'A 6 × 6 Game of Life grid stored as one bool byte per cell uses how many bytes?', '36', 'Multiply.', ['6 × 6.', 'One byte each.', eq('36')], check=36)
K.calc('h', 'One wasm memory page is 64 KiB. How many bytes is that?', '65536', '64 × 1024.', ['64 × 1024.', 'Memory grows a page at a time.', eq('65536')], check=65536)
K.calc('h', 'A 1000 × 1000 grid with one byte per cell, copied to JavaScript 60 times a second. How many MB per second? (1 MB = 1,000,000 bytes)', '60', 'Multiply.', ['1,000,000 bytes per copy.', '× 60.', eq('60 MB per second, which is why we avoid copying')], check=60)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('neigh', 'e', 'Count live neighbours',
         '<p>The grid is a Vec&lt;bool&gt; of w × h cells, row by row. Write <code>neighbours(cells: &amp;[bool], w: usize, h: usize, r: usize, c: usize) -&gt; u8</code> counting the live cells around (r, c), with edges wrapping around.</p>',
         '''
fn neighbours(cells: &[bool], w: usize, h: usize, r: usize, c: usize) -> u8 {
    todo!()
}

fn grid(rows: &[&str]) -> Vec<bool> {
    rows.iter().flat_map(|r| r.chars().map(|ch| ch == '#')).collect()
}
''', [('neighbours(&grid(&["...", "###", "..."]), 3, 3, 0, 1)', '3'), ('neighbours(&grid(&["#..", "...", "..."]), 3, 3, 2, 2)', '1'), ('neighbours(&grid(&["....", ".#..", "....", "...."]), 4, 4, 1, 1)', '0')],
         '''
fn neighbours(cells: &[bool], w: usize, h: usize, r: usize, c: usize) -> u8 {
    let mut n = 0;
    for dr in [h - 1, 0, 1] {
        for dc in [w - 1, 0, 1] {
            if dr == 0 && dc == 0 {
                continue;
            }
            n += cells[((r + dr) % h) * w + (c + dc) % w] as u8;
        }
    }
    n
}

fn grid(rows: &[&str]) -> Vec<bool> {
    rows.iter().flat_map(|r| r.chars().map(|ch| ch == '#')).collect()
}
''', 'Adding h - 1 and taking % h moves up one row without going below zero.', '<p>The modulo trick avoids negative numbers, which usize cannot hold.</p>')
K.assign('step', 'm', 'One Game of Life step',
         '<p>Write <code>step(rows: &amp;[&amp;str]) -&gt; Vec&lt;String&gt;</code> that applies one generation with wrapping edges. A live cell with 2 or 3 live neighbours stays, a dead cell with exactly 3 becomes alive, everything else is dead.</p>',
         '''
fn step(rows: &[&str]) -> Vec<String> {
    todo!()
}
''', [('step(&[".....", "..#..", "..#..", "..#..", "....."])', '[".....", ".....", ".###.", ".....", "....."]'), ('step(&["....", ".##.", ".##.", "...."])', '["....", ".##.", ".##.", "...."]')],
         '''
fn step(rows: &[&str]) -> Vec<String> {
    let h = rows.len();
    let w = rows[0].len();
    let g: Vec<Vec<bool>> = rows.iter().map(|r| r.chars().map(|c| c == '#').collect()).collect();
    (0..h)
        .map(|r| {
            (0..w)
                .map(|c| {
                    let mut n = 0;
                    for dr in [h - 1, 0, 1] {
                        for dc in [w - 1, 0, 1] {
                            if (dr, dc) != (0, 0) && g[(r + dr) % h][(c + dc) % w] {
                                n += 1;
                            }
                        }
                    }
                    if matches!((g[r][c], n), (true, 2) | (true, 3) | (false, 3)) { '#' } else { '.' }
                })
                .collect()
        })
        .collect()
}
''', 'Read the old grid, build a new one: never change cells while you are still counting.', '<p>The blinker flips between a column and a row, and the block never changes. Both are classic test patterns.</p>')
K.assign('upper', 'h', 'Work inside a byte buffer',
         '<p>Linear memory is just bytes. Write <code>upper_in(mem: &amp;mut [u8], ptr: usize, len: usize) -&gt; Option&lt;usize&gt;</code> that turns ASCII letters a to z in <code>mem[ptr..ptr + len]</code> into capitals and returns how many changed, or None if the range is outside mem. <code>demo</code> is given.</p>',
         '''
fn upper_in(mem: &mut [u8], ptr: usize, len: usize) -> Option<usize> {
    todo!()
}

fn demo(text: &str, ptr: usize, len: usize) -> (Option<usize>, String) {
    let mut mem = text.as_bytes().to_vec();
    let r = upper_in(&mut mem, ptr, len);
    (r, String::from_utf8(mem).unwrap())
}
''', [('demo("hello wasm", 0, 5)', '(Some(5), "HELLO wasm")'), ('demo("hi 2 you", 3, 5)', '(Some(3), "hi 2 YOU")'), ('demo("abc", 2, 5)', '(None, "abc")')],
         '''
fn upper_in(mem: &mut [u8], ptr: usize, len: usize) -> Option<usize> {
    let part = mem.get_mut(ptr..ptr.checked_add(len)?)?;
    let mut changed = 0;
    for b in part {
        if b.is_ascii_lowercase() {
            *b = b.to_ascii_uppercase();
            changed += 1;
        }
    }
    Some(changed)
}

fn demo(text: &str, ptr: usize, len: usize) -> (Option<usize>, String) {
    let mut mem = text.as_bytes().to_vec();
    let r = upper_in(&mut mem, ptr, len);
    (r, String::from_utf8(mem).unwrap())
}
''', 'get_mut with a range returns None when it is out of bounds. checked_add avoids overflow.', '<p>A real wasm function receiving a pointer and length must check them exactly like this, or it could write outside the buffer.</p>')

K.must('WebAssembly', 'A compact binary format, near native speed, in every major browser and beyond.')
K.must('Build', 'rustup target add wasm32-unknown-unknown, crate-type cdylib, no_mangle and extern "C".')
K.must('Memory', 'Numbers pass directly. Strings and arrays go through linear memory as pointer and length.')
K.must('Tools', 'wasm-bindgen for glue, wasm-pack to package, web-sys for browser APIs, Leptos or Yew for apps.')
K.must('Speed', 'Keep heavy data in wasm, avoid copying, optimise for size with opt-level s.')

T = K.topic(
    slug='rs-wasm', topic='rs-wasm', step=(2, 'Services', 'rs-r2', 'Web servers, databases and Rust in the browser.', 'Advanced'),
    title='WebAssembly: Rust in the browser', short='WebAssembly', badge='4.5', minutes=50,
    lead='Compile Rust to WebAssembly, call it from JavaScript, understand linear memory and how strings cross over, and package real web modules with wasm-bindgen and wasm-pack.',
    desc='Rust WebAssembly, wasm, wasm32-unknown-unknown, cdylib, no_mangle, extern C, WebAssembly.instantiate, BigInt, linear memory, pointer and length, wasm-bindgen, wasm-pack, web-sys, Game of Life, Leptos, Yew, Figma',
    summary='wasm32 builds, linear memory, wasm-bindgen and wasm-pack.',
    keywords=['WebAssembly', 'wasm', 'wasm-bindgen', 'wasm-pack', 'browser'],
    recap='<p>Rust compiles to small, fast WebAssembly modules. Numbers cross directly, text goes through linear memory, and wasm-bindgen with wasm-pack packages it all for the web.</p>',
    added='2026-12-03')
