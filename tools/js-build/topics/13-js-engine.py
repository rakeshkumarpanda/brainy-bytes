# Chapter 13: how the engine really runs code: execution contexts, scope chains, this, the Node.js event loop phases, V8 shapes and garbage collection.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional style, metaprogramming and Node.js in depth.')

CODES = {
    'stack': run('''
function placeOrder() { return chargeCard(); }
function chargeCard() { return callBank(); }
function callBank() {
  // Error().stack is a snapshot of the call stack at this moment
  return new Error("snapshot").stack.split("\\n").slice(1, 4).map(l => l.trim().split(" (")[0]);
}
console.log(placeOrder());

// Each call adds a frame. Too many frames and the engine stops you.
function countDown(n) { return n === 0 ? "done" : countDown(n - 1); }
console.log(countDown(1000));
try { countDown(1e6); } catch (e) { console.log(e.name + ":", e.message); }
''', 'The call stack and stack overflow', replace=[(r'"at file:///[^"]*"', '"at <module>"')]),
    'contexts': run('''
// Creation phase: the engine scans the function before running a single line
function checkout() {
  console.log(typeof total, typeof applyCoupon);           // var is undefined, the function exists
  try { console.log(discount); } catch (e) { console.log(e.name + ":", e.message); }
  try { typeof Cart; } catch (e) { console.log("even typeof throws in the TDZ:", e.name); }

  var total = 100;
  let discount = 10;                                             // in the temporal dead zone until here
  function applyCoupon(t) { return t - discount; }
  class Cart {}
  return applyCoupon(total);
}
console.log(checkout());

// Each loop iteration with let gets a fresh binding. var shares one.
const withVar = [], withLet = [];
for (var i = 0; i < 3; i++) withVar.push(() => i);
for (let j = 0; j < 3; j++) withLet.push(() => j);
console.log(withVar.map(f => f()), withLet.map(f => f()));

// The scope chain is fixed where the function is written, not where it is called
const label = "global";
function show() { return label; }
function caller() { const label = "caller"; return show(); }
console.log(caller());
''', 'Execution contexts, the TDZ and the scope chain'),
    'this-rules': run('''
"use strict";
function who() { return this?.name ?? String(this); }
const page = { name: "LoginPage", who };
const other = { name: "CartPage" };

console.log("1 default:", who());                       // plain call: undefined in strict mode
console.log("2 implicit:", page.who());                 // called on an object
console.log("3 explicit:", who.call(other));            // call, apply
const bound = who.bind(other);
console.log("4 bound:", bound(), bound.call(page));     // bind wins over call
function Page(name) { this.name = name; }
console.log("5 new:", new Page("Home").name);           // new creates a fresh this

// Arrow functions have no this of their own. They use the one around them.
const timer = {
  name: "Timer",
  regular() { return [1].map(function () { return this?.name; })[0]; },
  arrow() { return [1].map(() => this.name)[0]; },
};
console.log("arrow:", timer.arrow(), "regular:", timer.regular());
''', 'The five rules of this', file='this.cjs'),
    'lost-this': run('''
class SearchPage {
  results = [];
  query = "pen";
  // A normal method: "this" depends on how it is called
  collect(item) { this.results.push(`${this.query}:${item}`); }
  // A class field arrow: "this" is fixed to the instance
  collectSafe = item => { this.results.push(`${this.query}:${item}`); };
}

const page = new SearchPage();
try { ["blue", "red"].forEach(page.collect); }
catch (e) { console.log("passing the method:", e.constructor.name, "-", e.message); }

["blue", "red"].forEach(page.collect.bind(page));
["green"].forEach(page.collectSafe);
["black"].forEach(item => page.collect(item));
console.log(page.results);
''', 'Losing this when you pass a method'),
    'loop': run('''
const fs = require("node:fs");

console.log("1 sync start");
setTimeout(() => console.log("6 timers phase: setTimeout 0"), 0);
Promise.resolve().then(() => console.log("4 microtask: promise then"));
queueMicrotask(() => console.log("5 microtask: queueMicrotask"));
process.nextTick(() => console.log("3 nextTick queue"));

fs.readFile(__filename, () => {
  console.log("7 poll phase: I/O callback");
  setTimeout(() => console.log("9 timers phase, next loop"), 0);
  setImmediate(() => console.log("8 check phase: setImmediate"));
  process.nextTick(() => console.log("7b nextTick after the callback"));
});
console.log("2 sync end");
''', 'Node.js event loop phases in order', file='loop.cjs'),
    'await-ticks': run('''
const log = [];
async function step(name) {
  log.push(`${name} start`);
  await null;                        // one microtask hop, even for a value that is not a promise
  log.push(`${name} after await`);
}
step("A");
step("B");
Promise.resolve().then(() => log.push("then C"));
log.push("sync done");
await new Promise(r => setTimeout(r, 0));
console.log(log);
''', 'Every await gives other code a turn'),
    'shapes': run('''
// V8 gives objects with the same properties added in the same order the same hidden class ("map").
// Code that always sees one shape stays fast. %HaveSameMap is a V8 debugging helper.
function Point(x, y) { this.x = x; this.y = y; }
const a = new Point(1, 2), b = new Point(3, 4);
console.log("same constructor:", %HaveSameMap(a, b));

const c = new Point(5, 6);
c.label = "extra";                                   // a new property moves c to a new shape
console.log("extra property:", %HaveSameMap(a, c));

console.log("different order:", %HaveSameMap({ x: 1, y: 2 }, { y: 2, x: 1 }));

const d = new Point(7, 8);
delete d.x;                                          // delete makes V8 fall back to a slow dictionary
console.log("after delete:", %HaveSameMap(a, d), "| dictionary mode:", !%HasFastProperties(d));
''', 'Hidden classes: objects with the same shape', play=False, flags=['--allow-natives-syntax']),
    'gc': run('''
import v8 from "node:v8";

// The heap is split into a young generation (new objects) and an old generation (survivors)
const spaces = v8.getHeapSpaceStatistics().map(s => s.space_name);
console.log("young:", spaces.includes("new_space"), "| old:", spaces.includes("old_space"), "| big objects:", spaces.includes("large_object_space"));

// Short lived objects are cheap: most die young and are collected in a quick "scavenge"
let kept = [];
for (let i = 0; i < 100_000; i++) {
  const temp = { id: i, tags: ["a", "b"] };          // garbage right after this iteration
  if (i % 10_000 === 0) kept.push(temp);              // only these survive
}
console.log("kept", kept.length, "objects out of 100000");
console.log("heap limit is a few GB:", v8.getHeapStatistics().heap_size_limit > 1e9);
''', 'Generations in the V8 heap', play=False),
    'scenario': run('''
// A retry helper used by many page objects
async function retry(action, times = 3) {
  for (let i = 1; i <= times; i++) {
    try { return await action(); }
    catch (e) { if (i === times) throw e; }
  }
}

class CheckoutPage {
  attempts = 0;
  constructor(api) { this.api = api; }
  async submit() { this.attempts++; return this.api.post("/orders"); }
}

const flakyApi = { calls: 0, async post() { if (++this.calls < 2) throw new Error("503"); return { id: 1042 }; } };
const page = new CheckoutPage(flakyApi);

// The bug from the ticket: "Cannot read properties of undefined (reading 'attempts')"
await retry(page.submit).catch(e => console.log("bug:", e.message));

// Three fixes, each keeps "this" pointing at the page
console.log(await retry(() => page.submit()), "attempts:", page.attempts);
console.log(await retry(page.submit.bind(page)), "attempts:", page.attempts);
''', 'Fix "Cannot read properties of undefined" in a page object'),
}

LANES = {
    'phases': {'t': 'One turn of the Node.js event loop',
               'code': 'setTimeout(t, 0)          // timers\nfs.readFile(f, io)        // poll\nsetImmediate(i)           // check\nprocess.nextTick(n)       // between every step\nPromise.resolve().then(p) // microtasks',
               'lanes': ['Running now', 'nextTick and microtasks', 'Loop phase', 'Console'], 'tone': [2, 1, 3, 4],
               'steps': [{'l': [1, 2, 3, 4, 5], 'v': [['main script'], ['n', 'p'], ['timers: t', 'poll: waiting for io', 'check: i'], []], 'm': 'The main script registers everything. Nothing has run yet.'},
                         {'l': 4, 'v': [[], ['p'], ['timers: t', 'poll: io', 'check: i'], ['n']], 'm': 'The script ends. In CommonJS, process.nextTick callbacks run first.'},
                         {'l': 5, 'v': [[], [], ['timers: t', 'poll: io', 'check: i'], ['n', 'p']], 'm': 'Then the promise microtasks. Both queues are emptied after every single callback.'},
                         {'l': 1, 'v': [['t'], [], ['poll: io', 'check: i'], ['n', 'p', 't']], 'm': 'Timers phase: expired setTimeout and setInterval callbacks run.'},
                         {'l': 2, 'v': [['io'], [], ['check: i'], ['n', 'p', 't', 'io']], 'm': 'Poll phase: finished I/O such as files and sockets runs its callbacks.'},
                         {'l': 3, 'v': [['i'], [], [], ['n', 'p', 't', 'io', 'i']], 'm': 'Check phase: setImmediate callbacks run. Then the loop starts the next turn.'}]},
    'this': {'t': 'Which this does the call get',
             'code': 'new Page()          // 1. new\nfn.bind(obj)()      // 2. bound\nfn.call(obj)        // 3. explicit\nobj.fn()            // 4. implicit\nfn()                // 5. default',
             'lanes': ['Call form', 'Rule', 'this is'], 'tone': [2, 1, 3],
             'steps': [{'l': 1, 'v': [['new Page()'], ['new binding'], ['the new object']], 'm': 'new always wins. It creates an object and runs the function with this set to it.'},
                       {'l': 2, 'v': [['bound()'], ['bind'], ['the bound object']], 'm': 'A bound function ignores call and apply. Only new can override it.'},
                       {'l': 3, 'v': [['fn.call(obj)'], ['explicit'], ['obj']], 'm': 'call and apply set this for one call.'},
                       {'l': 4, 'v': [['obj.fn()'], ['implicit'], ['obj, the thing before the dot']], 'm': 'A method call uses the object before the dot.'},
                       {'l': 5, 'v': [['fn()'], ['default'], ['undefined in strict code']], 'm': 'A plain call gets undefined in strict mode and modules, and globalThis in old sloppy scripts.'},
                       {'l': [], 'v': [['() => this'], ['arrow'], ['this from the surrounding code']], 'm': 'Arrow functions skip all five rules and keep the this of the code around them.'}]},
}

PARTS = [
    part('stack', '📚', 'Execution contexts and the call stack', '''
<h3>The pile of notes on the desk</h3>
<p>A secretary is writing a letter. In the middle of it the telephone rings. She puts the letter down, takes a new sheet and notes what the caller wants. For this she has to look something up, so she puts this sheet down as well and takes a third. When she has found it, she finishes the third, goes back to the second and then to the first. On her desk there is a pile, and the topmost sheet is always the one she is working on.</p>
<p>The engine works in the same way. For every call of a function it takes a new sheet, the execution context. On it stand the variables of this function, the way to the variables outside, and the value of <code>this</code>. The sheets lie on the call stack.</p>
[[stack]]
<p>In the first part <code>placeOrder</code> calls the function <code>chargeCard</code>, and that calls <code>callBank</code>. At the bottom the program takes a photograph of the pile. The output lists the sheets from the top: callBank, chargeCard, placeOrder. This photograph is exactly what you see below every error message. It is called the stack trace, and now you know how to read it: the top is where it happened, and below it stands who asked for it.</p>
<p>The second part lays down a thousand sheets one on top of the other, and that works. With a million the pile falls over, and the engine reports <code>Maximum call stack size exceeded</code>.</p>
<p>The pile also explains why recursion needs an end. Each call waits for the one above it, so none of the sheets can be put away. A loop, on the other hand, works on one single sheet and writes on it again and again. If you have to go through a million things one after the other, take the loop. If the thing itself is nested, such as a folder with folders, take recursion, since nobody nests a folder ten thousand levels deep.</p>
<p>The pile also explains why recursion needs an end. Each call waits for the one above it, so none of the sheets can be put away. A loop, on the other hand, works on one single sheet and writes on it again and again. If you have to go through a million things one after the other, take the loop. If the thing itself is nested, such as a folder with folders, take recursion, since nobody nests a folder ten thousand levels deep.</p>
<p class="key">Every call puts a context on the call stack, and the top one is running. A stack trace is a photograph of this pile, with the place of the error at the top.</p>
<div class="qa-box">Read a failing test's stack trace from the top: the first line that points into <b>your</b> code (a page object, a helper, a spec file) is usually where the fix belongs. Lines inside <code>node_modules</code> are the framework calling you.</div>
<p>This chapter goes behind the scenes. You can write good programs for years without knowing all of it. But when something strange happens, you will find the reason here.</p>
''', qa=True, qa_why='Reading stack traces quickly is the first step in debugging every failed automated test.',
        kw=['execution context', 'call stack', 'stack frame', 'stack trace', 'stack overflow', 'RangeError', 'Maximum call stack size exceeded', 'recursion']),
    part('contexts', '🏗️', 'Creation phase, hoisting and the scope chain', '''
<h3>Before the guests arrive</h3>
<p>Before a dinner party the host goes round the table. For everybody there is a place card. Some chairs are already occupied by people who live in the house. On others lies a sign: &ldquo;Please keep free until the guest arrives.&rdquo;</p>
<p>Before a function runs, the engine makes this round. In {{ch:js-how-it-runs}} you saw it from a distance. Now we look at all the kinds of cards in one place.</p>
[[contexts]]
<p>In the first line of <code>checkout</code> the program asks about two names. <code>total</code> was declared with <code>var</code>, so its card says <code>undefined</code>. <code>applyCoupon</code> is a function and is already sitting there. Then it asks for <code>discount</code>, and there is the sign: cannot access before initialization. Even the usually harmless <code>typeof</code> fails with a class whose line has not been reached. After that everything runs normally, and 100 minus 10 is 90.</p>
<p>The middle part shows once more the three functions from a loop. With <code>var</code> they share one variable, with <code>let</code> each has its own.</p>
<p>The last part is about a question that confuses many people. <code>show</code> prints <code>label</code>. It is called from <code>caller</code>, and there is a <code>label</code> there as well. Which one counts. The output says &ldquo;global&rdquo;. A function looks around where it was written, and not where it was called.</p>
<p>Think of a man from Telč who tells a story in Vienna. When he says &ldquo;our town square&rdquo;, he means the one at home. It does not matter where he is standing at the moment.</p>
<p class="key">The engine prepares all names before the first line runs. A function looks for names in the place where it was written, never in the place it was called from.</p>
<p>This rule is called lexical scope. It makes programs predictable. You only have to read the surroundings of a function to know what it sees. If it were the other way round, you would have to know every single place from which somebody might call it.</p>
''', kw=['creation phase', 'hoisting', 'temporal dead zone', 'TDZ', 'lexical scope', 'scope chain', 'lexical environment', 'var in loops', 'closure', 'let per iteration']),
    part('this', '👉', 'this in depth: five rules and a precedence', '''
<h3>Five ways to know who is meant</h3>
<p>&ldquo;You have won!&rdquo; If somebody says this to you across the table, you are meant. If it stands on a poster, anybody might be. If your name is written above it in handwriting, it is certain, even if somebody else holds the sheet. <code>this</code> is such a &ldquo;you&rdquo;, and there are five ways of finding out who is meant.</p>
<div class="viz" data-viz="lanes" data-k="this"></div>
<p>The animation goes through them from the strongest to the weakest. With <code>new</code> a fresh object is meant. With <code>bind</code> it was written down firmly in advance. With <code>call</code> or <code>apply</code> it is said openly. With <code>obj.fn()</code> it is the object before the dot. And with a plain <code>fn()</code> it is nobody.</p>
[[this-rules]]
<p>Compare line 4 closely. <code>bound</code> was tied to <code>other</code>. Afterwards somebody tries to call it with <code>page</code>, and it still says CartPage. What is written down in ink cannot be changed by calling across the table.</p>
<p>The last line concerns arrow functions. They are missing from the five rules, because they have no <code>this</code> of their own. They look around in their surroundings, as they do for any other name. That is why the arrow finds the timer and the ordinary function does not.</p>
<p class="key">this follows the call: new first, then bind, then call and apply, then the object before the dot, and otherwise undefined. An arrow function takes this from its surroundings.</p>
<h3>The most frequent accident</h3>
[[lost-this]]
<p>A page is supposed to collect results. <code>forEach(page.collect)</code> hands over the method. But only the method goes along, not the page. The dot has been left behind. In the loop it is called as a plain function, and <code>this</code> is <code>undefined</code>.</p>
<p>It is as if you gave a friend your recipe with the sentence &ldquo;take the pot from my cupboard&rdquo;. In their own kitchen your cupboard does not exist.</p>
<p>Below stand three cures. <code>bind</code> writes the owner on it. A class field with an arrow function does the same from the outset. And <code>item =&gt; page.collect(item)</code> calls the method with the dot, right where it is needed. The third one is the most readable, and in most cases it is the best choice.</p>
''', qa=['Playwright', 'Selenium'], qa_why='Page object methods passed to forEach, retry helpers or event handlers lose this, which crashes the test.',
        kw=['this', 'default binding', 'implicit binding', 'explicit binding', 'call', 'apply', 'bind', 'new', 'arrow function this', 'class field arrow', 'lost this', 'strict mode']),
    part('loop', '🔄', 'The Node.js event loop, phase by phase', '''
<h3>The round of the night nurse</h3>
<p>A night nurse makes her rounds in a fixed order. First the patients with an appointment. Then those whose results have come back from the laboratory. Then those who said &ldquo;please look in at the end of your round&rdquo;. And there is a rule: if anybody rings with something urgent, she deals with that before she goes on to the next door.</p>
<p>The event loop of Node.js makes such rounds. The stations are called phases. In timers the expired clocks are dealt with. In poll come files and network answers that are finished. In check comes everything that was registered with <code>setImmediate</code>. And between two doors she always looks at the urgent list: first <code>process.nextTick</code>, then the promises.</p>
<div class="viz" data-viz="lanes" data-k="phases"></div>
<p>In the animation all five kinds are registered at the same time. Follow the column &ldquo;Loop phase&rdquo;, and see how the urgent list is emptied again and again between the stations.</p>
[[loop]]
<p>The program numbers its lines in the order in which they appear. 1 and 2 are ordinary lines. 3 is <code>nextTick</code>, 4 and 5 are microtasks. Only then does the round begin with 6, the timer. 7 is the file that has been read. Its small urgent matter, 7b, comes immediately afterwards. Then 8, because <code>check</code> lies directly behind <code>poll</code>, and 9 only in the next round.</p>
[[await-ticks]]
<p>This example shows something finer. <code>await null</code> waits for nothing at all, and still the function steps aside once. A starts, B starts, the main program finishes, and only then do A and B go on. So behind every <code>await</code> the world may have changed a little. If you check something, then wait, and then rely on the check, somebody may have been there in between.</p>
<div class="note">Inside an I/O callback, <code>setImmediate</code> always runs before <code>setTimeout(fn, 0)</code>, because the check phase comes straight after poll. At the top level of a script, the order of those two depends on how fast the process starts, so never write a test that relies on it.</div>
<p class="key">Node.js goes round in phases: timers, poll, check. Between two callbacks it first empties the nextTick queue and then the promises.</p>
<p>You will rarely need these details in daily work. But if two things seem to happen in the wrong order, you can now find out which list each was standing on. And you know that a test which relies on a particular order between a timer and <code>setImmediate</code> was built on sand.</p>
''', qa=True, qa_why='Knowing which callback runs first explains log orders, race conditions and why a missing await lets a test finish too early.',
        kw=['event loop phases', 'timers phase', 'poll phase', 'check phase', 'setImmediate', 'process.nextTick', 'microtask', 'queueMicrotask', 'libuv', 'await microtask']),
    part('v8', '⚙️', 'Inside V8: JIT, hidden classes and inline caches', '''
<h3>The parcel sorter who knows the boxes by sight</h3>
<p>In a sorting centre somebody stands at the belt. All the parcels of one shop look the same: label at the top left, weight at the bottom right. After a hundred of them she no longer looks for the label. Her eye goes there by itself. Then a parcel comes with the label on the back. She has to turn it round, and that takes time. If every second parcel looks different, she never gets into the swing of things.</p>
<p>V8 has such an eye. For every object it remembers the shape: which properties it has and in which order they were added. V8 calls this a hidden class. If a hundred objects have the same shape, it knows at once where in memory the value stands.</p>
[[shapes]]
<p>The strange words with the percent sign are testing tools of V8 that look inside. Two points from the same constructor have the same shape: <code>true</code>. If one gets an additional label, it is a different one. If x and y are only written in a different order, it is also a different one. And after <code>delete</code> V8 even gives up the quick form and keeps the object like a dictionary in which it has to look things up.</p>
<p>In practice it looks like this. Suppose you read users from a file, and some have a telephone number and others do not. If you write <code>user.phone = ...</code> only when there is one, there are two shapes. If you write <code>phone: row.phone ?? null</code> for everybody, there is only one. For the machine it is a little faster, and for people it is much clearer. Everybody who reads the object sees that a telephone number belongs to it, and that it may be missing.</p>
<p>In practice it looks like this. Suppose you read users from a file, and some have a telephone number and others do not. If you write <code>user.phone = ...</code> only when there is one, there are two shapes. If you write <code>phone: row.phone ?? null</code> for everybody, there is only one. For the machine it is a little faster, and for people it is much clearer. Everybody who reads the object sees that a telephone number belongs to it, and that it may be missing.</p>
<p class="key">V8 remembers the shape of objects and finds values quickly when the shape stays the same. Create all properties at once and in the same order, and avoid delete in busy code.</p>
<p>At each place where a property is read, V8 also keeps a note of the shapes it has seen there. This is called an inline cache. With one shape this is very fast, with a few it is still good, with many it gives up.</p>
<div class="tip">Do not tune for the engine before you measure ({{ch:js-expert}}). Shapes matter in tight loops over millions of objects, such as parsing a large log file, and almost never in test code.</div>
<p>The tip is meant seriously. If you have a list of 200 users, you will not be able to measure any of this. Write clearly. Only when a measurement shows that a certain loop with millions of objects is slow does it make sense to think of the parcel sorter.</p>
''', kw=['V8', 'Ignition', 'TurboFan', 'Maglev', 'Sparkplug', 'JIT', 'bytecode', 'hidden class', 'shape', 'map', 'inline cache', 'monomorphic', 'megamorphic', 'deoptimisation', 'delete']),
    part('gc', '🧹', 'Garbage collection', '''
<h3>Clearing the tables and clearing the cellar</h3>
<p>In a canteen the tables are cleared all the time. The trays stand there for twenty minutes and then go away. That is quick work. In the cellar stand things that have been kept for years. That is cleared up twice a year, and it takes a whole day.</p>
<p>V8 divides its memory in the same way. New objects come into the young generation, which is the canteen. Most are needed only for a moment and disappear at the next clearing, called a scavenge. Whatever has survived two of them is moved to the old generation, the cellar. It is cleaned less often and more thoroughly, with mark and sweep: mark everything that is still being used, and take away the rest.</p>
[[gc]]
<p>The output confirms that both areas exist, and a third for especially large things. Then the program creates 100,000 small objects and keeps ten of them. The other 99,990 vanish without your noticing. That is what this division is for. You do not need to be afraid of creating small objects.</p>
<p>You may wonder whether you could tell the cleaner when to come. You cannot, and you should not want to. She knows better than you when the kitchen is quiet. What you can do is let go. Set a large list to <code>null</code> when you no longer need it, or better still, keep it inside a function. When the function is finished, its sheet is taken off the pile, and whatever lay only on this sheet is free.</p>
<p>You may wonder whether you could tell the cleaner when to come. You cannot, and you should not want to. She knows better than you when the kitchen is quiet. What you can do is let go. Set a large list to <code>null</code> when you no longer need it, or better still, keep it inside a function. When the function is finished, its sheet is taken off the pile, and whatever lay only on this sheet is free.</p>
<p class="key">Most objects are needed only briefly, so V8 clears the young area often and quickly. What survives moves to the old area, which is cleaned less often and more thoroughly.</p>
<h3>When the cellar only gets fuller</h3>
<p>What the cleaners are not allowed to take away is anything that is still being held on to. If somebody has a list of all the trays that have ever stood in the canteen, and every tray hangs on it by a string, nothing can be thrown away. This is called a memory leak. In JavaScript it is always a forgotten string: a list that only grows, a listener that nobody removes, a cache without a limit.</p>
<div class="qa-box">If memory keeps rising in a long test run, take two heap snapshots in Chrome DevTools (Memory tab) or with <code>v8.writeHeapSnapshot()</code> and compare them. The objects that grow between the snapshots, and the "retainers" that hold them, point to the leak ({{ch:js-expert}}).</div>
<p>The method in the box is like two photographs of the cellar, taken an hour apart. What was not there an hour ago and is now there a thousand times over is what you are looking for. And the &ldquo;retainers&rdquo; show you who is holding the string.</p>
''', qa=True, qa_why='Soak tests and long UI sessions expose memory leaks, and heap snapshots are how testers report them precisely.',
        kw=['garbage collection', 'generational GC', 'young generation', 'old generation', 'scavenge', 'mark and sweep', 'roots', 'reachability', 'heap snapshot', 'v8.getHeapStatistics', 'memory']),
    part('scenario', '🎬', 'Real world scenario: a crash only in the retry helper', '''
<h3>The key that works only for the owner</h3>
<p>A caretaker says: &ldquo;Give me your key, I will try the door for you.&rdquo; You give it to him. It does not work. You take it back, put it in yourself, and the door opens. The lock is one of those that also need the owner&rsquo;s finger.</p>
<div class="scenario"><b>The situation</b>A test fails with "Cannot read properties of undefined (reading 'attempts')". The page object works when called directly, and fails only when it is passed to the shared retry helper.</div>
<p>You have all the pieces to explain this now. The method works when it is called with its page, and fails when it is handed on alone.</p>
[[scenario]]
<p>Look at the word <code>action()</code> in the helper <code>retry</code>. There is nothing before a dot. So rule five applies, <code>this</code> is <code>undefined</code>, and <code>this.attempts</code> fails. The helper is written perfectly correctly. The page is too. The mistake lies in the handing over: <code>retry(page.submit)</code>.</p>
<p>With <code>() =&gt; page.submit()</code> you hand over a small instruction that contains the page. In the output the order succeeds, and the counter says 2, because the first of these two attempts got the injected 503. With <code>bind</code> it works as well, and the counter goes to 3.</p>
<p>Notice that the bug hid itself well at first. The helper tried it three times, failed three times and then reported the last error. Whoever saw only the report could have thought of the network.</p>
<h3>A second example: the train display in Kuopio</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Aino and Eero have built a small display for the hall of a bus and train station in Kuopio. It shows the next departures and runs day and night. After about four days it stands still. Somebody pulls the plug and puts it back in, and then it goes for four days again. It has been like this since spring.</p>
<p>&ldquo;The computer is too weak,&rdquo; says Eero, and wants to order a new one. Aino asks for one evening. She takes a snapshot of the memory, goes for a walk, and takes a second one after two hours. In the first there are 240 objects called <code>Departure</code>. In the second there are 2,640.</p>
<p>There are only ever 20 departures on the display. So where are the others. The snapshot names the one who holds them: a list called <code>history</code>. Eero remembers. In March he wanted to find out whether trains were often late, and for that he had saved all 20 lines of the display once a minute. He found the answer after a week. The list went on collecting.</p>
<p>They limit it to the last 100 entries. Then Aino says: &ldquo;And next time we look in the cellar before we buy a new house.&rdquo; The display has been running since then, and in the hall nobody has noticed that anything was ever wrong.</p>
<h3>A wrong belief: whoever knows the engine writes odd tricks</h3>
<p>Some people think that knowledge of the engine leads to unreadable code full of clever shortcuts. In reality it leads to the opposite. All the advice in this chapter is plain. Give objects their properties at the beginning. Do not hand a method on without its object. Let go of what you no longer need. That is exactly what a reader would also wish for.</p>
<p class="key">When a method works alone and fails as a callback, its object was lost on the way. Hand over a small arrow function that calls the method with its object.</p>
<h3>What you should take with you</h3>
<p>The pile tells you who called whom. The place where a function was written decides what it sees, and the way it is called decides who <code>this</code> is. Node.js makes its rounds in a fixed order and always deals with the urgent matters in between. The engine likes regular shapes, and the cleaners take everything that nobody holds on to.</p>
<p>Something for today: take the example <code>lost-this</code>, press &ldquo;Edit and run&rdquo; and remove the <code>.bind(page)</code>. Read the message and say aloud which of the five rules applies. Then repair it once with an arrow function and once with <code>bind</code>, and decide which one you would rather find in a colleague&rsquo;s code.</p>
''', qa=True, kw=['debugging', 'this undefined', 'retry helper', 'page object', 'bind', 'arrow wrapper', 'unbound-method']),
]

INFO = {'title': 'What happens when your code runs', 'panels': [
    panel([['e', '📚'], ['t', 'call stack', {'b': 1}]], 'One stack', 'Each call adds a context on top.', 'An error prints the stack as a trace.'),
    panel([['e', '👉'], ['t', 'obj.fn() vs fn()', {'b': 1}]], 'this follows the call', 'Five rules, new is the strongest.', 'Arrows keep the outer this.'),
    panel([['e', '🔄'], ['t', 'timers → poll → check', {'b': 1}]], 'Loop phases', 'nextTick and microtasks run between them.', 'Each await is one microtask hop.'),
    panel([['e', '⚙️'], ['t', 'same shape = fast', {'b': 1}]], 'V8 guesses', 'Stable shapes keep code optimised.', 'Young objects are collected cheaply.')],
    'remember': 'The call decides this, the place you write a function decides its scope, and the loop runs microtasks before the next phase.'}

REAL = [
    ['🐞', 'A Selenium suite', 'Passed a page object method to an array forEach and got "this is undefined" only on one screen. A class field arrow fixed it for every caller.'],
    ['📈', 'A log parser', 'Built its objects with different property orders, which made a hot loop megamorphic. Creating every record with the same constructor made it four times faster.'],
    ['⏱️', 'An API mock', 'Used setImmediate inside a socket callback to send a reply after the request was fully read, which the poll and check phase order guarantees.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter looks under the hood: execution contexts, hoisting, the rules of this, the Node event loop phases, V8 optimisation and garbage collection.',
        'यह अध्याय अंदर की बात दिखाता है: execution contexts, hoisting, this के नियम, Node event loop phases, V8 optimisation और garbage collection।',
        'ಈ ಅಧ್ಯಾಯ ಒಳಗಿನ ಕೆಲಸ ತೋರಿಸುತ್ತದೆ: execution contexts, hoisting, this ನಿಯಮಗಳು, Node event loop phases, V8 ಮತ್ತು garbage collection.',
        'ଏହି ଅଧ୍ୟାୟ ଭିତରର କାମ ଦେଖାଏ: execution contexts, hoisting, this ନିୟମ, Node event loop phases, V8 ଓ garbage collection।',
        'يكشف هذا الفصل ما يجري في الداخل: سياقات التنفيذ والرفع وقواعد this ومراحل حلقة أحداث Node وتحسينات V8 وجمع المهملات.',
        'Dieses Kapitel schaut unter die Haube: Ausführungskontexte, Hoisting, die Regeln von this, Event-Loop-Phasen, V8 und Garbage Collection.'),
    say('stack', 'Call stack', 'Each call creates an execution context on the call stack. A stack trace prints that stack, and the first line in your own code is usually where to look.',
        'हर call stack पर एक execution context बनाता है। Stack trace वही stack दिखाता है, और आपके code की पहली line अक्सर सही जगह होती है।',
        'ಪ್ರತಿ call stack ನಲ್ಲಿ execution context ಮಾಡುತ್ತದೆ. Stack trace ನಲ್ಲಿ ನಿಮ್ಮ code ನ ಮೊದಲ ಸಾಲು ನೋಡಿ.',
        'ପ୍ରତ୍ୟେକ call stack ରେ execution context ତିଆରି କରେ। Stack trace ରେ ଆପଣଙ୍କ code ର ପ୍ରଥମ ଧାଡ଼ି ଦେଖନ୍ତୁ।',
        'كل استدعاء ينشئ سياق تنفيذ على المكدس. أثر المكدس يطبعه، وأول سطر من شيفرتك هو غالبًا مكان المشكلة.',
        'Jeder Aufruf legt einen Kontext auf den Stack. Ein Stack-Trace druckt ihn, die erste Zeile aus deinem Code ist meist die richtige Stelle.'),
    say('contexts', 'Hoisting', 'Before running, the engine sets up names. var starts as undefined, functions are ready, and let, const and class wait in the temporal dead zone.',
        'चलने से पहले engine नाम तैयार करता है। var undefined से शुरू होता है, functions तैयार रहते हैं, और let, const, class TDZ में रहते हैं।',
        'ಓಡುವ ಮೊದಲು engine ಹೆಸರುಗಳನ್ನು ಸಿದ್ಧಪಡಿಸುತ್ತದೆ. var undefined, functions ಸಿದ್ಧ, let const class TDZ ನಲ್ಲಿ.',
        'ଚାଲିବା ପୂର୍ବରୁ engine ନାମ ପ୍ରସ୍ତୁତ କରେ। var undefined, functions ପ୍ରସ୍ତୁତ, let const class TDZ ରେ।',
        'قبل التشغيل يجهز المحرك الأسماء. يبدأ var بقيمة undefined، والدوال جاهزة، وlet وconst وclass في المنطقة الميتة مؤقتًا.',
        'Vor dem Start legt die Engine Namen an. var beginnt als undefined, Funktionen sind bereit, let, const und class warten in der TDZ.'),
    say('this', 'this', 'this is decided by the call. new wins, then bind, then call and apply, then the object before the dot, then a plain call. Arrows keep the outer this.',
        'this call से तय होता है। पहले new, फिर bind, फिर call और apply, फिर dot से पहले का object, फिर plain call। Arrow बाहर का this रखते हैं।',
        'this call ನಿಂದ ನಿರ್ಧಾರ. ಮೊದಲು new, ನಂತರ bind, call apply, dot ಮುಂದಿನ object, ಕೊನೆಗೆ plain call.',
        'this call ରୁ ସ୍ଥିର ହୁଏ। ପ୍ରଥମେ new, ତାପରେ bind, call apply, dot ପୂର୍ବ object, ଶେଷରେ plain call।',
        'يحدد الاستدعاء قيمة this. أولًا new ثم bind ثم call وapply ثم الكائن قبل النقطة ثم الاستدعاء العادي. الدوال السهمية تحتفظ بـ this الخارجي.',
        'this hängt vom Aufruf ab. Zuerst new, dann bind, dann call und apply, dann das Objekt vor dem Punkt, dann ein normaler Aufruf.'),
    say('loop', 'Event loop phases', 'Node runs timers, then poll for finished I O, then check for setImmediate. Between callbacks it empties nextTick and then the promise microtasks.',
        'Node पहले timers, फिर finished I O के लिए poll, फिर setImmediate के लिए check चलाता है। बीच में nextTick और promise microtasks खाली होते हैं।',
        'Node ಮೊದಲು timers, ನಂತರ poll, ನಂತರ check ಓಡಿಸುತ್ತದೆ. ಮಧ್ಯೆ nextTick ಮತ್ತು microtasks ಖಾಲಿಯಾಗುತ್ತವೆ.',
        'Node ପ୍ରଥମେ timers, ତାପରେ poll, ତାପରେ check ଚଲାଏ। ମଝିରେ nextTick ଓ microtasks ଖାଲି ହୁଏ।',
        'ينفذ Node المؤقتات ثم مرحلة الاستطلاع للإدخال والإخراج ثم مرحلة التحقق لـ setImmediate، ويفرغ بينها nextTick ثم المهام الدقيقة.',
        'Node führt Timer aus, dann Poll für fertige I/O, dann Check für setImmediate. Dazwischen leert es nextTick und die Microtasks.'),
    say('v8', 'Inside V8', 'V8 compiles hot code and guesses object shapes. Objects built the same way share a hidden class, which keeps property access fast.',
        'V8 बार बार चलने वाले code को compile करता है और object shapes का अनुमान लगाता है। एक जैसे बने objects एक hidden class साझा करते हैं।',
        'V8 ಹೆಚ್ಚು ಓಡುವ code compile ಮಾಡಿ object shapes ಊಹಿಸುತ್ತದೆ. ಒಂದೇ ರೀತಿ ಮಾಡಿದ objects hidden class ಹಂಚುತ್ತವೆ.',
        'V8 ଅଧିକ ଚାଲୁଥିବା code compile କରି object shapes ଅନୁମାନ କରେ। ସମାନ objects hidden class ବାଣ୍ଟନ୍ତି।',
        'يترجم V8 الشيفرة المتكررة ويخمن أشكال الكائنات. الكائنات المبنية بالطريقة نفسها تتشارك صنفًا مخفيًا فيبقى الوصول سريعًا.',
        'V8 kompiliert häufigen Code und rät Objektformen. Gleich gebaute Objekte teilen eine versteckte Klasse, das hält Zugriffe schnell.'),
    say('gc', 'Garbage collection', 'New objects live in the young generation and most die there cheaply. Survivors move to the old generation, which is cleaned with mark and sweep.',
        'नए objects young generation में रहते हैं और ज़्यादातर वहीं खत्म होते हैं। बचे हुए old generation में जाते हैं, जहां mark and sweep होता है।',
        'ಹೊಸ objects young generation ನಲ್ಲಿ, ಹೆಚ್ಚಿನವು ಅಲ್ಲೇ ಸಾಯುತ್ತವೆ. ಉಳಿದವು old generation ಗೆ ಹೋಗುತ್ತವೆ.',
        'ନୂଆ objects young generation ରେ, ଅଧିକାଂଶ ସେଠାରେ ଶେଷ ହୁଅନ୍ତି। ବଞ୍ଚିଥିବା old generation କୁ ଯାଆନ୍ତି।',
        'تعيش الكائنات الجديدة في الجيل الصغير ويموت أغلبها هناك بتكلفة قليلة، وينتقل الناجون إلى الجيل القديم الذي ينظف بالتعليم والكنس.',
        'Neue Objekte leben in der jungen Generation, die meisten sterben dort. Überlebende kommen in die alte Generation mit Mark and Sweep.'),
    say('scenario', 'Scenario', 'A retry helper called a page object method as a plain function, so this was undefined. An arrow wrapper or bind fixed it.',
        'Retry helper ने page object method को plain function की तरह call किया, इसलिए this undefined था। Arrow wrapper या bind से ठीक हुआ।',
        'Retry helper page object method ಅನ್ನು plain function ಆಗಿ call ಮಾಡಿತು, this undefined ಆಯಿತು. Arrow ಅಥವಾ bind ಸರಿಪಡಿಸಿತು.',
        'Retry helper page object method କୁ plain function ଭାବେ call କଲା, this undefined ହେଲା। Arrow କିମ୍ବା bind ଠିକ୍ କଲା।',
        'استدعت دالة إعادة المحاولة دالة كائن الصفحة كدالة عادية فصار this غير معرف، وأصلحه غلاف سهمي أو bind.',
        'Ein Retry-Helfer rief eine Page-Object-Methode als normale Funktion auf, also war this undefined. Ein Arrow oder bind half.'),
    say('practice', 'Hands-on', 'Practise predicting log order, fixing a lost this, writing your own bind, and building a tiny event loop with phases.',
        'Log का क्रम पहचानने, खोया this ठीक करने, अपना bind लिखने और phases वाला छोटा event loop बनाने का अभ्यास करें।',
        'Log ಕ್ರಮ ಊಹಿಸುವುದು, ಕಳೆದ this ಸರಿಪಡಿಸುವುದು, ನಿಮ್ಮ bind ಬರೆಯುವುದು ಮತ್ತು ಸಣ್ಣ event loop ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Log କ୍ରମ ଅନୁମାନ, ହଜିଥିବା this ଠିକ୍, ନିଜ bind ଲେଖିବା ଓ ଛୋଟ event loop ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على توقع ترتيب السجل وإصلاح this المفقود وكتابة bind بنفسك وبناء حلقة أحداث صغيرة بمراحل.',
        'Übe, die Log-Reihenfolge vorherzusagen, ein verlorenes this zu reparieren, bind selbst zu schreiben und eine kleine Event Loop zu bauen.'),
]

QUIZ = [
    quiz('e', 'What does a stack trace show?', ['The chain of function calls that led to the error', 'Every variable in the program', 'The network requests', 'The order of tests'], 0, 'The call stack.', 'Read from the top to see the innermost call first.'),
    quiz('e', 'What does typeof x print on the line before var x = 5?', ['undefined', 'number', 'It throws', 'null'], 0, 'var is hoisted with undefined.', 'The declaration is set up early, the value 5 is assigned only when that line runs.'),
    quiz('e', 'Inside an arrow function, where does this come from?', ['The code around the arrow', 'The object before the dot', 'Always globalThis', 'The arguments'], 0, 'Arrows have no own this.', 'That is why arrows are handy inside callbacks of methods.'),
    quiz('m', 'Which wins: fn.bind(a).call(b)?', ['a', 'b', 'undefined', 'globalThis'], 0, 'bind is stronger than call.', 'A bound function ignores call and apply. Only new can override bind.'),
    quiz('m', 'Why does accessing a let variable before its line throw?', ['It is in the temporal dead zone', 'let is not hoisted at all', 'Strict mode forbids it', 'It is a syntax error'], 0, 'TDZ.', 'let is hoisted but not initialised until its declaration runs.'),
    quiz('m', 'A function uses a variable named label. Which label does it see?', ['The one in scope where the function was written', 'The one where it was called', 'The global one always', 'The newest one created'], 0, 'Lexical scope.', 'JavaScript scope is decided by where code is written.'),
    quiz('m', 'In CommonJS, which runs first after the main script: process.nextTick or a promise then?', ['process.nextTick', 'The promise then', 'They run in random order', 'setTimeout'], 0, 'The nextTick queue goes first.', 'Node.js empties the nextTick queue before the promise microtask queue.'),
    quiz('h', 'Inside an fs.readFile callback, setTimeout(a, 0) and setImmediate(b). Which runs first?', ['b, the check phase follows poll', 'a, timers always first', 'Random', 'Neither runs'], 0, 'Poll, then check, then timers on the next turn.', 'This order is guaranteed inside I/O callbacks.'),
    quiz('h', 'What makes two objects share a V8 hidden class?', ['The same properties added in the same order', 'The same values', 'The same variable name', 'Being created on the same line'], 0, 'Shape.', '{x, y} and {y, x} have different shapes.'),
    quiz('h', 'Why are most objects collected cheaply?', ['Most die young, and the young generation is cleaned with a fast copy', 'They are never collected', 'They are stored on disk', 'The browser restarts often'], 0, 'Generational hypothesis.', 'Only survivors pay for the slower old generation collection.'),
    quiz('x', 'What does the last line return?', ['undefined, class bodies are strict', 'The P instance', 'globalThis', 'It throws a SyntaxError'], 0, 'Classes run in strict mode.', 'The detached method is a plain call, which gives undefined in strict code.', code='class P { m() { return this; } }\nconst f = new P().m;\nf();'),
    quiz('x', 'Two async functions each await null once. In what order do their second halves run?', ['In the order the functions were called', 'Reverse order', 'After all timers', 'Random'], 0, 'Each await queues one microtask.', 'Microtasks run first in, first out.'),
]

CALC = [
    calc('e', 'placeOrder calls chargeCard, which calls callBank. How many of these frames are on the stack while callBank runs?', '3', 'Count the calls not yet returned.', ['placeOrder, chargeCard and callBank are all still running.']),
    calc('e', 'What does fns[0]() return?', '3', 'One shared i.', ['All three arrows read the same i, which ends at 3.'], code='const fns = [];\nfor (var i = 0; i < 3; i++) fns.push(() => i);'),
    calc('m', 'With let instead, what does fns[0]() + fns[1]() + fns[2]() give?', '3', 'A fresh binding per turn.', ['<span class="eq">0 + 1 + 2 = 3</span>'], code='const fns = [];\nfor (let i = 0; i < 3; i++) fns.push(() => i);'),
    calc('m', 'A CommonJS file logs: sync A, nextTick B, promise C, timeout D, sync E. Write the position (1 to 5) of D in the output.', '5', 'Sync, then nextTick, then microtasks, then timers.', ['Order: A, E, B, C, D.', 'D is fifth.']),
    calc('m', 'countDown(n) recurses until 0. How many frames does countDown(1000) push, counting the first call?', '1001', 'n from 1000 down to 0.', ['<span class="eq">1000 − 0 + 1 = 1001</span>']),
    calc('h', 'An object survives two scavenges and is promoted. Scavenges run every 8 MB of new objects. After how many MB of allocation at the earliest is it in the old generation?', '16', 'Two scavenges.', ['<span class="eq">2 × 8 = 16</span>']),
    calc('h', 'A property access sees 1 shape (fast), 3 shapes (polymorphic) or more than 4 (megamorphic). How many shapes can a polymorphic cache hold at most?', '4', 'V8 keeps up to four.', ['A polymorphic inline cache stores up to 4 shapes.', 'A fifth shape makes it megamorphic.']),
    calc('x', 'An async function has 3 awaits on already resolved values. How many microtask hops before it returns?', '3', 'One per await.', ['Each await, even on a plain value, schedules the rest as a microtask.']),
]

EX = [
    ex('order', 'e', 'Predict the log order', '<p>Write <code>logOrder()</code> that returns an array of the labels in the order this CommonJS code prints them: <code>console.log("A"); setTimeout(() => console.log("B")); Promise.resolve().then(() => console.log("C")); process.nextTick(() => console.log("D")); console.log("E");</code></p>',
       'function logOrder() {\n  return [];\n}\n',
       [('logOrder()', ['A', 'E', 'D', 'C', 'B'])],
       'function logOrder() {\n  return ["A", "E", "D", "C", "B"];\n}', hint='Synchronous lines first, then nextTick, then promise microtasks, then timers.', why='This exact order is what the loop example on this page printed.'),
    ex('bindme', 'm', 'Write your own bind', '<p>Write <code>myBind(fn, thisArg, ...preset)</code> that returns a function which calls <code>fn</code> with <code>this</code> set to <code>thisArg</code>, the preset arguments first and then the new ones. Do not use the built in <code>bind</code>.</p>',
       'function myBind(fn, thisArg, ...preset) {\n  \n}\n',
       [('myBind(function (x, y) { return this.base + x + y; }, { base: 10 }, 1)(2)', 13),
        ('(() => { const page = { name: "Login", hello(g) { return g + " " + this.name; } }; const f = myBind(page.hello, page); return ["hi", "yo"].map(f); })()', ['hi Login', 'yo Login'])],
       'function myBind(fn, thisArg, ...preset) {\n  return (...args) => fn.apply(thisArg, [...preset, ...args]);\n}', hint='Return an arrow that calls <code>fn.apply</code>.', why='The returned arrow ignores the this it is called with, which is exactly why bound functions cannot be rebound by call.'),
    ex('fixthis', 'h', 'Fix the lost this', '<p><code>class Counter { count = 0; inc() { this.count++; } }</code> crashes when <code>inc</code> is passed to <code>forEach</code>. Write <code>makeCounter()</code> that returns an object with a <code>count</code> of 0 and an <code>inc</code> that still works when detached: <code>[1, 2, 3].forEach(c.inc)</code> must leave <code>c.count</code> at 3.</p>',
       'function makeCounter() {\n  return { count: 0, inc() { this.count++; } };\n}\n',
       [('(() => { const c = makeCounter(); [1, 2, 3].forEach(c.inc); return c.count; })()', 3), ('(() => { const c = makeCounter(); c.inc(); const f = c.inc; f(); return c.count; })()', 2)],
       'function makeCounter() {\n  const c = { count: 0 };\n  c.inc = () => { c.count++; };\n  return c;\n}', hint='Close over the object instead of using <code>this</code>.', why='A class field arrow, <code>inc = () => this.count++</code>, does the same thing inside a class.'),
    ex('miniloop', 'x', 'A tiny event loop', '<p>Write <code>runLoop(jobs)</code>. Each job is <code>{ kind, name }</code> where kind is <code>"sync"</code>, <code>"micro"</code>, <code>"timer"</code> or <code>"immediate"</code>. Return the names in the order Node.js would run them from the main script: all sync jobs, then all micro jobs, then timers, then immediates, each group keeping its input order.</p>',
       'function runLoop(jobs) {\n  \n}\n',
       [('runLoop([{ kind: "timer", name: "t" }, { kind: "sync", name: "s1" }, { kind: "micro", name: "m" }, { kind: "immediate", name: "i" }, { kind: "sync", name: "s2" }])', ['s1', 's2', 'm', 't', 'i']),
        ('runLoop([{ kind: "micro", name: "a" }, { kind: "micro", name: "b" }])', ['a', 'b']), ('runLoop([])', [])],
       'function runLoop(jobs) {\n  const order = ["sync", "micro", "timer", "immediate"];\n  return order.flatMap(kind => jobs.filter(j => j.kind === kind).map(j => j.name));\n}', hint='Go through the kinds in a fixed order and filter the jobs for each one.', why='Real loops also run new microtasks created by a timer before the next timer, which is the "between every callback" rule.'),
]

T = {
    'slug': 'js-engine', 'title': 'How JavaScript really works', 'short': 'Engine internals', 'emoji': '🔬', 'module': MODULE, 'minutes': 20,
    'lead': 'What the engine does with your code: execution contexts and the call stack, hoisting and the scope chain, the five rules of this, the Node.js event loop phase by phase, V8 hidden classes and inline caches, and generational garbage collection.',
    'desc': 'JavaScript internals: execution context, call stack, hoisting, TDZ, scope chain, this binding rules, Node.js event loop phases, nextTick, setImmediate, V8 JIT, hidden classes, inline caches and garbage collection.',
    'summary': 'The call stack and stack traces, the creation phase with hoisting, the temporal dead zone and lexical scope, the five rules of this and how methods lose it, the Node.js event loop phases with nextTick and microtasks, V8 compilers, hidden classes and inline caches, generational garbage collection, and a page object that crashes inside a retry helper.',
    'keywords': ['execution context', 'call stack', 'hoisting', 'TDZ', 'scope chain', 'this', 'bind', 'event loop phases', 'process.nextTick', 'setImmediate', 'V8', 'hidden class', 'inline cache', 'garbage collection', 'JavaScript internals', 'interview'],
    'qa_intro': 'Testers who know the engine read stack traces faster, explain odd log orders, and recognise the "this is undefined" crash in page objects at a glance.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
