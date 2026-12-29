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
<h3>The guest performer</h3>
<p>A theatre has its own company of actors. They play everything, comedy, tragedy, a children&rsquo;s play in the afternoon. For the evening with the difficult violin concerto somebody is invited who does nothing else. They come, play for twenty minutes better than anyone in the house, and leave again. They have no key to the building and do not know where the light switches are.</p>
<p>In the browser JavaScript is the company. It knows the page, the buttons, the network. WebAssembly, wasm for short, is the guest. It can calculate, very fast and very evenly, and it can do nothing else. If it needs something from the page, it has to ask JavaScript.</p>
<p>Technically it is a small machine that every browser has built in, with a language of its own that no human writes. Many languages can be translated into it. Rust is particularly well suited because it needs no large helper program running alongside. A module can weigh a few kilobytes.</p>
{scene('Figma', '<p>Figma is a design tool that runs completely in the browser. Its rendering engine was compiled to WebAssembly, and in June 2017 the team wrote that this cut the load time of documents by 3 times. Since then many apps have done the same: Google Earth, AutoCAD on the web, Photoshop on the web, and Rust based tools such as the Ruff playground and parts of 1Password.</p>')}
<h3>When it is worth inviting the guest</h3>
<p>If something takes a noticeable amount of time to calculate: making pictures smaller, reading a file with 40 megabytes, searching for a route, making music, a game. A page with a form and three buttons does not need it, there JavaScript is faster than you can press.</p>
<p>There is a second good reason that has nothing to do with speed: you already have the code. If your check for an insurance number is written in Rust on the server, then the same check can run in the browser. It exists once and not twice, and the two cannot differ.</p>
{versus('JavaScript or WebAssembly', ['', 'JavaScript', 'WebAssembly from Rust'], [
    ['Good for', 'Pages, buttons, the DOM', 'Heavy maths, image and audio work, games'],
    ['Speed', 'Fast after warming up', 'Steady, close to native'],
    ['Can touch the page directly', 'Yes', 'Through JavaScript (web-sys does it for you)'],
    ['Download', 'Text', 'Compact binary'],
], 'WebAssembly 1.0 became a W3C Recommendation on 5 December 2019. It also runs outside browsers, in Node.js, Cloudflare Workers and tools like wasmtime.')}
<h3>And how much faster is it</h3>
<p>One cannot say it in one number. JavaScript in the browser is very good today, and with simple loops the two are often close to each other. The advantage is greatest with large amounts of data in close order, with bits and with whole numbers of 64 bits. Two to five times is usual, sometimes there is no difference at all.</p>
<p>The more important advantage is often a different one: it is even. JavaScript warms up first, and now and then it stops to clear up its memory. With a sound that must be ready every 3 thousandths of a second you hear such a pause as a crack. With wasm it does not exist.</p>
''', kw=['WebAssembly', 'wasm', 'browser', 'Figma', 'W3C', 'near native speed'])

K.lesson('first', 'Your first wasm module', f'''
<h3>The first visit</h3>
{show('lib.rs', WASM_SRC, {2: 'no_mangle keeps the name add so JavaScript can find it.', 3: 'extern "C" uses a calling convention that wasm understands.', 9: 'A u64 becomes a BigInt in JavaScript.', 19: 'Memory for the Vec lives inside the module’s own linear memory.'})}
{show('run.mjs', JS_SRC, {3: 'Read the compiled file.', 4: 'Compile and start it.', 5: 'The Rust functions are now plain JavaScript functions.'}, 'javascript')}
{term(['$ rustup target add wasm32-unknown-unknown', '$ rustc --target wasm32-unknown-unknown --crate-type cdylib -C opt-level=s -C strip=symbols -C panic=abort lib.rs -o calc.wasm', '$ node run.mjs'] + OUT, 'Real output, built when this page was made')}
<h3>What came out</h3>
<p>Three functions in Rust, and JavaScript calls them as if they were its own. 2 plus 3 is 5. The second takes a number and halves it if it is even, or else multiplies it by 3 and adds 1, until it arrives at 1. Beginning with 27 this takes 111 steps, although 27 is so small. The third adds up all the prime numbers below one million.</p>
<p>The small <code>n</code> behind <code>27n</code> and behind the last result means that these are large whole numbers. A normal number in JavaScript has only 53 bits for whole numbers, and a <code>u64</code> has 64. So the browser takes its own type for it, BigInt.</p>
<h3>The two words above each function</h3>
<p><code>extern "C"</code> says that the function should keep to a very old, simple agreement about how one passes on numbers. <code>no_mangle</code> says that its name should remain. Normally Rust makes something long out of <code>add</code>, so that two functions with the same name in different modules do not get in each other&rsquo;s way. JavaScript would never find it then. It says <code>unsafe</code> in it because two functions with the same name could now really collide, and nobody checks that.</p>
<h3>What the target means</h3>
<p><code>wasm32-unknown-unknown</code> is an address in three parts: the machine, the maker, the operating system. The last two are unknown, for in the browser there is no operating system. That is why several things are missing here: no files, no threads just like that, no clock, not even <code>println!</code> leads anywhere. If you call something of that kind, it either does nothing or it crashes. A package that needs files will not work here. With many of them there is a switch in the instructions, often called <code>wasm</code> or <code>js</code>.</p>
{note(f'The whole module is only {SIZE} bytes. opt-level=s optimises for size, strip removes debug names, and panic=abort leaves out the unwinding code. Size matters on the web because every byte is downloaded.', 'tip')}
<h3>Why every kilobyte counts</h3>
<p>15,817 bytes for three functions and the memory for a list. That is less than a small picture. Over a mobile connection with 1 megabyte per second it takes a sixtieth of a second.</p>
<p>It can quickly get larger. One single <code>format!</code> brings in the whole machinery for formatting numbers, perhaps 20 kilobytes. A large package brings along half a megabyte. A megabyte takes a second on this connection, and for the visitor that is a second in which nothing happens. So look at the size after each new package. The tool <code>twiggy</code> shows which function takes up how much, and <code>wasm-opt</code> often presses out another tenth.</p>
<h3>Trying it out step by step</h3>
<p>First run the module with Node, as in the example, and not in the browser. This leaves out a whole series of sources of error: no web server, no cache, no page. If the numbers are right there, go on.</p>
<p>In the browser there are three usual stumbling blocks. If you open the page by double clicking on the file, the browser refuses to load the module, as it only does so from a server. A small one is enough, <code>python3 -m http.server</code>. If the server sends the file with the wrong kind of label, it says &ldquo;incorrect MIME type&rdquo;. And if you change something and nothing happens, the browser still has the old file. In the network tab there is a tick for switching off the cache.</p>
<p>You also have to wait until the module has been loaded. <code>await init()</code> stands before the first call. If you forget it, it says that a function of <code>undefined</code> cannot be read, and this does not sound at all like the actual reason.</p>
''', kw=['wasm32-unknown-unknown', 'no_mangle', 'extern "C"', 'cdylib', 'WebAssembly.instantiate', 'BigInt', 'size'])

K.lesson('memory', 'Linear memory and strings', f'''
<h3>The hatch between two rooms</h3>
<p>The guest sits in a room of their own with a single hatch. Through this only slips with numbers fit. If you want to give them a book, you cannot push it through. But in the hatch there is a shelf that both can reach. You put the book on it and hand in a slip: &ldquo;Shelf place 8, 200 pages.&rdquo;</p>
<p>This shelf is called linear memory. It is one long row of bytes, and both sides see the same one.</p>
{viz('rswasm')}
<h3>The word with the accent</h3>
<p>In the animation &ldquo;hi café&rdquo; goes over to the other side. It has 7 characters but 8 bytes, since the é needs two. You know this from the chapter on texts. JavaScript turns the text into bytes, asks Rust for 8 places, puts them there, and then calls <code>shout(8, 8)</code>. Two numbers: where it begins and how long it is.</p>
<p>Rust makes capital letters out of a to z. The é stays small, because its two bytes do not lie in this range. Then JavaScript reads the 8 bytes back, and at the end the place is released.</p>
<p>Choose &ldquo;reverse the bytes&rdquo; and type in &ldquo;café&rdquo;. The é is torn into two halves, and out of it comes nonsense. Bytes are not letters. Then choose the counting: there only a number comes back, and nothing at all has to be copied.</p>
<h3>What copying costs</h3>
<p>Copying is fast, several gigabytes per second. A text of 10 kilobytes takes a few millionths of a second. That does not matter. A picture with 12 megapixels has 48 megabytes, and there it is 10 thousandths of a second there and as much again back. If you do this 60 times per second, then the time is gone before anything has been calculated.</p>
<p>So the rule is: few calls with a lot of work, and not many calls with little work. If JavaScript calls a small function for each of the 12 million pixels, the hatch is opened 12 million times. If it says once &ldquo;do the whole picture&rdquo;, it is opened twice.</p>
{run('life')}
<h3>A world that stays on the other side</h3>
<p>This is the Game of Life, a famous little world. Each cell lives or does not. A living one with two or three living neighbours stays alive. An empty place with exactly three living neighbours becomes alive. Everything else is empty.</p>
<p>The five cells at the top are called a glider. Follow the three pictures: the shape changes, and after four generations it is the same again, one place further to the right and down. At the edge it comes in again on the other side.</p>
<p>In the browser this world would live completely in the memory of the guest. JavaScript only says &ldquo;one step further&rdquo; and then looks at the shelf to see which cells to draw.</p>
{mem('In the browser version of Game of Life, the Vec of cells lives in wasm memory. JavaScript asks for a pointer to it once and reads the bytes straight from memory.buffer each frame, so nothing is copied while the animation runs.')}
<h3>A trap with the view</h3>
<p>If the guest needs more memory, the shelf is extended. The view that JavaScript had of it becomes invalid at this moment and has the length 0. So do not keep the view for a long time, get it anew each time after a call. This mistake is nasty, because it only comes up when the list has become large enough.</p>
<h3>Pictures as an example</h3>
<p>Let us go through it with a picture. In the browser a picture that has been drawn consists of a long row of bytes, four for each point: red, green, blue and how see-through it is. For 1,000 by 800 points these are 3.2 million bytes.</p>
<p>You reserve this many places on the shelf once. For each new picture JavaScript copies the row in, calls <code>make_grey(start, length)</code>, and draws what is on the shelf afterwards. In Rust this is one loop over <code>chunks_exact_mut(4)</code>, which takes four bytes at a time. The compiler can often calculate several points at once in one step here.</p>
<p>If the guest needs 2 thousandths of a second for it and copying takes one there and one back, together it is 4. With 60 pictures per second there are 16.7 thousandths for each. So there is still plenty of room. This little calculation should be made before you begin: how many bytes per call, how many calls per second.</p>
''', kw=['linear memory', 'pointer', 'length', 'copying', 'Game of Life', 'memory.buffer', 'UTF-8'])

K.lesson('bindgen', 'wasm-bindgen and wasm-pack', f'''
<h3>The interpreter who does the carrying</h3>
<p>Encoding, reserving, copying, calling, reading, releasing: for each text these are six steps, and if you forget the last, memory leaks. This is work for a machine. <code>wasm-bindgen</code> is a procedural macro, as you know from chapter 3.7. You write one line above the function, and it builds the matching pieces for both sides.</p>
{show('src/lib.rs with wasm-bindgen', 'use wasm_bindgen::prelude::*;\n\n#[wasm_bindgen]\npub fn greet(name: &str) -> String {\n    format!("Hello, {name}, from Rust!")\n}\n\n#[wasm_bindgen]\npub fn shout(text: &str) -> String {\n    text.to_uppercase()\n}', {3: 'This attribute generates the JavaScript glue.', 4: 'A &amp;str parameter: wasm-bindgen copies the text in for you.', 5: 'The returned String is copied back out as a JavaScript string.'})}
<h3>What you no longer see</h3>
<p><code>greet(name: &amp;str) -&gt; String</code>. A text goes in, a text comes out, as if there were no hatch. In JavaScript you call <code>greet("Asha")</code>. In the background exactly the six steps are taking place. Therefore the rule with the few large calls continues to apply, although it no longer shows.</p>
<p>It can do more than texts. You can put <code>#[wasm_bindgen]</code> on a struct, and in JavaScript there is a class with this name. One thing has to be remembered with it: JavaScript clears up after itself whenever it feels like it, Rust does it at the end of the block. On such an object you should therefore call <code>free()</code> when you no longer need it.</p>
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
<h3>When something crashes</h3>
<p>A <code>panic!</code> in wasm shows up in the browser as &ldquo;RuntimeError: unreachable&rdquo;, and nothing else. That does not help anyone. The small package <code>console_error_panic_hook</code> makes the real message out of it, with file and line, in the console of the browser. One line at the start. Put it in before you need it.</p>
<p>After a crash, the module is in an uncertain state. It is best to load it again.</p>
<h3>Do not block the page</h3>
<p>If the guest plays for two seconds, the page stands still for two seconds, no button reacts. The browser has only one waiter for all of this, as you know it from async. For long calculations there is therefore a Web Worker, a second room with its own thread. The page sends it a message and can go on. Everything that takes longer than about 50 thousandths of a second belongs there.</p>
<h3>Testing on both sides</h3>
<p>The calculation itself you test as usual with <code>cargo test</code>, on your computer, without any browser. This is fast and covers nearly everything. For this it is wise to keep the calculation in an ordinary function and to let the one with <code>#[wasm_bindgen]</code> only call it.</p>
<p>For the rest there is <code>wasm-pack test --headless --firefox</code>. It starts a real browser without a window and runs your tests in it. You need only a few of these: does a text with accents come through intact, does an empty one, does a very long one. These are the things that can go wrong at the hatch and not in the calculation.</p>
<h3>Whole pages in Rust</h3>
<p>With Leptos, Yew or Dioxus you can write the whole page in Rust, buttons included. That works, and there are teams that are happy with it. It is worth it if everyone on the team knows Rust, and if server and page share a lot. The download is larger than with a small JavaScript page, and there are fewer finished parts. For a first attempt take a normal page and invite the guest for a single heavy thing.</p>
<h3>Outside the browser</h3>
<p>A machine that lets strange code run and in doing so allows it nothing except what you give it is also useful elsewhere. Servers run small functions of their customers in it, programs load extensions this way. For this there is WASI, a set of agreements about how such a module can reach files, clocks and the network, if it has been allowed to. The start takes a few millionths of a second, whereas a container needs hundreds of thousandths.</p>
<h3>A second example: the bird voices at Lake Neusiedl</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Reka looks after a website on which people can upload recordings of birds, at a lake on the border between Austria and Hungary. The page is to draw a picture of the sound, a spectrogram, on which one can see the song as lines.</p>
<p>In the first version the recording goes to the server, is calculated there, and a picture comes back. With 3 megabytes over a mobile connection from the reeds this takes half a minute, and the server costs money every month.</p>
<p>In the second version JavaScript calculates in the browser. For one minute of sound it takes 1.8 seconds, and in this time the page does not move. People press a second time.</p>
<p>Reka already has the calculation in Rust, as the server used it. With <code>wasm-bindgen</code> it is in the browser after one afternoon. But it takes 2.4 seconds, longer than before. Disappointment. A look at the code: for each of the 5,000 small columns of the picture JavaScript calls the function, and each time the whole recording is copied over the hatch. 5,000 times 5 megabytes.</p>
<p>After the change the recording goes over once, and the finished picture comes back once. 0.3 seconds. In a Web Worker, so that the page can be moved in the meantime.</p>
<p>Two things are still to come. On older telephones the page crashes with recordings of one hour, because the shelf becomes too large. So it is calculated in pieces of one minute. And a teacher writes that the page is now slow to open on the school&rsquo;s network. The module had 1.9 megabytes. It contained a package for reading eleven kinds of sound files, of which only two occur. After that it is 240 kilobytes.</p>
<p>The server is not needed for this any more. It only stores the recordings.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>WebAssembly runs fast binary code in the browser. Rust compiles to it.</p>',
    '<p>Export functions with no_mangle and extern "C", build for wasm32-unknown-unknown, load with WebAssembly.instantiate.</p>',
    '<p>Strings and arrays are copied through linear memory as pointer and length. wasm-bindgen and wasm-pack do it for you.</p>',
    '<p>Keep big data in wasm memory and read it from JavaScript without copying. WASI and the component model run wasm outside browsers with access to files and networks.</p>')}
<h3>A wrong belief: WebAssembly will replace JavaScript</h3>
<p>This was often said when it came out. It is not built for that. It has no button and no page. The two divide up the work, and most websites that use it have a few hundred kilobytes of it beside a normal page. If you ask &ldquo;which of the two&rdquo;, you have the wrong question. Ask: is there a place on my page at which people wait because something is being calculated.</p>
''', kw=['wasm-bindgen', 'wasm-pack', 'web-sys', 'Leptos', 'Yew', 'Dioxus', 'Trunk', 'WASI'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: open a website that does something heavy, a map, an editor for pictures, a game. Press F12, go to the network tab, load it again and filter by &ldquo;wasm&rdquo;. Look at whether there is something and how large it is. Then think about which part of the page it takes care of and which part surely remained with JavaScript.</p>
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
