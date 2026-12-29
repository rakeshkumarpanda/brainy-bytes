# Chapter 2: how a JavaScript program executes inside the engine, step by step, from the text file to the output.
# The same journey the Java subject shows for javac and the JVM: load, scan, parse, scopes, bytecode, run, optimise, clean up.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🌱', 'Foundations', 'js-foundations', 'From your first program to functions and closures. Developers and testers both start here.')

TRACE = [
    (r'(?m)^\[(?![^\n]*lineTotal)[^\n]*\n', ''),
    (r'\[marking 0x\w+ <JSFunction lineTotal \(sfi = 0x\w+\)> for optimization to (\w+), [^\]]*reason: ([^\]]+)\]', r'[V8] lineTotal is \2, mark it for \1'),
    (r'\[compiling method [^\]]*lineTotal[^\]]*\(target (\w+)\)[^\]]*\]', r'[V8] compile lineTotal with \1'),
    (r'\[completed compiling [^\]]*lineTotal[^\]]*\(target (\w+)\)[^\]]*\]', r'[V8] lineTotal now runs as \1 machine code'),
    (r'\[bailout \(kind: ([\w-]+), reason: ([^)]+)\): begin\. deoptimizing [^\n]*lineTotal[^\n]*', r'[V8] DEOPTIMISE lineTotal (\1), reason: \2'),
]

CODES = {
    'versions': run('''
// Node.js is a runtime. Inside it sits the V8 engine and the libuv library.
const { node, v8, uv } = process.versions;
console.log("runtime  Node.js", node);
console.log("engine   V8", v8.split("-")[0]);
console.log("loop/io  libuv", uv);

// The engine gives the language. The runtime adds the extras.
console.log(typeof Array, typeof Promise, typeof JSON);          // from the engine
console.log(typeof setTimeout, typeof fetch, typeof process);     // from the runtime
console.log(typeof document);                                      // only a browser runtime has a page
''', 'Which engine and runtime is running this page', play=False),
    'wrapper': run('''
// Node.js wraps every CommonJS file in a function before the engine sees it.
// That is where require, module, exports, __filename and __dirname come from.
const { wrapper } = require("node:module");
console.log(wrapper[0] + "...your file..." + wrapper[1]);

console.log(typeof require, typeof module, typeof exports);
console.log(__filename.endsWith("main.cjs"));
console.log("arguments of the wrapper:", arguments.length);
''', 'The invisible wrapper around a CommonJS file', file='main.cjs', play=False),
    'scanner': run('''
import vm from "node:vm";

// vm.Script only scans and parses. Nothing runs unless we ask.
const samples = [
  "1.toString()",        // the scanner reads "1." as one number token, then sees a name
  "1..toString()",       // "1." is the number, ".toString" is the property
  "1 .toString()",       // the space ends the number token
  "let total = 1_000_000",
  "let 2fast = 1",       // a name may not start with a digit
  "let price = 10 // a comment is thrown away",
];
for (const src of samples) {
  try {
    new vm.Script(src);
    console.log("ok       ", src.padEnd(24), "->", vm.runInNewContext(src));
  } catch (e) {
    console.log("rejected ", src.padEnd(24), "->", e.name + ":", e.message);
  }
}
''', 'What the scanner accepts and rejects', play=False),
    'syntax-stop': run('''
console.log("line 1: this never prints");
const user = { name: "Asha" };
console.log("line 3: neither does this");
if (user.name === "Asha" {
  console.log("hello");
}
''', 'One typo on line 4 stops line 1 too', expect='throw', replace=[(r'file:///\S+main\.mjs', 'main.mjs')]),
    'lazy': run('''
import vm from "node:vm";

// Early errors: the parser finds these before running anything
const early = [
  "let a = 1; let a = 2;",
  "const limit;",
  "return 5",
  "function f() { 'use strict'; with (Math) {} }",
];
for (const src of early) {
  try { new vm.Script(src); console.log("parsed  ", src); }
  catch (e) { console.log("early   ", src.padEnd(42), e.message); }
}

// Errors that only appear when the line runs
const late = new vm.Script("console.log('before'); missingFn(); console.log('after');");
try { late.runInNewContext({ console }); }
catch (e) { console.log("runtime ", e.name + ":", e.message); }
''', 'Early errors against runtime errors', play=False),
    'creation': run('''
console.log(total, typeof applyTax);            // the names already exist
var total = 100;
let rate = 0.18;
function applyTax(t) { return t + t * rate; }
console.log(applyTax(total));

try {
  console.log(gst);                            // let is in the temporal dead zone here
  let gst = 5;
} catch (e) {
  console.log(e.name + ":", e.message);
}

// Every call makes a new execution context with its own variables
function greet(name) { const msg = `Hello ${name}`; return msg; }
console.log(greet("Ravi"), greet("Meena"), typeof msg);
''', 'The creation phase, then the execution phase', file='main.cjs'),
    'bytecode': run('''
function addTax(price, rate) {
  const tax = price * rate;
  return price + tax;
}
console.log(addTax(100, 0.18));
''', 'The real bytecode V8 makes for one function', play=False, flags=['--print-bytecode', '--print-bytecode-filter=addTax'],
        replace=[(r'0x[0-9a-f]+', '0x…'), (r'\(0x… <SharedFunctionInfo addTax>\)', ''), (r'0x… <Other heap object[^\n]*\n', '')]),
    'stack-heap': run('''
function makeOrder(id) {
  const items = ["pen"];
  return { id, items };
}
let qty = 2;
let copyQty = qty;           // a number is copied
copyQty = 5;

const order = makeOrder(7);
const copy = order;          // an object is shared: both names point at one heap object
copy.id = 8;
console.log(order.id, qty, copyQty, order === copy);

// The call stack has a limit. The heap is much larger.
function depth(n) { try { return depth(n + 1); } catch { return n; } }
console.log("stack frames before overflow > 5000:", depth(0) > 5000);
''', 'Values on the stack, objects on the heap'),
    'gc-weak': run('''
// Run with --expose-gc so the example can ask V8 to collect garbage now.
let cart = { items: new Array(100_000).fill("item") };
const watch = new WeakRef(cart);            // a weak reference does not keep the object alive

await new Promise(r => setTimeout(r, 0));  // let the current job finish first
console.log("still reachable:", watch.deref() !== undefined);

cart = null;                               // the last strong reference is gone
await new Promise(r => setTimeout(r, 0));
gc();
console.log("after gc:", watch.deref());
''', 'Unreachable objects are collected', play=False, flags=['--expose-gc']),
    'jit': run('''
// A function the checkout page calls for every cart line
function lineTotal(price, qty) {
  return price * qty;
}

let sum = 0;
for (let i = 0; i < 100_000; i++) sum += lineTotal(i % 50, 2);   // always numbers: the function gets hot
console.log("sum of numbers:", sum);

console.log("a string sneaks in:", lineTotal("12", 2));        // the guess "price is a small integer" breaks
for (let i = 0; i < 100_000; i++) sum += lineTotal(i % 50, 2);
console.log("done");
''', 'Watch V8 optimise and deoptimise a hot function (trace lines shortened)', play=False,
        flags=['--trace-opt', '--trace-deopt', '--no-concurrent-recompilation'], replace=TRACE),
    'loop': run('''
console.log("A sync");
setTimeout(() => console.log("B timer"), 0);
Promise.resolve().then(() => console.log("C promise"));
console.log("D sync");

setTimeout(() => {
  console.log("E timer");
  Promise.resolve().then(() => console.log("F promise inside the timer"));
}, 0);
setTimeout(() => console.log("G second timer"), 0);
''', 'The same orders the simulator shows, run for real'),
    'modules': run('''
console.log("main.mjs body runs last");
import { price, bump } from "./price.mjs";
import "./logger.mjs";

console.log("price is", price);
bump();
console.log("price after bump is", price);   // a live binding, not a copy
''', 'Modules: linked first, then evaluated in order', play=False, extra={
        'logger.mjs': '''
console.log("logger.mjs runs first, it is a dependency");
''',
        'price.mjs': '''
import "./logger.mjs";                 // already loaded, so it does not run twice
console.log("price.mjs runs second");
export let price = 100;
export function bump() { price += 10; }
'''}),
    'scenario': run('''
// Sale day: the "Apply coupon" button stops responding for a moment.
// A ticker that should fire every 50 ms shows how long the thread was busy.
function heavyWork(ms) {
  const end = Date.now() + ms;
  while (Date.now() < end) {}             // one long synchronous job
}

function measure(label, work) {
  return new Promise(resolve => {
    const start = Date.now();
    setTimeout(() => {
      const late = Date.now() - start - 50;
      console.log(label.padEnd(24), "timer was late by more than 200 ms:", late > 200);
      resolve();
    }, 50);
    work();
  });
}

await measure("blocking 400 ms", () => heavyWork(400));

// The fix: split the work into small chunks and give the event loop a turn between them
async function chunked(total, chunk) {
  for (let done = 0; done < total; done += chunk) {
    heavyWork(chunk);
    await new Promise(r => setTimeout(r, 0));   // let timers, clicks and painting run
  }
}
await measure("chunked 20 x 20 ms", () => { chunked(400, 20); });
''', 'A frozen page on sale day, and the fix', play=False),
}

LANES = {
    'creation': {'t': 'Creation phase, then execution phase',
                 'code': 'console.log(total, typeof applyTax);\nvar total = 100;\nlet rate = 0.18;\nfunction applyTax(t) { return t + t * rate; }\nconsole.log(applyTax(total));',
                 'lanes': ['Phase', 'Global scope (memory)', 'Call stack', 'Console'], 'tone': [3, 1, 2, 4],
                 'steps': [{'l': [], 'v': [['creation'], ['total = undefined', 'rate = <uninitialised>', 'applyTax = function'], ['global context'], []],
                            'm': 'Before any line runs, the engine walks the code once and makes a slot for every declared name. var starts as undefined, let waits uninitialised, and a function declaration is ready to call.'},
                           {'l': 1, 'v': [['execution'], ['total = undefined', 'rate = <uninitialised>', 'applyTax = function'], ['global context'], ['undefined function']],
                            'm': 'Line 1 runs. total exists but has no value yet, and applyTax is already a function. This early access is what people call hoisting.'},
                           {'l': 2, 'v': [['execution'], ['total = 100', 'rate = <uninitialised>', 'applyTax = function'], ['global context'], ['undefined function']], 'm': 'Line 2 gives total its value.'},
                           {'l': 3, 'v': [['execution'], ['total = 100', 'rate = 0.18', 'applyTax = function'], ['global context'], ['undefined function']], 'm': 'Line 3 initialises rate. Reading it any earlier would have thrown a ReferenceError.'},
                           {'l': 4, 'v': [['execution'], ['total = 100', 'rate = 0.18', 'applyTax = function'], ['global context'], ['undefined function']], 'm': 'Line 4 does nothing now. The function was created in the creation phase.'},
                           {'l': 5, 'v': [['execution'], ['total = 100', 'rate = 0.18', 'applyTax = function', 't = 100 (inside applyTax)'], ['global context', 'applyTax(100)'], ['undefined function']],
                            'm': 'Line 5 calls applyTax. A new function execution context goes on the call stack with its own variable t.'},
                           {'l': 5, 'v': [['execution'], ['total = 100', 'rate = 0.18', 'applyTax = function'], ['global context'], ['undefined function', '118']],
                            'm': 'The function returns 118, its context is popped off the stack, and console.log prints the result.'}]},
    'stackheap': {'t': 'The call stack and the heap',
                  'code': 'function makeOrder(id) {\n  const items = ["pen"];\n  return { id, items };\n}\nconst qty = 2;\nconst order = makeOrder(7);\nconst copy = order;\ncopy.id = 8;\nconsole.log(order.id, qty);',
                  'lanes': ['Call stack', 'Variables', 'Heap', 'Console'], 'tone': [2, 1, 0, 4],
                  'steps': [{'l': 5, 'v': [['global'], ['qty = 2'], [], []], 'm': 'A number is a primitive. The variable holds the value itself.'},
                            {'l': 6, 'v': [['global', 'makeOrder(7)'], ['qty = 2', 'id = 7'], [], []], 'm': 'Calling makeOrder pushes a new frame on the call stack. Its parameter id lives in that frame.'},
                            {'l': 2, 'v': [['global', 'makeOrder(7)'], ['qty = 2', 'id = 7', 'items -> #1'], ['#1 array ["pen"]'], []], 'm': 'An array is an object, so it is created on the heap. The variable items only holds a reference to it.'},
                            {'l': 3, 'v': [['global', 'makeOrder(7)'], ['qty = 2', 'id = 7', 'items -> #1'], ['#1 array ["pen"]', '#2 { id: 7, items: #1 }'], []], 'm': 'The returned object is another heap object. It points at the array.'},
                            {'l': 6, 'v': [['global'], ['qty = 2', 'order -> #2'], ['#1 array ["pen"]', '#2 { id: 7, items: #1 }'], []], 'm': 'makeOrder returns. Its frame and its local variables are gone, but both heap objects survive because order still reaches them.'},
                            {'l': 7, 'v': [['global'], ['qty = 2', 'order -> #2', 'copy -> #2'], ['#1 array ["pen"]', '#2 { id: 7, items: #1 }'], []], 'm': 'copy = order copies the reference, not the object. Two names, one object.'},
                            {'l': 8, 'v': [['global'], ['qty = 2', 'order -> #2', 'copy -> #2'], ['#1 array ["pen"]', '#2 { id: 8, items: #1 }'], []], 'm': 'Changing the object through copy changes what order sees too.'},
                            {'l': 9, 'v': [['global'], ['qty = 2', 'order -> #2', 'copy -> #2'], ['#1 array ["pen"]', '#2 { id: 8, items: #1 }'], ['8 2']], 'm': 'The console prints 8 and 2.'},
                            {'l': [], 'v': [[], [], ['#1 (unreachable)', '#2 (unreachable)'], ['8 2']], 'm': 'When the script ends and nothing points at #1 and #2 any more, the garbage collector frees their memory. You never call free yourself.'}]},
}

DG = {
    'pipeline': {'t': 'The whole journey of a JavaScript program', 'w': 980, 'h': 400,
                 'g': [[10, 6, 960, 92, 'Engine front end: from text to a tree', 2], [10, 120, 960, 112, 'Engine: interpreter and optimising compilers (V8 names)', 3], [10, 254, 960, 140, 'Runtime: memory and the outside world', 1]],
                 'n': [['src', 30, 34, 120, 52, 'your .js file', {'c': 5, 'sh': 'doc', 'i': 'Plain text. The engine knows nothing about it yet.'}],
                       ['load', 200, 34, 120, 52, 'loader', {'c': 2, 'sub': 'browser or Node.js', 'i': 'A browser downloads the file, Node.js reads it from disk. Modules also fetch every import.'}],
                       ['scan', 370, 34, 120, 52, 'scanner', {'c': 2, 'sub': 'text to tokens', 'i': 'Cuts the characters into tokens such as let, price, =, 250 and ;. Spaces and comments are dropped.'}],
                       ['parse', 540, 34, 120, 52, 'parser', {'c': 2, 'sub': 'tokens to tree', 'i': 'Builds the abstract syntax tree and finds early errors. One SyntaxError stops the whole file.'}],
                       ['ast', 710, 34, 240, 52, 'AST and scopes', {'c': 3, 'sh': 'pill', 'sub': 'which name belongs where', 'i': 'Scope analysis decides which variable every name refers to, before anything runs.'}],
                       ['ign', 770, 150, 180, 56, 'Ignition', {'c': 0, 'sub': 'bytecode interpreter', 'i': 'Turns the tree into bytecode and starts running at once. It also records type feedback: which types each line really sees.'}],
                       ['spark', 540, 150, 170, 56, 'Sparkplug', {'c': 0, 'sub': 'fast, simple compiler', 'i': 'Turns bytecode straight into machine code with no clever optimisation. Cheap and quick.'}],
                       ['mag', 305, 150, 165, 56, 'Maglev', {'c': 1, 'sub': 'mid tier optimiser', 'i': 'Uses the type feedback to build fairly fast code in very little time.'}],
                       ['tf', 30, 150, 190, 56, 'TurboFan', {'c': 4, 'sub': 'top tier optimiser', 'i': 'Spends more time to make the fastest code for the hottest functions. It relies on guesses about types and shapes.'}],
                       ['stack', 30, 290, 150, 56, 'call stack', {'c': 2, 'sub': 'one frame per call', 'i': 'Holds the execution context of every function that has not returned yet.'}],
                       ['heap', 220, 290, 150, 56, 'heap', {'c': 0, 'sub': 'objects, arrays, functions', 'i': 'A large memory area for everything that is not a small primitive value.'}],
                       ['gc', 410, 290, 150, 56, 'garbage collector', {'c': 1, 'sub': 'Orinoco in V8', 'i': 'Frees objects that nothing can reach any more.'}],
                       ['loop', 575, 290, 145, 56, 'event loop', {'c': 3, 'sub': 'one job at a time', 'i': 'When the stack is empty, it runs all microtasks, then the next task.'}],
                       ['apis', 790, 290, 160, 56, 'Web APIs or libuv', {'c': 4, 'sub': 'timers, network, files', 'i': 'The runtime does the waiting outside JavaScript and queues a callback when the work is done.'}]],
                 'e': [['src', 'load'], ['load', 'scan'], ['scan', 'parse'], ['parse', 'ast'], ['ast', 'ign', {'t': 'compile'}],
                       ['ign', 'spark', {'t': 'warm'}], ['spark', 'mag', {'t': 'hot'}], ['mag', 'tf', {'t': 'very hot'}],
                       ['tf', 'ign', {'t': 'deoptimise', 'd': 1, 'fs': 'b', 'ts': 'b', 'via': [[125, 232], [860, 232]]}],
                       ['heap', 'gc'], ['apis', 'loop', {'t': 'callback'}], ['loop', 'stack', {'t': 'run on empty stack', 'fs': 'b', 'ts': 'b', 'via': [[647, 380], [105, 380]]}]],
                 'st': [[['src', 'load', 'src>load'], 'The runtime loads the text. A browser downloads it, Node.js reads it from the disk.'],
                        [['scan', 'load>scan'], 'The scanner cuts the characters into tokens: keywords, names, numbers, strings and punctuation.'],
                        [['parse', 'scan>parse'], 'The parser checks the grammar and builds a tree. A single SyntaxError here means nothing in the file runs.'],
                        [['ast', 'parse>ast', 'g0'], 'Scope analysis works out which variable every name refers to. Hoisting comes from this step.'],
                        [['ign', 'ast>ign'], 'Ignition turns the tree into bytecode and runs it straight away, while recording which types each line sees.'],
                        [['spark', 'ign>spark'], 'Functions that keep running are compiled by Sparkplug into simple machine code.'],
                        [['mag', 'tf', 'spark>mag', 'mag>tf', 'g1'], 'Hot functions go to Maglev, and the hottest to TurboFan, which make faster code from the recorded types.'],
                        [['tf>ign'], 'If a guess turns out wrong, for example a string arrives where numbers always came, the fast code is thrown away and the bytecode takes over again.'],
                        [['stack', 'heap'], 'While running, each call gets a frame on the call stack, and objects live on the heap.'],
                        [['gc', 'heap>gc'], 'The garbage collector frees heap objects that nothing can reach.'],
                        [['apis', 'loop', 'apis>loop', 'loop>stack', 'g2'], 'Timers, network and files are handled by the runtime. When they finish, the event loop runs their callbacks on the empty stack.']]},
}

PARTS = [
    part('big-picture', '🗺️', 'The journey of a JavaScript program', '''
<h3>A letter in a foreign language</h3>
<p>An old man in Hallstatt gets a letter from a relative in Japan. He cannot read it. He gives it to a neighbour who knows the language. She first goes through it sentence by sentence, checks whether a page is missing, and makes a note of what it says. Then she starts to act on it: &ldquo;She asks you to send the photograph.&rdquo; The neighbour can read and act. But she has no stamps, no post office and no telephone. Those belong to the village.</p>
<p>Your JavaScript file is such a letter. On its own it is nothing but text. The neighbour who understands it is called the <b>engine</b>. The village with the post office and the telephone is called the <b>runtime</b>, or sometimes the host. The engine knows the language: numbers, texts, lists, functions, promises. The runtime knows the world: timers, the network, files and the web page.</p>
<div class="tw"><table class="jt"><tr><th>Piece</th><th>What it does</th><th>Real examples</th></tr>
<tr><td>Engine</td><td>Scans, parses, compiles and runs the code, and cleans up memory</td><td>V8 (Chrome, Edge, Node.js, Deno), SpiderMonkey (Firefox), JavaScriptCore (Safari, Bun)</td></tr>
<tr><td>Runtime</td><td>Loads files, provides the event loop and the extra APIs</td><td>A browser tab, Node.js, Deno, Bun, Electron apps, Cloudflare Workers</td></tr>
<tr><td>Extras from a browser</td><td><code>document</code>, <code>fetch</code>, <code>setTimeout</code>, <code>localStorage</code>, events</td><td>The Web APIs</td></tr>
<tr><td>Extras from Node.js</td><td><code>fs</code>, <code>http</code>, <code>process</code>, <code>setTimeout</code>, <code>fetch</code></td><td>Built on the libuv library</td></tr></table></div>
<p>In everyday speech people mix up the two, and that is how sentences such as &ldquo;setTimeout is part of JavaScript&rdquo; come about. It is not. It belongs to the village. That is why the same word can behave a little differently in Node.js and in Chrome.</p>
<div class="viz" data-viz="flow" data-k="pipeline"></div>
<p>Go through the picture one step at a time. The upper band turns text into a tree. The middle band turns the tree into something that runs, first simple and then fast. The lower band is memory and the outside world. Each of the parts below takes one box from this picture and looks at it closely. When you get lost later, come back here and look for the box.</p>
<p class="key">The engine understands and runs the language. The runtime around it brings the text, the timers, the network and the page.</p>
<h3>Asking the program who is running it</h3>
<p>You can ask this directly. Node.js keeps a list of the parts it is made of.</p>
[[versions]]
<p>The first three lines of the output name the runtime, the engine V8 inside it, and <b>libuv</b>, a library that does the waiting for files and the network. Then come three things that every engine has, <code>Array</code>, <code>Promise</code> and <code>JSON</code>. The next three come from the runtime. And the last one says <code>undefined</code>, because Node.js has no page. In a browser this line would say <code>object</code>.</p>
<p>Now think of a shopping site on your phone. Chrome downloads the page and its scripts. V8 turns them into running code in a few milliseconds. You tap &ldquo;Add to cart&rdquo;, the browser notices the tap, and the engine gets the order to run the function for it. All of this happens in less time than you need to blink.</p>
<h3>Compared with Java</h3>
<p>Many readers come from Java, and there the same steps are spread out differently.</p>
<div class="tw"><table class="jt"><tr><th>Step</th><th>Java</th><th>JavaScript</th></tr>
<tr><td>Who compiles first</td><td>You run <code>javac</code>, which writes a <code>.class</code> file of bytecode</td><td>Nobody. You ship the source text and the engine compiles it when it loads</td></tr>
<tr><td>What runs it</td><td>The JVM: class loader, bytecode verifier, interpreter, JIT, garbage collector</td><td>The engine: parser, Ignition interpreter, Sparkplug, Maglev and TurboFan, garbage collector</td></tr>
<tr><td>When errors show up</td><td>Type and syntax errors at compile time</td><td>Syntax errors when the file is parsed, type errors only when the line runs</td></tr>
<tr><td>Threads</td><td>Many threads by default</td><td>One thread per page or process, plus an event loop. Workers add more threads.</td></tr>
<tr><td>Python for comparison</td><td colspan="2">CPython compiles your <code>.py</code> to bytecode (<code>.pyc</code>) and interprets it. Since Python 3.13 it can also try an experimental JIT.</td></tr></table></div>
<p>The most important row is the first one. In Java you hand over a finished translation. In JavaScript you hand over the letter itself, and it is translated at the place where it arrives, each time anew.</p>
<div class="tip">You never call the compiler in JavaScript, but it is still there. V8 compiles in the background while your page runs. That is why the same code can get faster after it has run a few thousand times.</div>
''', kw=['JavaScript engine', 'runtime', 'host', 'V8', 'SpiderMonkey', 'JavaScriptCore', 'Node.js', 'libuv', 'Web APIs', 'how JavaScript runs', 'JavaScript vs Java', 'JIT']),
    part('loading', '📥', 'Step 1: loading the source text', '''
<h3>Somebody has to carry the letter</h3>
<p>The neighbour in Hallstatt reads letters. She does not walk to the post office. If nobody brings the letter to her, she sits at the table and waits. An engine is the same. It has no function for opening a file and none for downloading one. The runtime fetches the text and puts it on the table.</p>
<ul>
<li>In a <b>browser</b>, the HTML parser meets a <code>&lt;script&gt;</code> tag and downloads the file. A classic script blocks the page while it downloads and runs, <code>defer</code> and <code>type="module"</code> scripts wait until the HTML is parsed ({{ch:js-getting-started}} shows the timeline).</li>
<li>In <b>Node.js</b>, <code>node app.js</code> reads the file from disk. The file extension and the <code>"type"</code> field in package.json decide whether it is an ES module or a CommonJS file.</li>
<li>For an <b>ES module</b>, the runtime also finds and loads every file it imports before running any of them. That is covered in the modules part below.</li>
</ul>
<p>So there are three different ways to the table. In the browser a <code>&lt;script&gt;</code> tag gives the order. In Node.js it is the command <code>node app.js</code>. And with modules the runtime reads the first file, finds the names of others in it and fetches those too, before a single line runs.</p>
<p class="key">The runtime fetches the text and gives it to the engine. In an older CommonJS file Node.js first puts a function around the whole text.</p>
<h3>The envelope you did not see</h3>
<p>There are two kinds of JavaScript files in Node.js. The newer kind is the <b>ES module</b>, which uses <code>import</code>. The older one is <b>CommonJS</b>, which uses <code>require</code>. With the older one something odd happens. You can write <code>require("fs")</code> although nobody has declared a thing called <code>require</code>. Where does it come from.</p>
<p>Think of a guest who sits down in a restaurant and finds a plate, a glass, a napkin, a fork and a knife already on the table. He did not bring them. Somebody laid the table before he came.</p>
[[wrapper]]
<p>The first two lines of the output show the laid table. Node.js puts a function around your complete file. This function has five parameters: <code>exports</code>, <code>require</code>, <code>module</code>, <code>__filename</code> and <code>__dirname</code>. When your file runs, all five are already filled. The last line confirms it, because the wrapper function received 5 arguments.</p>
<p>In an ES module there is no such wrapper. That is why code copied from an old tutorial often fails with &ldquo;require is not defined&rdquo;. It is sitting at a table that has not been laid in this way.</p>
<div class="note">Big websites ship one or a few <b>bundled</b> files instead of hundreds of small ones. Bundlers such as Vite, esbuild and webpack join and shrink the files so the loading step takes fewer network trips.</div>
''', kw=['script loading', 'module wrapper', 'CommonJS', 'require', '__dirname', '__filename', 'ES module', 'type module', 'bundler', 'defer']),
    part('scanning', '🔤', 'Step 2: the scanner cuts text into tokens', '''
<h3>Reading without spaces</h3>
<p>Try to read this: &ldquo;thecatsitsonthemat&rdquo;. You manage it, because your eye cuts the row of letters into words. You did that without thinking about it. A computer has to do it as a step of its own. This first step is called <b>scanning</b>. The scanner goes through the characters from left to right and puts them together into the smallest pieces that mean something. These pieces are called <b>tokens</b>.</p>
<div class="tw"><table class="jt"><tr><th>Token kind</th><th>Examples from <code>let total = price * 2; // tax</code></th></tr>
<tr><td>Keyword</td><td><code>let</code></td></tr>
<tr><td>Identifier (name)</td><td><code>total</code>, <code>price</code></td></tr>
<tr><td>Punctuator (operator)</td><td><code>=</code>, <code>*</code>, <code>;</code></td></tr>
<tr><td>Literal</td><td><code>2</code>, and strings such as <code>"pen"</code></td></tr>
<tr><td>Thrown away</td><td>spaces, line breaks (it remembers where they were) and the comment <code>// tax</code></td></tr></table></div>
<p>In the line <code>let total = price * 2; // tax</code> there are seven tokens. The spaces and the comment are thrown away. They were for people. So you can write as many comments as you like without making the program slower.</p>
<p class="key">The scanner cuts the text into tokens, the smallest meaningful pieces, and always takes the longest piece that fits.</p>
<h3>Your own code on the conveyor belt</h3>
<div class="viz" data-viz="engine"></div>
<p>Here you can type your own lines. After you press the button, the animation leads exactly this code through all five steps: tokens, tree, names, bytecode, running. Begin with one line, such as <code>let a = 2 + 3</code>, and follow the 2 from left to right. Afterwards write something with a mistake in it and see at which station it falls off the belt.</p>
<h3>The greedy scanner</h3>
<p>The scanner has a simple habit: it takes as much as it can get. A child who is allowed to pick one biscuit takes the biggest. Usually this is right. <code>total</code> is one name and not a <code>to</code> followed by a <code>tal</code>. But now and then it leads to something surprising.</p>
[[scanner]]
<p>Look at the first three lines. In <code>1.toString()</code> the scanner sees the 1 and after it a dot. A number may contain a dot, as in 1.5, so it takes the dot too. Now it holds &ldquo;1.&rdquo; and next to it stands the word <code>toString</code>, which makes no sense there. Rejected. With two dots the first one belongs to the number and the second one starts the method. With a space the number ends earlier. Nobody writes such things in real code, but they are popular in quizzes, and now you can explain them instead of learning them by heart.</p>
<p>The fifth line shows a rule that you will meet more often. A name must not begin with a digit. After <code>let</code> the scanner finds a 2, begins to collect a number, and stumbles over the letter <code>f</code>.</p>
<div class="tip">Line breaks matter to the scanner because of <b>automatic semicolon insertion</b>. If a line ends where a statement could end, a semicolon is added. That is why <code>return</code> on its own line followed by an object returns <code>undefined</code> ({{ch:js-getting-started}} shows it).</div>
''', kw=['scanner', 'lexer', 'tokenizer', 'tokens', 'keyword', 'identifier', 'punctuator', 'literal', 'longest match', 'automatic semicolon insertion', 'ASI', 'numeric separator']),
    part('parsing', '🌳', 'Step 3: the parser builds a syntax tree', '''
<h3>The sentence that nobody can finish</h3>
<p>&ldquo;The dog bites the.&rdquo; You know at once that something is missing here. Every single word is correct, but the sentence does not work. So there are two different tests: are the words real, and do they form a sentence. The scanner has done the first one. The second one is the job of the <b>parser</b>.</p>
<p>While it checks, the parser builds a tree. It is called the <b>abstract syntax tree</b>, AST for short. In <code>price * qty + 40</code> the multiplication sits at the bottom and the addition above it. Whoever starts at the bottom works out the multiplication first. The old school rule about multiplication before addition is thus no longer a rule that somebody must remember. It is built into the shape of the tree.</p>
<p>If the sentence does not work, the parser refuses the whole file.</p>
[[syntax-stop]]
<p>In line 4 a closing bracket is missing. You might expect the first three lines to run. They do not. The parser works on the whole text before anything begins, like an inspector who looks at a bus before the journey starts. If the brakes are missing, the bus does not drive as far as the first corner. It stays in the yard.</p>
<p class="key">The parser checks the grammar of the whole file and builds a tree from it. A single grammar mistake means that nothing in the file runs.</p>
<h3>Forbidden although the grammar is right</h3>
<p>&ldquo;I will meet you yesterday&rdquo; is a proper sentence, and yet it is nonsense. The parser recognises some of these too. They are called <b>early errors</b>.</p>
[[lazy]]
<p>The first four pieces fall through before anything runs: the same name declared twice, a constant without a value, a <code>return</code> outside a function, a statement that strict mode forbids. The fifth piece is different. The word &ldquo;before&rdquo; is printed, so the program has started. Only then does it reach <code>missingFn()</code> and find out that this function does not exist. The parser could not know that. Maybe somebody would have created it in time.</p>
<p>This difference is useful every day. If there is no output at all, look for a mistake in the writing. If there is some output, look at the place where it stops.</p>
<h3>Skimming what is not needed yet</h3>
<p>Large web apps contain thousands of functions, and a visitor uses perhaps fifty of them. So V8 skims most functions at first. It checks only whether the sentences are complete and notes where each one stands. It reads a function properly when somebody calls it for the first time. You do the same with the manual of a washing machine. You leaf through it once, and you read page 34 when the thing starts to drip.</p>
<div class="qa-box">A spec file with one missing bracket fails with a SyntaxError and <b>zero</b> tests run, so the report may show "0 tests" instead of a red test. Run <code>node --check file.js</code> or your linter in CI to catch it before the test run starts.</div>
''', qa=True, qa_why='A single syntax error makes a whole spec file report zero tests, and knowing early errors helps you read the message fast.',
        kw=['parser', 'AST', 'abstract syntax tree', 'SyntaxError', 'early errors', 'lazy parsing', 'pre-parsing', 'IIFE', 'node --check', 'grammar']),
    part('creation', '🏗️', 'Step 4: scopes and the creation phase', '''
<h3>The seating plan before the wedding</h3>
<p>Before the guests arrive, somebody goes round the tables and puts out name cards. At this moment every chair has a name and nobody is sitting on it yet. When the first guest comes in, he can already see that there is a place for Aunt Rosa, even though Aunt Rosa is still in the car.</p>
<p>Before a piece of code runs, the engine does the same. It walks through once and lays out a card for every name that is declared. This is the <b>creation phase</b>. After that comes the <b>execution phase</b>, in which the lines are carried out one after the other and the chairs are filled.</p>
<ol class="steps">
<li><b>Creation phase.</b> The engine creates the scope and a slot for every name declared in it. Function declarations are created whole. <code>var</code> names start as <code>undefined</code>. <code>let</code>, <code>const</code> and <code>class</code> names exist but are <b>uninitialised</b>: reading them throws, which is called the <b>temporal dead zone</b> (TDZ). The value of <code>this</code> is decided here too.</li>
<li><b>Execution phase.</b> The code runs line by line, giving variables their values and calling functions. Each function call repeats both phases for that function.</li>
</ol>
<p>Not every card looks the same. Functions written with the word <code>function</code> are already seated with everything they have, so you can call them even above the place where they stand. A name with <code>var</code> has a card that says &ldquo;undefined&rdquo;. A name with <code>let</code> or <code>const</code> has a card with a red edge: do not touch before the guest is here. The time until then is called the <b>temporal dead zone</b>.</p>
<div class="viz" data-viz="lanes" data-k="creation"></div>
<p>Watch the column &ldquo;Global scope&rdquo; in the first step. All three names are there, although no line has run. Then watch how they change one after the other. The column &ldquo;Call stack&rdquo; in the middle shows how a new small table is set up as soon as <code>applyTax</code> is called.</p>
[[creation]]
<p>The output begins with <code>undefined function</code>. That is the answer to the first line, which asks for two names that are declared only further down. <code>total</code> exists but has no value yet. <code>applyTax</code> is complete. Then comes 118, the price with tax. Then the red card: <code>gst</code> was read before its line, and the error says so. At the end two calls of <code>greet</code> each get their own <code>msg</code>, and outside there is none, so <code>typeof msg</code> says <code>undefined</code>.</p>
<p class="key">Before code runs, the engine makes a place for every declared name. Functions are ready at once, var holds undefined, and let and const may not be read before their line.</p>
<p>People call this <b>hoisting</b>, as if the lines were pulled up. Nothing moves. The cards were put out earlier, and that is all. {{Ch:js-engine}} takes the subject further.</p>
<div class="tw"><table class="jt"><tr><th>Declaration</th><th>After the creation phase</th><th>Read before its line</th></tr>
<tr><td><code>function f() {}</code></td><td>the whole function</td><td>works</td></tr>
<tr><td><code>var x = 1</code></td><td><code>undefined</code></td><td>gives <code>undefined</code></td></tr>
<tr><td><code>let x = 1</code>, <code>const x = 1</code></td><td>uninitialised (TDZ)</td><td>ReferenceError</td></tr>
<tr><td><code>class A {}</code></td><td>uninitialised (TDZ)</td><td>ReferenceError</td></tr>
<tr><td><code>const f = () =&gt; {}</code></td><td>uninitialised (TDZ)</td><td>ReferenceError, so arrow helpers must be defined before use</td></tr></table></div>
<p>Use the table as a reference. For daily work one habit is enough: declare first, use afterwards. Then none of the rows can surprise you.</p>
''', kw=['execution context', 'creation phase', 'execution phase', 'hoisting', 'temporal dead zone', 'TDZ', 'var', 'let', 'const', 'function declaration', 'global execution context']),
    part('bytecode', '⚙️', 'Step 5: Ignition turns the tree into bytecode', '''
<h3>From a story to a list of hand movements</h3>
<p>&ldquo;Make tea&rdquo; is an instruction for a person. For a machine you would have to write: take the kettle, open the tap, wait seven seconds, close the tap. Each step is tiny and leaves nothing open.</p>
<p>The tree of the parser is still a story. V8 has a part named <b>Ignition</b>, which turns it into such a list of tiny steps. The list is called <b>bytecode</b>. It is not yet the language of the processor, but it is so simple that Ignition can work through it quickly. The great advantage is the short preparation. The program can begin at once.</p>
<p>You can ask Node.js to show the list for a function.</p>
[[bytecode]]
<p>This looks forbidding, and you never have to write it. But go through it once with a finger on the line. Ignition has one hand in which it holds the current value. This hand is called the <b>accumulator</b>. On the table in front of it there are a few bowls, called registers, in which it can put something down.</p>
<div class="tw"><table class="jt"><tr><th>Instruction</th><th>Meaning in plain words</th></tr>
<tr><td><code>Ldar a1</code></td><td>Load argument 1 (<code>rate</code>) into the accumulator</td></tr>
<tr><td><code>Mul a0, FBV[0]</code></td><td>Multiply argument 0 (<code>price</code>) by the accumulator. <code>FBV[0]</code> is a feedback slot where V8 writes down the types it saw</td></tr>
<tr><td><code>Star0</code></td><td>Store the accumulator in register r0 (that is <code>tax</code>)</td></tr>
<tr><td><code>Ldar r0</code></td><td>Load r0 back into the accumulator</td></tr>
<tr><td><code>Add a0, FBV[1]</code></td><td>Add <code>price</code> to it, and record the types in feedback slot 1</td></tr>
<tr><td><code>Return</code></td><td>Give the accumulator back to the caller</td></tr></table></div>
<p>With the numbers from the example: take 0.18 in your hand. Multiply it by 100, now you hold 18. Put the 18 into bowl r0. Take it out again. Add 100, now you hold 118. Hand it over. You have just run a program like a machine.</p>
<p class="key">Ignition translates the tree into bytecode, a list of tiny steps, and runs it at once. While doing so it notes which kinds of values it has seen.</p>
<p>You may wonder why the 18 is put down and picked up again at once. An experienced person would skip that. Ignition works quickly and without polish, because it is supposed to start immediately. The polishing comes later, from somebody else.</p>
<p>For that somebody it leaves notes. In the list there are two places called <code>FBV[0]</code> and <code>FBV[1]</code>. These are <b>feedback slots</b>. A waitress in a café makes such notes too: table four, always espresso. After two weeks she brings the espresso without asking. Ignition writes down: in this multiplication, always whole numbers. What happens with these notes you will see in the part after the next one.</p>
<div class="note">The exact bytecode changes between V8 versions, and the flag is a debugging tool, not something to use in production. The numbers on the left are positions in the source text, which is how a stack trace knows your line and column.</div>
''', kw=['bytecode', 'Ignition', 'interpreter', 'accumulator', 'register machine', 'feedback vector', 'type feedback', '--print-bytecode', 'Ldar', 'Star']),
    part('execution', '📚', 'Step 6: running: the call stack, the heap and garbage collection', '''
<h3>The pile of plates and the big cupboard</h3>
<p>In the kitchen of a guest house in Ronda there are two places for things. Next to the sink stands a pile of plates. You put one on top, and you take the top one away. You never pull one out from the middle. On the wall there is a big cupboard with numbered shelves. Large things stand there, and on a slip of paper you note: &ldquo;soup pot, shelf 1&rdquo;.</p>
<p>The engine has the same two places. The pile is the <b>call stack</b>. The cupboard is the <b>heap</b>.</p>
<ul>
<li>The <b>call stack</b> holds one <b>frame</b> for every function that has started and not yet returned: its arguments, its local variables and where to go back to. It is small and very fast. Too many nested calls give <code>RangeError: Maximum call stack size exceeded</code>.</li>
<li>The <b>heap</b> holds objects, arrays, functions and long strings. Variables keep a <b>reference</b> (an address) to them. Copying the variable copies the reference, so two names can share one object.</li>
</ul>
<p>Every call of a function puts a plate on the pile, and every <code>return</code> takes one away. Small values such as numbers lie directly on the plate. Lists and objects stand in the cupboard, and on the plate there is only the slip with the shelf number.</p>
<div class="viz" data-viz="lanes" data-k="stackheap"></div>
<p>Pay attention to the moment when <code>copy = order</code> runs. In the column &ldquo;Heap&rdquo; nothing is added. Only a second slip of paper appears that says the same shelf. When <code>copy.id</code> becomes 8 afterwards, the object behind both slips has changed, and <code>order.id</code> is 8 as well.</p>
[[stack-heap]]
<p>The first line of the output confirms it: <code>8 2 5 true</code>. The object was shared, so 8. The number <code>qty</code> was copied, so it stayed at 2 while the copy became 5. The last word says that both names lead to the same shelf.</p>
<p>The second line comes from a function that calls itself until the pile falls over. In this run more than 5,000 plates fitted. Then the engine reports <code>Maximum call stack size exceeded</code>. In practice this almost always means that a function calls itself and nobody told it when to stop.</p>
<p class="key">Function calls lie on the call stack, objects stand on the heap. A variable with an object holds only the way to it, so two names can lead to one object.</p>
<h3>Who clears the cupboard</h3>
<p>Nobody in your program ever says &ldquo;throw this pot away&rdquo;. There is a cleaner who does it, the <b>garbage collector</b>. She has a simple rule. She starts with all the slips that are lying on the pile and follows each one to its shelf. If there is another slip in the pot there, she follows that too. Everything she reaches stays. The rest goes.</p>
[[gc-weak]]
<p>The program fills a cart with a hundred thousand entries and looks at it through a <code>WeakRef</code>. That is like a photograph of the shelf: it does not count as a slip. As long as <code>cart</code> leads to it, the object is there. Then <code>cart</code> is set to <code>null</code>, the last slip is gone, and after the cleaning the photograph shows an empty shelf, <code>undefined</code>.</p>
<p>New objects first go on a small shelf near the door, which is cleaned very often. Most of them are needed only for a moment. What is still there after a few rounds moves to the back, where she comes by less often. That is why the pauses are so short that you hardly ever notice them.</p>
<div class="qa-box">A memory leak in JavaScript means something still <b>reaches</b> an object you no longer need: a global array that keeps growing, a listener that was never removed, or a cache with no limit. In long UI test runs, watch the memory graph in Chrome DevTools or compare two heap snapshots ({{ch:js-expert}}).</div>
''', qa=True, qa_why='Reference copies explain test data that changes between tests, and reachability explains memory leaks in long test runs.',
        kw=['call stack', 'stack frame', 'heap', 'reference', 'primitive', 'copy by value', 'shared object', 'garbage collection', 'roots', 'reachability', 'young generation', 'old generation', 'Orinoco', 'WeakRef', 'memory leak', 'Maximum call stack size exceeded']),
    part('jit', '🚀', 'Step 7: hot code gets compiled: Sparkplug, Maglev and TurboFan', '''
<h3>The postman on his fourth week</h3>
<p>In his first week a new postman reads every house number. In the second week he knows the street. In the fourth week he walks in the dark, his hand finds the letterbox by itself, and he takes half the time. Then somebody moves house, and there is a wall where the letterbox was. He stops, takes out the list, and reads house numbers again. No letter is lost. He is only slower for a while.</p>
<p>V8 treats your functions like this. Whatever runs once is simply interpreted. Whatever runs often is translated into real machine code, while the program is running. This is <b>just in time compilation</b>, JIT for short. There are three translators, and each one takes more time and delivers something faster.</p>
<div class="tw"><table class="jt"><tr><th>Tier</th><th>Used for</th><th>How it works</th></tr>
<tr><td>Ignition</td><td>Everything, at first</td><td>Interprets bytecode and collects type feedback</td></tr>
<tr><td>Sparkplug</td><td>Functions that are warm</td><td>Turns bytecode into machine code almost one to one, no optimisation</td></tr>
<tr><td>Maglev</td><td>Functions that are hot</td><td>Uses the feedback to make good machine code quickly</td></tr>
<tr><td>TurboFan</td><td>The hottest code, such as tight loops</td><td>Uses the feedback to make the fastest code, and takes the longest to compile</td></tr></table></div>
<p>Why not take the best translator for everything. Because the translation costs time too. Nobody has a tailor-made suit made for one carnival party. For a function that runs once, reading the list is the fastest way.</p>
<p class="key">Functions that run often are translated into fast machine code. The translation relies on guesses about the types, and when a guess is wrong V8 goes back to the bytecode without any wrong result.</p>
<h3>Watching V8 at work</h3>
<p>The fast version is fast because it leaves questions out. The notes from Ignition say: always small whole numbers. So TurboFan builds a version only for small whole numbers. If something else arrives, the guess was wrong, and V8 <b>deoptimises</b>. This is the wall where the letterbox was.</p>
[[jit]]
<p>These lines are real. The function is called a hundred thousand times. V8 first says &ldquo;hot and stable&rdquo;, then Maglev translates, then TurboFan. After that comes <code>4900000</code>, the sum. Now a text sneaks in, <code>"12"</code> instead of 12. V8 reports <code>DEOPTIMISE</code> with the reason &ldquo;not a Smi&rdquo;. Smi stands for small integer. And the answer is still right, 24. Then the climb begins again.</p>
<p>For a page with thirty items in the cart none of this matters. It matters where a function runs millions of times, for example when a log file is read or a chart is drawn. There it helps to always hand the same kind of value to a function. And it also explains why a speed measurement with three runs says nothing. The postman was still in his first week.</p>
<div class="tip">Firefox and Safari use the same idea with different names. SpiderMonkey has a baseline interpreter, a baseline compiler and the Warp optimiser. JavaScriptCore has LLInt, Baseline, DFG and FTL.</div>
''', kw=['JIT', 'just in time', 'Sparkplug', 'Maglev', 'TurboFan', 'machine code', 'optimisation', 'deoptimisation', 'deopt', 'type feedback', 'hot function', '--trace-opt', '--trace-deopt', 'SpiderMonkey Warp', 'JavaScriptCore FTL']),
    part('runtime', '🔄', 'Step 8: the runtime, Web APIs and the event loop', '''
<h3>The dentist with one chair</h3>
<p>A dentist has one chair. She can treat one person at a time. Yet she does not stand idle while an X-ray is being developed. An assistant takes care of that in the next room, and when the picture is ready, he puts it in a tray. As soon as the chair is free, she takes the next thing from the tray.</p>
<p>JavaScript has one chair, the <b>call stack</b>. The assistants are the runtime. When you call <code>setTimeout</code> or <code>fetch</code>, you hand over the waiting and carry on at once. When the waiting is over, a function is put into a tray. The one who looks into the tray again and again is called the <b>event loop</b>.</p>
<p>There are two trays, and this is the part that surprises people. One is for small urgent things that belong to the treatment just finished: this is the <b>microtask queue</b>, where promises go. The other is for ordinary appointments: the <b>task queue</b>, where timers and clicks go. Before the next appointment begins, the urgent tray is always emptied completely.</p>
<ol class="steps">
<li>The <b>call stack</b> runs the current job until it is empty.</li>
<li>Then the <b>microtask queue</b> is emptied completely: promise callbacks, <code>await</code> continuations and <code>queueMicrotask</code>.</li>
<li>Then the event loop takes <b>one</b> task from the <b>task queue</b>: a timer, a click, a network response. Then back to step 2.</li>
<li>Between tasks, the browser may repaint the screen, roughly every 16 ms on a 60 Hz display.</li>
</ol>
<div class="viz" data-viz="loopsim"></div>
<p>Write a few lines here with <code>console.log</code>, <code>setTimeout</code> and <code>Promise.resolve().then</code>. Before you press Play, note on paper which order you expect. This one minute with a pencil teaches you more than ten explanations.</p>
[[loop]]
<p>A and D are ordinary lines and come first. Then the chair is free. In the urgent tray lies C, in the other B, although B was placed there earlier and with a waiting time of 0. So C comes, then B. After E something interesting happens: E puts F into the urgent tray, and although G has been waiting for a long time, F goes first.</p>
<p class="key">One thread does one thing at a time and the runtime does the waiting. After each task all promise callbacks run before the next timer or click gets its turn.</p>
<p>Node.js divides the ordinary tray further, into timers, input and output, and others. {{Ch:js-engine}} shows that, and {{ch:js-async}} deals with promises in full.</p>
<div class="qa-box">This order is why a test that forgets an <code>await</code> can finish and report "passed" before the check inside a <code>.then</code> has even run. It is also why Playwright's auto waiting works: it keeps giving the page turns of the event loop until the element is ready.</div>
''', qa=True, qa_why='The event loop explains missing await bugs, log orders and why fixed sleeps make tests slow and flaky.',
        kw=['event loop', 'call stack', 'Web APIs', 'libuv', 'task queue', 'macrotask', 'callback queue', 'microtask queue', 'setTimeout', 'Promise then', 'queueMicrotask', 'single thread', 'non blocking', 'rendering']),
    part('modules', '📦', 'Modules: load, link, then evaluate', '''
<h3>First the guest list, then the cooking</h3>
<p>Whoever plans a large meal with four families first asks: who brings what. Only when it is clear that somebody brings the salad and nobody has promised a dessert that does not exist does the cooking begin. And it begins with whatever the others need. The sauce comes before the dish on which it is poured.</p>
<p>Modern JavaScript files are such families. Each one says with <code>export</code> what it brings and with <code>import</code> what it needs. Before anything runs, the engine goes through three phases.</p>
<ol class="steps">
<li><b>Construction</b>: find, download and parse the entry file, read its <code>import</code> lines, then do the same for every imported file. No code runs yet.</li>
<li><b>Linking</b>: connect every <code>import</code> to the matching <code>export</code>. A misspelled export name fails here, before any code runs.</li>
<li><b>Evaluation</b>: run each module body once, dependencies first. A module imported by many files still runs only once.</li>
</ol>
<p>The second phase saves you a lot of trouble. If you import something called <code>bumb</code> and the other file only offers <code>bump</code>, the program does not start at all. You do not find out on the third page of a form.</p>
[[modules]]
<p>Go through the output with the picture of the meal. <code>main.mjs</code> needs <code>price.mjs</code>, and that needs <code>logger.mjs</code>. So the logger runs first. It is needed twice, but the salad is made only once. Then comes price, and only at the end the file you actually started, although its line &ldquo;main.mjs body runs last&rdquo; stands at the very top.</p>
<p class="key">Modules are first all loaded, then connected, and only then run, with the dependencies first. Each one runs once, and an import is a live view of the other file&rsquo;s variable.</p>
<p>The second surprise is the last line. <code>price</code> was 100, somebody called <code>bump()</code>, and now it is 110, in this file too. An import is not a photograph of the value. It is a window into the other room. With the older <code>require</code> it is different. There the file is run at the moment when the line is reached, and you get whatever lies in <code>module.exports</code> then.</p>
<div class="note">Top level <code>await</code> fits into the evaluation phase: a module that awaits pauses its own evaluation and the modules that depend on it, while other branches of the graph carry on.</div>
''', kw=['ES modules', 'module graph', 'construction', 'linking', 'evaluation', 'live binding', 'import hoisting', 'module runs once', 'top level await', 'CommonJS vs ESM']),
    part('scenario', '🎬', 'Real world scenario: a frozen page on sale day', '''
<h3>A cash desk with a very long bill</h3>
<p>In a supermarket there is one cash desk open, and a man with four full trolleys is standing at it. Behind him waits a girl with a single bottle of water. Her purchase takes three seconds. She waits eleven minutes. The cashier has done nothing wrong and is not slow. The trolleys simply form one single, unbroken job.</p>
<div class="scenario"><b>The situation</b>During a big sale, users report that the "Apply coupon" button does nothing for half a second after the cart loads. The code has no errors. A tester records the problem and a developer measures it.</div>
<p>Now you can explain this without having seen the code. The button is not broken. The click lies in the tray, and the chair is occupied. As long as the call stack is not empty, the event loop can neither handle a click nor let the browser paint.</p>
[[scenario]]
<p><code>heavyWork</code> keeps the thread busy for a given time. <code>measure</code> sets a timer for 50 milliseconds and checks how late it is. It is the girl with the bottle. In the first measurement 400 milliseconds of work stand in one piece, and the timer is more than 200 milliseconds late: <code>true</code>. In the second measurement it is the same amount of work, cut into 20 pieces of 20 milliseconds. After each piece the program gives the desk free for a moment. The timer gets its turn: <code>false</code>.</p>
<p>Nothing has become faster. The work still takes 400 milliseconds. But the girl is let in between two trolleys, and she goes home happy.</p>
<h3>A second example: the ferry list in Korčula</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marin works for a small ferry company in Korčula and has built a page on which passengers book a place for their car. On Friday evenings the page checks all 3,000 bookings of the weekend as soon as it opens. His colleague Lucija rings him up: &ldquo;The field for the number plate does not take my letters. I type and nothing comes, and then five letters come at once.&rdquo;</p>
<p>Marin looks for a mistake in the field. He finds none. Then he remembers the one desk. He opens the performance panel, reloads the page and sees a long red bar, 620 milliseconds, with the name <code>checkBookings</code>. During this bar the browser collected Lucija&rsquo;s letters in the tray, and afterwards it wrote them all at once.</p>
<p>He divides the check into groups of 100 bookings and gives the browser a turn after each group. That makes 30 groups of about 20 milliseconds each. The check still takes a little over half a second. But when Lucija types, no letter waits longer than one group. She writes back: &ldquo;Now it feels normal.&rdquo; She does not say fast. She says normal, and that is the right word.</p>
<h3>A wrong belief: the page is slow, so the server is slow</h3>
<p>When something is stuck, most people blame the internet or the server. In both stories the server had long since answered. The work was done on the visitor&rsquo;s own device, in the one thread that is also supposed to react to the finger. You can tell the difference quickly. If the page still scrolls and only the data is missing, it is waiting for the network. If nothing moves at all, not even a button under your finger, the chair is occupied.</p>
<p>For very heavy work there is a second possibility: a Web Worker, which is a second thread with a chair of its own. {{Ch:js-expert}} shows it.</p>
<p class="key">A long calculation keeps the only thread busy, so clicks and painting have to wait. Cut the work into small pieces or move it to a worker.</p>
<div class="qa-box">Lighthouse and the Performance panel in DevTools mark any task over 50 ms as a <b>long task</b>, and the Interaction to Next Paint (INP) metric shows how long users waited after a tap. Both are good evidence to attach to a bug report about a slow page.</div>
<h3>What you should take with you</h3>
<p>A program travels a long way before the first letter appears on the screen. The runtime brings the text. The scanner cuts it up, the parser checks it and builds a tree, and every name gets its place. Ignition starts at once and takes notes, and with the help of these notes the busy functions become faster and faster. All the while there is only one chair, and everything that has to wait does its waiting outside.</p>
<p>You do not have to know the names Maglev and Ignition by heart. What you need in daily life are three questions. Did the file start at all. In which tray is my function waiting. And who is occupying the chair right now.</p>
<p>Something for today: write four lines into the event loop simulator above, two with <code>setTimeout</code>, one with a promise and one ordinary <code>console.log</code>, in an order of your choice. Write down the result you expect, then press Play. If you were wrong, find out which tray you forgot.</p>
''', qa=True, qa_why='Long tasks are a common cause of slow, flaky UI tests and of performance bugs that testers report.',
        kw=['long task', 'blocking the event loop', 'responsive UI', 'chunking', 'setTimeout 0', 'scheduler.yield', 'Web Worker', 'INP', 'Interaction to Next Paint', 'Lighthouse', 'performance bug']),
]

INFO = {'title': 'From text to output in eight steps', 'panels': [
    panel([['e', '📥'], ['t', 'load → scan → parse', {'b': 1}]], 'Read and check', 'The text becomes tokens, then a tree.', 'One syntax error and nothing runs.'),
    panel([['e', '🏗️'], ['t', 'var = undefined, let = TDZ', {'b': 1}]], 'Set up names', 'The creation phase makes every slot first.', 'That is all hoisting really is.'),
    panel([['e', '⚙️'], ['t', 'Ignition → Maglev → TurboFan', {'b': 1}]], 'Run, then speed up', 'Bytecode starts quickly.', 'Hot code is compiled using the types it saw.'),
    panel([['e', '🔄'], ['t', 'stack → microtasks → task', {'b': 1}]], 'Wait without blocking', 'The runtime waits, the loop runs callbacks.', 'One job at a time, on one thread.')],
    'remember': 'The engine reads all of the file before running it, runs it as bytecode, makes hot code faster with guesses, and leaves the waiting to the runtime.'}

REAL = [
    ['🛒', 'A sale day freeze', 'A cart calculation blocked the main thread for 400 ms, so taps did nothing. Splitting the work into chunks fixed it without any server change.'],
    ['🧪', 'Zero tests ran', 'A CI job reported "0 tests" after a merge. One missing bracket in a shared helper made every spec that imported it fail to parse.'],
    ['📈', 'A slow log parser', 'A function that sometimes got numbers and sometimes strings kept deoptimising. Converting the input once at the start made it several times faster.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter follows one JavaScript program from a text file to the output: loading, scanning, parsing, the creation phase, bytecode, running, optimising and the event loop.',
        'यह अध्याय एक JavaScript program को text file से output तक ले जाता है: loading, scanning, parsing, creation phase, bytecode, चलना, optimising और event loop।',
        'ಈ ಅಧ್ಯಾಯ ಒಂದು JavaScript program ಅನ್ನು text file ನಿಂದ output ವರೆಗೆ ತೋರಿಸುತ್ತದೆ: loading, scanning, parsing, creation phase, bytecode, ಓಡುವುದು, optimising ಮತ್ತು event loop.',
        'ଏହି ଅଧ୍ୟାୟ ଗୋଟିଏ JavaScript program କୁ text file ରୁ output ପର୍ଯ୍ୟନ୍ତ ଦେଖାଏ: loading, scanning, parsing, creation phase, bytecode, ଚାଲିବା, optimising ଓ event loop।',
        'يتبع هذا الفصل برنامج JavaScript من ملف نصي حتى الناتج: التحميل والمسح والتحليل ومرحلة الإنشاء والبايت كود والتشغيل والتحسين وحلقة الأحداث.',
        'Dieses Kapitel folgt einem JavaScript-Programm von der Textdatei bis zur Ausgabe: Laden, Scannen, Parsen, Erstellungsphase, Bytecode, Ausführen, Optimieren und Event Loop.'),
    say('big-picture', 'The big picture', 'The engine understands the language. The runtime, such as Chrome or Node.js, loads files and adds timers, the network and the page. Java compiles first with javac, JavaScript is compiled by the engine while it loads.',
        'Engine भाषा समझता है। Runtime, जैसे Chrome या Node.js, files load करता है और timers, network और page देता है। Java पहले javac से compile होता है, JavaScript को engine load करते समय compile करता है।',
        'Engine ಭಾಷೆಯನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳುತ್ತದೆ. Chrome ಅಥವಾ Node.js ನಂತಹ runtime files load ಮಾಡಿ timers, network ಮತ್ತು page ಕೊಡುತ್ತದೆ. Java ಮೊದಲು javac ನಿಂದ compile ಆಗುತ್ತದೆ.',
        'Engine ଭାଷା ବୁଝେ। Chrome କିମ୍ବା Node.js ପରି runtime files load କରେ ଓ timers, network ଓ page ଦିଏ। Java ପ୍ରଥମେ javac ରେ compile ହୁଏ।',
        'المحرك يفهم اللغة، وبيئة التشغيل مثل Chrome أو Node.js تحمّل الملفات وتضيف المؤقتات والشبكة والصفحة. تُترجم Java أولًا بـ javac، أما JavaScript فيترجمها المحرك أثناء التحميل.',
        'Die Engine versteht die Sprache. Die Laufzeit, etwa Chrome oder Node.js, lädt Dateien und liefert Timer, Netzwerk und Seite. Java wird vorher mit javac kompiliert, JavaScript beim Laden.'),
    say('loading', 'Loading', 'The runtime loads the text. A browser downloads it, Node.js reads it from disk, and a CommonJS file is wrapped in a function that provides require and module.',
        'Runtime text load करता है। Browser उसे download करता है, Node.js disk से पढ़ता है, और CommonJS file एक function में लपेटी जाती है जो require और module देता है।',
        'Runtime text load ಮಾಡುತ್ತದೆ. Browser download ಮಾಡುತ್ತದೆ, Node.js disk ನಿಂದ ಓದುತ್ತದೆ, CommonJS file ಒಂದು function ನಲ್ಲಿ ಸುತ್ತಲಾಗುತ್ತದೆ.',
        'Runtime text load କରେ। Browser download କରେ, Node.js disk ରୁ ପଢ଼େ, CommonJS file ଗୋଟିଏ function ରେ ଘୋଡ଼ା ହୁଏ।',
        'بيئة التشغيل تحمّل النص. المتصفح ينزّله وNode.js يقرأه من القرص، وملف CommonJS يُلف داخل دالة توفر require وmodule.',
        'Die Laufzeit lädt den Text. Ein Browser lädt ihn herunter, Node.js liest ihn von der Platte, und eine CommonJS-Datei wird in eine Funktion mit require und module gepackt.'),
    say('scanning', 'Scanning', 'The scanner reads characters and makes tokens such as keywords, names, numbers and symbols. It always takes the longest token it can, and it drops spaces and comments.',
        'Scanner characters पढ़कर tokens बनाता है, जैसे keywords, names, numbers और symbols। वह हमेशा सबसे लंबा token लेता है और spaces और comments छोड़ देता है।',
        'Scanner characters ಓದಿ keywords, names, numbers ಮತ್ತು symbols ನಂತಹ tokens ಮಾಡುತ್ತದೆ. ಅದು ಉದ್ದದ token ತೆಗೆದುಕೊಳ್ಳುತ್ತದೆ.',
        'Scanner characters ପଢ଼ି keywords, names, numbers ଓ symbols ପରି tokens ତିଆରି କରେ। ଏହା ସବୁଠାରୁ ଲମ୍ବା token ନିଏ।',
        'الماسح يقرأ الحروف ويصنع رموزًا مثل الكلمات المحجوزة والأسماء والأرقام والعلامات، ويأخذ دائمًا أطول رمز ممكن ويترك المسافات والتعليقات.',
        'Der Scanner liest Zeichen und bildet Tokens wie Schlüsselwörter, Namen, Zahlen und Zeichen. Er nimmt immer das längste Token und verwirft Leerzeichen und Kommentare.'),
    say('parsing', 'Parsing', 'The parser turns tokens into a syntax tree. One syntax error, or an early error such as declaring let twice, rejects the whole file, so not even line one runs.',
        'Parser tokens को syntax tree में बदलता है। एक syntax error, या let को दो बार declare करने जैसा early error, पूरी file रोक देता है, इसलिए पहली line भी नहीं चलती।',
        'Parser tokens ಅನ್ನು syntax tree ಆಗಿ ಮಾಡುತ್ತದೆ. ಒಂದು syntax error ಇಡೀ file ತಡೆಯುತ್ತದೆ, ಮೊದಲ ಸಾಲು ಕೂಡ ಓಡುವುದಿಲ್ಲ.',
        'Parser tokens କୁ syntax tree କରେ। ଗୋଟିଏ syntax error ପୂରା file ରୋକେ, ପ୍ରଥମ ଧାଡ଼ି ମଧ୍ୟ ଚାଲେ ନାହିଁ।',
        'المحلل يحول الرموز إلى شجرة بناء. خطأ نحوي واحد أو خطأ مبكر مثل تعريف let مرتين يرفض الملف كله، فلا يعمل حتى السطر الأول.',
        'Der Parser macht aus Tokens einen Syntaxbaum. Ein Syntaxfehler oder ein früher Fehler wie zweimal let lehnt die ganze Datei ab, nicht einmal Zeile eins läuft.'),
    say('creation', 'Creation phase', 'Before running, the engine makes a slot for every name. Functions are ready, var is undefined, and let, const and class stay uninitialised in the temporal dead zone.',
        'चलने से पहले engine हर नाम के लिए जगह बनाता है। Functions तैयार रहते हैं, var undefined होता है, और let, const और class temporal dead zone में रहते हैं।',
        'ಓಡುವ ಮೊದಲು engine ಪ್ರತಿ ಹೆಸರಿಗೆ ಜಾಗ ಮಾಡುತ್ತದೆ. Functions ಸಿದ್ಧ, var undefined, let const class TDZ ನಲ್ಲಿ.',
        'ଚାଲିବା ପୂର୍ବରୁ engine ପ୍ରତ୍ୟେକ ନାମ ପାଇଁ ସ୍ଥାନ କରେ। Functions ପ୍ରସ୍ତୁତ, var undefined, let const class TDZ ରେ।',
        'قبل التشغيل يصنع المحرك مكانًا لكل اسم. الدوال جاهزة وvar قيمته undefined، أما let وconst وclass فتبقى غير مهيأة في المنطقة الميتة مؤقتًا.',
        'Vor dem Start legt die Engine für jeden Namen einen Platz an. Funktionen sind fertig, var ist undefined, let, const und class bleiben in der TDZ.'),
    say('bytecode', 'Bytecode', 'Ignition turns the tree into short bytecode instructions that use an accumulator register, and it records which types each line sees in feedback slots.',
        'Ignition tree को छोटे bytecode instructions में बदलता है जो accumulator register इस्तेमाल करते हैं, और feedback slots में लिखता है कि हर line ने कौन से types देखे।',
        'Ignition tree ಅನ್ನು accumulator ಬಳಸುವ ಸಣ್ಣ bytecode instructions ಆಗಿ ಮಾಡುತ್ತದೆ ಮತ್ತು types ಅನ್ನು feedback slots ನಲ್ಲಿ ಬರೆಯುತ್ತದೆ.',
        'Ignition tree କୁ accumulator ବ୍ୟବହାର କରୁଥିବା ଛୋଟ bytecode instructions କରେ ଓ types କୁ feedback slots ରେ ଲେଖେ।',
        'يحول Ignition الشجرة إلى تعليمات بايت كود قصيرة تستخدم سجل التجميع، ويسجل في خانات التغذية الراجعة أنواع القيم التي يراها كل سطر.',
        'Ignition macht aus dem Baum kurze Bytecode-Befehle mit einem Akkumulator und notiert in Feedback-Slots, welche Typen jede Zeile sieht.'),
    say('execution', 'Stack and heap', 'Each call gets a frame on the call stack. Objects live on the heap and variables hold references to them. The garbage collector frees objects nothing can reach.',
        'हर call को call stack पर एक frame मिलता है। Objects heap पर रहते हैं और variables उनका reference रखते हैं। Garbage collector उन objects को हटाता है जिन तक कोई नहीं पहुँचता।',
        'ಪ್ರತಿ call ಗೆ call stack ನಲ್ಲಿ frame. Objects heap ನಲ್ಲಿ, variables reference ಹಿಡಿಯುತ್ತವೆ. ತಲುಪಲಾಗದ objects ಅನ್ನು garbage collector ತೆಗೆಯುತ್ತದೆ.',
        'ପ୍ରତ୍ୟେକ call ପାଇଁ call stack ରେ frame। Objects heap ରେ, variables reference ରଖନ୍ତି। ପହଞ୍ଚି ନ ହେଉଥିବା objects କୁ garbage collector ହଟାଏ।',
        'كل استدعاء يأخذ إطارًا على مكدس الاستدعاءات. الكائنات تعيش في الكومة والمتغيرات تحمل مراجع إليها، وجامع المهملات يحرر ما لا يمكن الوصول إليه.',
        'Jeder Aufruf bekommt einen Rahmen auf dem Stack. Objekte liegen im Heap, Variablen halten Referenzen. Der Garbage Collector gibt Unerreichbares frei.'),
    say('jit', 'JIT tiers', 'Warm functions go to Sparkplug, hot ones to Maglev and the hottest to TurboFan. If a type guess breaks, V8 deoptimises and the bytecode takes over again.',
        'Warm functions Sparkplug में, hot functions Maglev में और सबसे hot TurboFan में जाते हैं। Type का अनुमान गलत हो तो V8 deoptimise करता है और bytecode फिर चलता है।',
        'Warm functions Sparkplug ಗೆ, hot functions Maglev ಗೆ, ಅತಿ hot TurboFan ಗೆ. Type ಊಹೆ ತಪ್ಪಾದರೆ V8 deoptimise ಮಾಡುತ್ತದೆ.',
        'Warm functions Sparkplug କୁ, hot functions Maglev କୁ, ସବୁଠାରୁ hot TurboFan କୁ। Type ଅନୁମାନ ଭୁଲ ହେଲେ V8 deoptimise କରେ।',
        'الدوال الدافئة تذهب إلى Sparkplug والساخنة إلى Maglev والأشد سخونة إلى TurboFan. إذا خاب تخمين النوع يلغي V8 التحسين ويعود البايت كود للعمل.',
        'Warme Funktionen gehen zu Sparkplug, heiße zu Maglev, die heißesten zu TurboFan. Bricht eine Typannahme, deoptimiert V8 und der Bytecode übernimmt.'),
    say('runtime', 'Event loop', 'Waiting is done by the runtime. When the call stack is empty, the event loop runs every microtask, then one task such as a timer or a click, and repeats.',
        'इंतज़ार runtime करता है। Call stack खाली होने पर event loop सारे microtasks चलाता है, फिर एक task जैसे timer या click, और फिर दोहराता है।',
        'ಕಾಯುವುದನ್ನು runtime ಮಾಡುತ್ತದೆ. Stack ಖಾಲಿಯಾದಾಗ event loop ಎಲ್ಲಾ microtasks, ನಂತರ ಒಂದು task ಓಡಿಸುತ್ತದೆ.',
        'ଅପେକ୍ଷା runtime କରେ। Stack ଖାଲି ହେଲେ event loop ସବୁ microtasks, ତାପରେ ଗୋଟିଏ task ଚଲାଏ।',
        'الانتظار تقوم به بيئة التشغيل. عندما يفرغ المكدس تنفذ حلقة الأحداث كل المهام الدقيقة ثم مهمة واحدة مثل مؤقت أو نقرة، وتكرر ذلك.',
        'Das Warten übernimmt die Laufzeit. Ist der Stack leer, führt die Event Loop alle Microtasks aus, dann eine Aufgabe wie einen Timer oder Klick, und wiederholt das.'),
    say('modules', 'Modules', 'Modules are found and parsed first, then linked, then evaluated with dependencies first. Each module runs once, and imports are live bindings.',
        'Modules पहले ढूँढे और parse किए जाते हैं, फिर link, फिर dependencies पहले evaluate होती हैं। हर module एक बार चलता है और imports live bindings होते हैं।',
        'Modules ಮೊದಲು parse, ನಂತರ link, ನಂತರ dependencies ಮೊದಲು evaluate ಆಗುತ್ತವೆ. ಪ್ರತಿ module ಒಮ್ಮೆ ಓಡುತ್ತದೆ.',
        'Modules ପ୍ରଥମେ parse, ତାପରେ link, ତାପରେ dependencies ପ୍ରଥମେ evaluate ହୁଏ। ପ୍ରତ୍ୟେକ module ଥରେ ଚାଲେ।',
        'تُكتشف الوحدات وتُحلل أولًا ثم تُربط ثم تُقيّم بدءًا بالاعتماديات. كل وحدة تعمل مرة واحدة، والاستيرادات روابط حية.',
        'Module werden zuerst gefunden und geparst, dann verknüpft, dann ausgewertet, Abhängigkeiten zuerst. Jedes Modul läuft einmal, Importe sind lebende Bindungen.'),
    say('scenario', 'Scenario', 'A long synchronous job blocked the event loop, so taps did nothing. Splitting it into chunks with a pause between them kept the page responsive.',
        'एक लंबे synchronous काम ने event loop रोक दिया, इसलिए taps काम नहीं कर रहे थे। उसे टुकड़ों में बाँटने से page फिर जल्दी जवाब देने लगा।',
        'ಉದ್ದ synchronous ಕೆಲಸ event loop ತಡೆಯಿತು. ಅದನ್ನು ತುಂಡುಗಳಾಗಿ ಮಾಡಿದಾಗ page ಮತ್ತೆ ಸ್ಪಂದಿಸಿತು.',
        'ଲମ୍ବା synchronous କାମ event loop ରୋକିଲା। ଏହାକୁ ଖଣ୍ଡ କଲାରୁ page ପୁଣି ସାଡ଼ା ଦେଲା।',
        'عمل متزامن طويل أوقف حلقة الأحداث فلم تستجب النقرات، وتقسيمه إلى أجزاء مع استراحة بينها أبقى الصفحة سريعة الاستجابة.',
        'Eine lange synchrone Aufgabe blockierte die Event Loop, Taps taten nichts. In Stücke geteilt, mit Pausen dazwischen, blieb die Seite reaktionsschnell.'),
    say('practice', 'Hands-on', 'Practise predicting hoisting, running bytecode with an accumulator, ordering event loop output and finding the order in which modules run.',
        'Hoisting का अनुमान, accumulator के साथ bytecode चलाना, event loop output का क्रम और modules के चलने का क्रम निकालने का अभ्यास करें।',
        'Hoisting ಊಹೆ, accumulator ಜೊತೆ bytecode, event loop ಕ್ರಮ ಮತ್ತು modules ಓಡುವ ಕ್ರಮ ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Hoisting ଅନୁମାନ, accumulator ସହ bytecode, event loop କ୍ରମ ଓ modules ଚାଲିବା କ୍ରମ ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على توقع الرفع وتشغيل البايت كود بسجل التجميع وترتيب ناتج حلقة الأحداث ومعرفة ترتيب تشغيل الوحدات.',
        'Übe Hoisting vorherzusagen, Bytecode mit einem Akkumulator auszuführen, die Event-Loop-Ausgabe zu ordnen und die Reihenfolge der Module zu finden.'),
]

QUIZ = [
    quiz('e', 'Which part turns your JavaScript text into running code?', ['The engine, such as V8', 'The runtime only', 'npm', 'The DOM'], 0, 'Chrome and Node.js both contain it.', 'The engine scans, parses, compiles and runs. The runtime around it loads files and adds timers, the network and the page.'),
    quiz('e', 'A file has a typo on line 40. What happens to line 1?', ['It never runs, the whole file is rejected', 'It runs, then the error appears on line 40', 'Only line 40 is skipped', 'The browser fixes the typo'], 0, 'Parsing comes before running.', 'The parser reads the whole file first. A SyntaxError anywhere means nothing in the file runs.'),
    quiz('e', 'What does the scanner produce?', ['Tokens', 'Machine code', 'A heap snapshot', 'HTML'], 0, 'Small pieces such as let, price and =.', 'Tokens go to the parser, which builds the syntax tree.'),
    quiz('m', 'Where do require and __dirname come from in a CommonJS file?', ['Node.js wraps the file in a function with those parameters', 'They are JavaScript keywords', 'npm adds them', 'The browser provides them'], 0, 'Look at the wrapper example.', 'The module wrapper is (function (exports, require, module, __filename, __dirname) { ... }).'),
    quiz('m', 'What does the first line print?', ['undefined', '100', 'It throws a ReferenceError', 'null'], 0, 'var is set to undefined in the creation phase.', 'The slot for total exists from the creation phase, but its value 100 is only assigned when line 2 runs.', code='console.log(total);\nvar total = 100;'),
    quiz('m', 'What is the accumulator in V8 bytecode?', ['A special register most instructions read and write', 'The garbage collector', 'The list of tokens', 'A queue of promises'], 0, 'Ldar loads it, Star stores it.', 'Ignition is a register machine with one implicit accumulator register.'),
    quiz('m', 'Two variables point at the same object. You change a property through one. What does the other see?', ['The change, because they share one heap object', 'The old value, objects are copied', 'undefined', 'A TypeError'], 0, 'Copying a variable copies the reference.', 'Only primitive values are copied. Objects stay on the heap and are shared.'),
    quiz('h', 'Why does V8 deoptimise a function?', ['A guess the fast code was built on, such as the type of an argument, turned out wrong', 'The function threw an error', 'The garbage collector ran', 'The function was called too few times'], 0, 'Optimised code relies on type feedback.', 'When the guess fails, V8 drops the fast code and continues in the bytecode, which handles every type.'),
    quiz('h', 'What prints first after the script ends?', ['The promise callback', 'The setTimeout callback', 'They alternate', 'Neither runs'], 0, 'Microtasks before tasks.', 'The microtask queue is emptied before the event loop takes the next task, even for a 0 ms timer.', code='setTimeout(() => console.log("timer"), 0);\nPromise.resolve().then(() => console.log("promise"));'),
    quiz('h', 'main.mjs logs "main", then imports a.mjs which logs "a". What is the output order?', ['a, then main', 'main, then a', 'Only main', 'It depends on the network'], 0, 'Imports are processed before the body.', 'In an ES module, all imports are loaded, linked and evaluated before the importing module body runs.'),
    quiz('x', 'Which is the correct order of V8 tiers from first to last?', ['Ignition, Sparkplug, Maglev, TurboFan', 'TurboFan, Maglev, Sparkplug, Ignition', 'Sparkplug, Ignition, TurboFan, Maglev', 'Maglev, Ignition, TurboFan, Sparkplug'], 0, 'Interpreter first, best optimiser last.', 'Each tier compiles more slowly and produces faster code.'),
    quiz('x', 'Which mistake is an early error found before any line runs?', ['Declaring the same let twice in one scope', 'Calling a function that does not exist', 'Reading a property of undefined', 'Dividing by zero'], 0, 'Early errors are part of parsing.', 'Duplicate let, const with no value and return outside a function are early errors. The others only fail when the line runs, and dividing by zero just gives Infinity.'),
]

CALC = [
    calc('e', 'How many tokens does the scanner make from this line? Count every keyword, name, number and symbol.', '7', 'Comments and spaces are not tokens.', ['<code>let</code>, <code>total</code>, <code>=</code>, <code>price</code>, <code>*</code>, <code>2</code> and the semicolon at the end.', 'That is 7 tokens.'], code='let total = price * 2; // tax'),
    calc('e', 'The bytecode for addTax had a "Bytecode length" of 12 bytes. Ldar takes 2 bytes, Mul 3, Star0 1, Ldar 2, Add 3. How many bytes does Return take?', '1', 'Subtract the others from 12.', ['<span class="eq">2 + 3 + 1 + 2 + 3 = 11</span>', '<span class="eq">12 − 11 = 1</span>']),
    calc('m', 'What does addTax(250, 0.2) return?', '300', 'tax is price times rate.', ['<span class="eq">tax = 250 × 0.2 = 50</span>', '<span class="eq">250 + 50 = 300</span>']),
    calc('m', 'A page runs 3 synchronous logs, 2 promise callbacks and 4 timers. How many lines print before the first timer?', '5', 'Sync first, then all microtasks.', ['<span class="eq">3 + 2 = 5</span>']),
    calc('m', 'A display refreshes 60 times a second. About how many whole milliseconds does each frame get?', '16', 'One second is 1000 ms.', ['<span class="eq">1000 ÷ 60 ≈ 16.7</span>', 'So about 16 whole ms, which is why long tasks cause dropped frames.']),
    calc('h', 'A 400 ms job is split into 20 ms chunks. How many times does the event loop get a turn between chunks?', '19', 'Count the gaps between chunks.', ['<span class="eq">400 ÷ 20 = 20</span> chunks', 'There are <span class="eq">20 − 1 = 19</span> gaps between them.']),
    calc('h', 'makeOrder runs, creates an array and an object, and returns the object into order. After the call, how many heap objects are still reachable?', '2', 'The object points at the array.', ['order reaches the object, and the object reaches the array.', 'Both stay alive: 2.']),
    calc('x', 'A module graph: main imports a and b, a imports c, b imports c. How many module bodies run in total?', '4', 'Each module runs once.', ['c, a, b and main each run once, even though c is imported twice.', 'That is 4.']),
]

EX = [
    ex('hoisted', 'e', 'What does early access give', '<p>Write <code>earlyRead(kind)</code>. It gets how a name was declared, <code>"var"</code>, <code>"let"</code>, <code>"const"</code>, <code>"class"</code> or <code>"function"</code>, and returns what reading that name <b>before</b> its line gives: <code>"undefined"</code>, <code>"ReferenceError"</code> or <code>"function"</code>.</p>',
       'function earlyRead(kind) {\n  return "undefined";\n}\n',
       [('earlyRead("var")', 'undefined'), ('earlyRead("let")', 'ReferenceError'), ('earlyRead("const")', 'ReferenceError'), ('earlyRead("class")', 'ReferenceError'), ('earlyRead("function")', 'function')],
       'function earlyRead(kind) {\n  if (kind === "var") return "undefined";\n  if (kind === "function") return "function";\n  return "ReferenceError";\n}',
       hint='Only two kinds have a usable value after the creation phase.', why='var gets undefined and function declarations are created whole. Everything else sits in the temporal dead zone.'),
    ex('accumulator', 'm', 'Run bytecode with an accumulator', '<p>Write <code>runBytecode(code, args)</code>. <code>code</code> is a list of instructions such as <code>["Ldar", "a1"]</code>. Support <code>LdaSmi n</code> (put n in the accumulator), <code>Ldar x</code> (load register or argument x), <code>Star x</code> (store the accumulator in register x), <code>Add x</code> and <code>Mul x</code> (x plus or times the accumulator) and <code>Return</code> (return the accumulator). Arguments are named <code>a0</code>, <code>a1</code> and so on.</p>',
       'function runBytecode(code, args) {\n  let acc;\n  const regs = {};\n  return acc;\n}\n',
       [('runBytecode([["Ldar", "a1"], ["Mul", "a0"], ["Star", "r0"], ["Ldar", "r0"], ["Add", "a0"], ["Return"]], [100, 0.5])', 150),
        ('runBytecode([["LdaSmi", 2], ["Star", "r0"], ["LdaSmi", 3], ["Mul", "r0"], ["Return"]], [])', 6),
        ('runBytecode([["LdaSmi", 7], ["Return"], ["LdaSmi", 9]], [])', 7)],
       'function runBytecode(code, args) {\n  let acc;\n  const regs = {};\n  const read = x => (x[0] === "a" ? args[Number(x.slice(1))] : regs[x]);\n  for (const [op, x] of code) {\n    if (op === "LdaSmi") acc = x;\n    else if (op === "Ldar") acc = read(x);\n    else if (op === "Star") regs[x] = acc;\n    else if (op === "Add") acc = read(x) + acc;\n    else if (op === "Mul") acc = read(x) * acc;\n    else if (op === "Return") return acc;\n  }\n  return acc;\n}',
       hint='Keep one variable for the accumulator and an object for the registers. Read <code>a0</code> from the arguments.', why='This is how Ignition works: most instructions take one operand and use the accumulator for the other.'),
    ex('loop-order', 'h', 'Predict the console', '<p>Write <code>consoleOrder(lines)</code>. Each line is <code>{ kind, text, ms }</code> where kind is <code>"sync"</code>, <code>"promise"</code> or <code>"timer"</code> and <code>ms</code> is the timer delay. Return the texts in the order a browser prints them: sync lines in order, then promise callbacks in order, then timers by delay, and timers with the same delay in the order they were created.</p>',
       'function consoleOrder(lines) {\n  return lines.map(l => l.text);\n}\n',
       [('consoleOrder([{ kind: "timer", text: "T", ms: 0 }, { kind: "sync", text: "S1" }, { kind: "promise", text: "P" }, { kind: "sync", text: "S2" }])', ['S1', 'S2', 'P', 'T']),
        ('consoleOrder([{ kind: "timer", text: "slow", ms: 100 }, { kind: "timer", text: "fast", ms: 10 }, { kind: "timer", text: "fast2", ms: 10 }])', ['fast', 'fast2', 'slow']),
        ('consoleOrder([])', [])],
       'function consoleOrder(lines) {\n  const pick = kind => lines.filter(l => l.kind === kind);\n  const timers = pick("timer").toSorted((a, b) => a.ms - b.ms);\n  return [...pick("sync"), ...pick("promise"), ...timers].map(l => l.text);\n}',
       hint='Filter by kind, then sort only the timers. <code>toSorted</code> is stable, so equal delays keep their order.', why='This is the order the event loop simulator showed: the stack, then every microtask, then tasks as their timers become due.'),
    ex('module-order', 'x', 'Which module runs first', '<p>Write <code>evalOrder(graph, entry)</code>. <code>graph</code> maps each module to the list it imports, in order. Return the order in which the module bodies run: before a module runs, each of its imports runs first (in order), and every module runs only once.</p>',
       'function evalOrder(graph, entry) {\n  return [entry];\n}\n',
       [('evalOrder({ main: ["a", "b"], a: ["c"], b: ["c"], c: [] }, "main")', ['c', 'a', 'b', 'main']),
        ('evalOrder({ app: ["logger", "db"], db: ["logger"], logger: [] }, "app")', ['logger', 'db', 'app']),
        ('evalOrder({ solo: [] }, "solo")', ['solo'])],
       'function evalOrder(graph, entry) {\n  const done = new Set();\n  const order = [];\n  const visit = name => {\n    if (done.has(name)) return;\n    done.add(name);\n    for (const dep of graph[name] ?? []) visit(dep);\n    order.push(name);\n  };\n  visit(entry);\n  return order;\n}',
       hint='Visit each import first, then push the module. Keep a Set so a module shared by two files is visited once.', why='This depth first, post order walk is how the evaluation phase of ES modules works. Real engines also handle import cycles with the same "already seen" check.'),
]

T = {
    'slug': 'js-how-it-runs', 'title': 'How a JavaScript Program Runs Inside the Engine', 'short': 'How JavaScript runs', 'emoji': '⚙️', 'module': MODULE, 'minutes': 25, 'added': '2026-10-24',
    'lead': 'Follow one program from a text file to the output: loading, the scanner and its tokens, the parser and its syntax tree, the creation phase and hoisting, Ignition bytecode, the call stack and the heap, the JIT compilers Sparkplug, Maglev and TurboFan, the event loop and how modules are linked. Type your own code into two step by step simulators.',
    'desc': 'How JavaScript executes internally: engine and runtime, loading, scanning and tokens, parsing and the AST, early errors, creation phase and hoisting, V8 Ignition bytecode, call stack and heap, garbage collection, JIT tiers Sparkplug, Maglev and TurboFan, deoptimisation, the event loop and ES module linking.',
    'summary': 'The full journey of a JavaScript program compared with Java and Python: engine and runtime, loading and the CommonJS wrapper, scanning into tokens, parsing into an AST with early errors and lazy parsing, the creation phase and the temporal dead zone, real V8 Ignition bytecode, the call stack, the heap and garbage collection, the JIT tiers with a real deoptimisation trace, the event loop with a simulator, module construction, linking and evaluation, and a frozen page caused by a long task.',
    'keywords': ['how JavaScript runs', 'JavaScript execution', 'JavaScript internals', 'engine', 'runtime', 'V8', 'scanner', 'tokens', 'parser', 'AST', 'bytecode', 'Ignition', 'Sparkplug', 'Maglev', 'TurboFan', 'JIT', 'deoptimisation', 'call stack', 'heap', 'garbage collection', 'event loop', 'hoisting', 'execution context', 'module linking', 'interview'],
    'qa_intro': 'Testers who know these steps can tell a syntax error that stops a whole spec file from a runtime error in one test, explain odd log orders, and describe a frozen page with evidence instead of "it feels slow".',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
