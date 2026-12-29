# Chapter 7: Map, Set and the new Set methods, weak collections, iterators and iterator helpers, generators, symbols.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('📦', 'Working with data', 'js-data', 'Objects, arrays, text, numbers, dates, JSON and collections: the data every app and every test handles.')

CODES = {
    'binary': run('''
// An ArrayBuffer is raw memory. Typed arrays and DataView are windows onto it.
const buf = new ArrayBuffer(8);
const bytes = new Uint8Array(buf);
const words = new Uint32Array(buf);
words[0] = 0x12345678;
console.log("bytes after one 32 bit write:", [...bytes.slice(0, 4)].map(b => b.toString(16)));   // little endian on this CPU

// Fixed size and fixed type: values wrap or are clamped
const small = new Uint8Array([250, 255, 256, -1]);
console.log("Uint8Array:", [...small], "| clamped:", [...new Uint8ClampedArray([250, 255, 256, -1])]);

// DataView reads any type at any position, with the byte order you choose (network protocols, file headers)
const header = new DataView(new ArrayBuffer(6));
header.setUint16(0, 0x4241);                      // "BA" magic number, big endian by default
header.setUint32(2, 1_000_000, true);             // little endian length
console.log(header.getUint16(0).toString(16), header.getUint32(2, true), new Uint8Array(header.buffer));

// Text to bytes and back
const encoded = new TextEncoder().encode("₹99 ✓");
console.log(encoded.length, "bytes for", "₹99 ✓".length, "UTF-16 units:", new TextDecoder().decode(encoded));

// subarray shares memory, slice copies
const all = new Uint8Array([1, 2, 3, 4]);
const view = all.subarray(1, 3), copy = all.slice(1, 3);
view[0] = 99;
console.log([...all], [...copy]);

// Files: the first bytes tell you the real type, whatever the extension says
const png = Uint8Array.fromHex("89504e470d0a1a0a0000000d");
const isPng = [0x89, 0x50, 0x4e, 0x47].every((b, i) => png[i] === b);
console.log("is png:", isPng, "| base64:", png.toBase64());
''', 'Raw bytes: ArrayBuffer, typed arrays, DataView and encodings'),
    'shared': run('''
import { Worker } from "node:worker_threads";

// A SharedArrayBuffer is memory that several threads see at the same time
const shared = new SharedArrayBuffer(4);
const counter = new Int32Array(shared);

const code = `
  const { workerData } = require("node:worker_threads");
  const counter = new Int32Array(workerData);
  for (let i = 0; i < 100000; i++) Atomics.add(counter, 0, 1);   // one indivisible read, add and write
`;
const workers = [1, 2, 3, 4].map(() => new Worker(code, { eval: true, workerData: shared }));
await Promise.all(workers.map(w => new Promise(r => w.on("exit", r))));
console.log("4 workers x 100000 with Atomics.add:", Atomics.load(counter, 0));
''', 'SharedArrayBuffer and Atomics across worker threads', play=False),
    'map': run('''
const tokens = new Map();
tokens.set("admin", "tok-a1");
tokens.set("customer", "tok-c9");
console.log(tokens.get("admin"), tokens.has("guest"), tokens.size);

const visits = new Map();
const page = { url: "/cart" };          // an object as a key, which plain objects cannot do
visits.set(page, 3);
console.log(visits.get(page));

for (const [role, token] of tokens) console.log(role, "->", token);   // insertion order
console.log([...tokens.keys()], Object.fromEntries(tokens));

tokens.delete("customer");
console.log(tokens);
''', 'Map: a dictionary with any kind of key'),
    'map-vs-object': run('''
const asObject = {};
asObject["1"] = "string key";
asObject[1] = "number key";               // object keys are always strings, so this overwrites
console.log(Object.keys(asObject).length);

const asMap = new Map([["1", "string key"], [1, "number key"]]);
console.log(asMap.size);

const counts = new Map();
for (const word of "to be or not to be".split(" ")) {
  counts.set(word, (counts.get(word) ?? 0) + 1);
}
console.log(counts);
console.log(counts.getOrInsert("maybe", 0), counts.size);   // ES2026: read or insert in one step
''', 'When a Map beats a plain object'),
    'set': run('''
const seen = new Set(["chromium", "firefox"]);
seen.add("webkit").add("chromium");      // duplicates are ignored
console.log(seen.size, seen.has("firefox"));

const expected = new Set(["Home", "Shop", "Deals", "Help", "Account"]);
const actual = new Set(["Home", "Shop", "Help", "Account", "Blog"]);

console.log("missing:", [...expected.difference(actual)]);      // ES2025 Set methods
console.log("extra:", [...actual.difference(expected)]);
console.log("both:", [...expected.intersection(actual)]);
console.log("all:", [...expected.union(actual)].length);
console.log("changed:", [...expected.symmetricDifference(actual)]);
console.log(new Set(["Home", "Shop"]).isSubsetOf(actual), expected.isDisjointFrom(new Set(["Login"])));
''', 'Set and the ES2025 set operations'),
    'weak': run('''
const meta = new WeakMap();      // keys must be objects and do not keep them alive
function track(element) {
  meta.set(element, { clicks: (meta.get(element)?.clicks ?? 0) + 1 });
}
const button = { id: "buy" };
track(button); track(button);
console.log(meta.get(button));
console.log(meta.has({ id: "buy" }));   // a different object

const cache = new WeakRef({ big: "report data" });
console.log(cache.deref()?.big);        // may be undefined once memory is reclaimed
''', 'WeakMap and WeakRef'),
    'iterables': run('''
const word = "QA";
const it = word[Symbol.iterator]();      // every iterable hands out an iterator
console.log(it.next(), it.next(), it.next());

// spread, for...of, destructuring and Array.from all use the same protocol
console.log([..."hey"], Array.from(new Set([3, 3, 4])));
const [first, ...rest] = new Map([["a", 1], ["b", 2]]);
console.log(first, rest);

const countdown = {
  from: 3,
  [Symbol.iterator]() {
    let n = this.from;
    return { next: () => (n > 0 ? { value: n--, done: false } : { value: undefined, done: true }) };
  },
};
console.log([...countdown]);
for (const n of countdown) console.log("T minus", n);
''', 'The iteration protocol'),
    'helpers': run('''
// ES2025 iterator helpers: map, filter, take, drop, flatMap, reduce, some, every, find, toArray.
// They work lazily, one value at a time, on any iterator.
function* naturals() {
  let n = 1;
  while (true) yield n++;                 // an endless sequence is fine when consumed lazily
}

const firstEvenSquares = naturals()
  .map(n => n * n)
  .filter(n => n % 2 === 0)
  .take(4)
  .toArray();
console.log(firstEvenSquares);

const map = new Map([["a", 1], ["b", 2], ["c", 3]]);
console.log(map.values().filter(v => v > 1).toArray());
console.log(Iterator.from({ next: () => ({ value: 7, done: false }) }).take(3).toArray());
''', 'Iterator helpers'),
    'generator': run('''
function* idMaker(prefix) {
  let n = 1;
  while (true) {
    const reset = yield `${prefix}-${String(n).padStart(4, "0")}`;
    n = reset ? 1 : n + 1;
  }
}

const ids = idMaker("TC");
console.log(ids.next().value);
console.log(ids.next().value);
console.log(ids.next(true).value);      // a value passed to next() comes out of yield
console.log(ids.next().value);

function* steps() {
  console.log("  (running until the first yield)");
  yield "open";
  console.log("  (resumed)");
  yield "click";
  return "done";
}
const g = steps();
console.log("created, nothing ran yet");
console.log(g.next());
console.log(g.next());
console.log(g.next());
console.log(g.next());
''', 'Generators pause and resume'),
    'async-gen': run('''
// A fake paginated API: 7 users, 3 per page
const ALL = ["asha", "ravi", "mei", "omar", "lena", "ken", "zoe"];
async function fetchPage(page) {
  await new Promise(r => setTimeout(r, 10));     // pretend network time
  const start = (page - 1) * 3;
  return { users: ALL.slice(start, start + 3), next: start + 3 < ALL.length ? page + 1 : null };
}

async function* allUsers() {
  let page = 1;
  while (page) {
    const body = await fetchPage(page);
    console.log(`  fetched page ${page}`);
    yield* body.users;                            // hand out each user of the page
    page = body.next;
  }
}

for await (const user of allUsers()) {
  console.log(user);
  if (user === "omar") break;                     // stop early: later pages are never fetched
}

console.log(await Array.fromAsync(allUsers()));
''', 'Async generators for paginated APIs'),
    'symbols': run('''
const id = Symbol("id");
const user = { name: "Asha", [id]: 42 };
console.log(user[id], Object.keys(user), JSON.stringify(user));   // symbol keys are hidden from most tools
console.log(Symbol("x") === Symbol("x"), Symbol.for("x") === Symbol.for("x"));

const money = {
  amount: 2695,
  [Symbol.toPrimitive](hint) {
    return hint === "number" ? this.amount : `₹${this.amount.toLocaleString("en-IN")}`;
  },
};
console.log(`${money}`, +money, money * 2);
''', 'Symbols and well known symbols'),
    'scenario': run('''
// Compare the menu a page shows with the menu the spec asks for, then read every page of the user list.
const specMenu = ["Home", "Shop", "Deals", "Help", "Account"];
const shownMenu = ["Home", "Shop", "Help", "Help", "Account", "Blog"];

const expected = new Set(specMenu);
const actual = new Set(shownMenu);
const report = {
  missing: [...expected.difference(actual)],
  unexpected: [...actual.difference(expected)],
  duplicated: shownMenu.filter((item, i) => shownMenu.indexOf(item) !== i),
  sameOrder: specMenu.filter(x => actual.has(x)).join() === [...actual].filter(x => expected.has(x)).join(),
};
console.log(report);

async function* pages(total, size) {
  for (let start = 0; start < total; start += size) {
    yield Array.from({ length: Math.min(size, total - start) }, (_, i) => `user${start + i + 1}`);
  }
}
let count = 0;
for await (const page of pages(23, 10)) {
  count += page.length;
  console.log(`page of ${page.length}, first ${page[0]}`);
}
console.log("total users:", count);
''', 'Compare menus and walk every page'),
}

PARTS = [
    part('map', '🗺️', 'Map', '''
<h3>The cloakroom at the theatre</h3>
<p>You hand in your coat at the theatre and get a small metal tag. Later you hand over the tag and get your coat back. The woman at the counter does not search. She looks at the tag and goes straight to the hook. And the tag can be anything, a number, a coloured button, a playing card, as long as it is unmistakable.</p>
<p>A <b>Map</b> is such a cloakroom. For every <b>key</b> there is one <b>value</b>. You put something in with <code>set</code> and get it back with <code>get</code>. An ordinary object can do something similar, but it accepts only text as a key. If you hand it a number, it writes the number down as text. A Map takes the key as it is, even a whole object.</p>
[[map]]
<p>First two access tokens are stored under two roles, and <code>size</code> says there are 2. Then something happens that an object cannot do. The page itself, an object, is the tag. <code>visits.get(page)</code> gives 3. A Map also remembers in which order things were handed in, so the loop delivers admin before customer.</p>
[[map-vs-object]]
<p>In the first part an object gets a value under the text &ldquo;1&rdquo; and one under the number 1. Afterwards it has a single entry, because both have become the same text, and the second one has overwritten the first. The Map keeps both apart.</p>
<p>Then the program counts words. For each word it asks: what is the number so far. If there is none, take 0. Then one more. At the end &ldquo;to&rdquo; and &ldquo;be&rdquo; each stand there with 2. This pattern of get, add and set is the most frequent use of a Map. Since 2026 there is <code>getOrInsert</code>, which does the first half in one step.</p>
<div class="tip">Use a plain object for fixed shapes such as a user or a config. Use a Map for lookups that grow at run time: caches, counters, "element to data" tables. <code>getOrInsert</code> and <code>getOrInsertComputed</code> (ES2026) replace the "get, check, set" dance.</div>
<p class="key">A Map finds a value by its key in one step. It accepts any kind of key, keeps the order and knows its size.</p>
<p>A simple question helps with the choice. Do you know the names of the fields while you are writing the program? A user always has a name and an address, so that is an object. Or do they arise only while it is running, such as the words of a text? Then it is a Map.</p>
<div class="qa-box">A Map is a clean way to cache one login token per role during a test run, so each role logs in once: <code>tokens.getOrInsertComputed(role, () =&gt; login(role))</code> for a synchronous helper, or the get, check and set steps around an <code>await</code>.</div>
''', qa=True, kw=['Map', 'set', 'get', 'has', 'delete', 'size', 'insertion order', 'object keys', 'counter', 'getOrInsert', 'cache']),
    part('set', '🧺', 'Set and set operations', '''
<h3>The guest list at the door</h3>
<p>At the door of a wedding hall somebody stands with a list. A name is either on it or it is not. It cannot be on it twice, and if an uncle has been added by two aunts, he is still only one uncle.</p>
<p>A <b>Set</b> is such a list. Everything in it is there exactly once. <code>add</code> puts something in, <code>has</code> asks whether it is there. If you add the same thing again, nothing happens.</p>
[[set]]
<p>After &ldquo;chromium&rdquo; has been added for the second time, the size is still 3. Then comes the part for which you will really love Sets. Two menus are compared, the one the plan asks for and the one that is actually on the page.</p>
<p><code>difference</code> means: what is in the first and not in the second. So &ldquo;Deals&rdquo; is missing. Turned around, &ldquo;Blog&rdquo; is too much. <code>intersection</code> is what both have, <code>union</code> is everything together, and <code>symmetricDifference</code> is what stands in exactly one of the two. You may remember the two overlapping circles from school. These are the same operations.</p>
<div class="tw"><table class="jt"><tr><th>Method</th><th>Returns</th></tr>
<tr><td><code>a.union(b)</code></td><td>everything in either</td></tr>
<tr><td><code>a.intersection(b)</code></td><td>only what is in both</td></tr>
<tr><td><code>a.difference(b)</code></td><td>in a but not in b</td></tr>
<tr><td><code>a.symmetricDifference(b)</code></td><td>in exactly one of them</td></tr>
<tr><td><code>a.isSubsetOf(b)</code>, <code>isSupersetOf</code>, <code>isDisjointFrom</code></td><td>true or false</td></tr>
</table></div>
<p class="key">A Set holds each value once. With difference in both directions you see at once what is missing and what is too much.</p>
<p>Before these methods existed, people wrote two loops inside each other for this. That worked, but the reader had to find out for themselves what was meant. Now it says so.</p>
<p>One thing to watch out for. For a Set, two objects with the same contents are two different things, just as they are for <code>===</code>. If you throw in <code>{ id: 1 }</code> twice, there are two in it.</p>
<div class="qa-box">Checking a dropdown, a menu or a list of columns against the spec is a set comparison. Report <code>expected.difference(actual)</code> as missing and <code>actual.difference(expected)</code> as unexpected, and the failure message says exactly what is wrong.</div>
''', qa=['Playwright', 'Cypress', 'Selenium'], kw=['Set', 'unique', 'add', 'has', 'union', 'intersection', 'difference', 'symmetricDifference', 'isSubsetOf', 'compare lists', 'missing items']),
    part('weak', '🪶', 'WeakMap, WeakSet and WeakRef', '''
<h3>Notes on a neighbour&rsquo;s umbrella</h3>
<p>You look after the umbrella stand of an office building. For every umbrella you note on a slip of paper how often it was borrowed. When somebody takes their umbrella home for good, the slip is of no use any more. In an ordinary drawer the slips pile up year after year, for umbrellas that have long since ended up in the bin.</p>
<p>A <b>WeakMap</b> is a drawer in which such slips vanish by themselves. The key is an object. If nobody else in the program uses this object any longer, the cleaner from {{ch:js-how-it-runs}} may take it away, and the entry goes with it. In an ordinary Map the entry would hold on to the object, and it could never be cleared away.</p>
[[weak]]
<p>The button is clicked twice, and the note says 2. In the second line of the output the program asks with an object that looks exactly the same. The answer is <code>false</code>, since it is a different button. The third line shows a <b>WeakRef</b>, a hint to an object that does not hold on to it. <code>deref()</code> asks: are you still there.</p>
<p class="key">A WeakMap stores extra information about an object without keeping it alive. When the object is no longer needed, the note disappears with it.</p>
<p>You cannot count or list the contents of a WeakMap. That is intended. When the cleaner comes is not fixed, so the answer could be different every time.</p>
<p>In your own programs you will rarely need this. But if you want to attach something to elements that belong to somebody else, such as the buttons of a page, think of the umbrella stand. A normal Map there is a classic reason why a page gets slower and slower after hours.</p>
''', kw=['WeakMap', 'WeakSet', 'WeakRef', 'FinalizationRegistry', 'garbage collection', 'memory leak']),
    part('iterators', '🔁', 'Iterators and iterator helpers', '''
<h3>The ticket roll</h3>
<p>At the cheese counter hangs a roll with numbers. You pull and get 41. The next person pulls and gets 42. Nobody has to know how long the roll is. At some point it is empty, and then you see it.</p>
<p>In JavaScript this is an <b>iterator</b>. It has one single button, <code>next()</code>. Each press gives an answer with two fields: <code>value</code>, the next piece, and <code>done</code>, whether the roll is finished. Everything that can give you such a roll is called <b>iterable</b>: lists, texts, Maps, Sets and much more.</p>
[[iterables]]
<p>The first output shows the roll of the word &ldquo;QA&rdquo;. Q, not finished. A, not finished. Then nothing, finished. A <code>for...of</code> loop does exactly this for you behind the scenes. It presses until <code>done</code> is true. The three dots and destructuring do it too. That is why all of them work with so many different things: they need only this one button.</p>
<p>In the lower part an object gets a roll of its own. Under the special key <code>Symbol.iterator</code> stands a function which hands out the roll. From now on the countdown can be used in a loop as if it were a list.</p>
<p class="key">An iterator hands out one value at a time through next(). Anything that offers one works with for...of, spread and destructuring.</p>
<h3>Only as much as is needed</h3>
<p>A list method such as <code>map</code> works through everything at once. If you want only the first four results from a million, that is a lot of wasted effort. The <b>iterator helpers</b> work differently. They pull one ticket, take it through all stations, and only then pull the next.</p>
[[helpers]]
<p><code>naturals</code> delivers 1, 2, 3 and so on without end. With a normal list this would be impossible. Here it is not, because nobody pulls the whole roll. Each number is squared, the odd ones are dropped, and after four results <code>take(4)</code> says enough. The result is 4, 16, 36, 64. In total only eight numbers were pulled.</p>
<p>This manner of working is called <b>lazy</b>, and in this case that is a compliment.</p>
''', kw=['iterable', 'iterator', 'Symbol.iterator', 'next', 'done', 'iteration protocol', 'iterator helpers', 'take', 'drop', 'toArray', 'Iterator.from', 'lazy evaluation']),
    part('generators', '⏯️', 'Generators and async generators', '''
<h3>The storyteller who stops in the middle</h3>
<p>A grandfather in Jaisalmer tells his grandchildren a story. Every evening he stops at an exciting point. &ldquo;To be continued tomorrow.&rdquo; The next evening he goes on at exactly the same place. He has not started again from the beginning, and he has not forgotten who is hiding in the cupboard.</p>
<p>An ordinary function tells its story in one go. A <b>generator</b> can stop. It is written with a star, <code>function*</code>, and at every <code>yield</code> it hands something out and falls asleep. At the next <code>next()</code> it wakes up in the same place, with all its variables.</p>
<div class="viz" data-viz="lanes" data-k="gen"></div>
<p>Pay attention to the first step. Calling <code>steps()</code> runs nothing at all. The grandfather has sat down, but nobody has yet said: go on. Only the first <code>next()</code> brings the first sentence.</p>
[[generator]]
<p>The upper part makes numbers for test cases: TC-0001, TC-0002. Look at the third call, <code>next(true)</code>. What you put into <code>next</code> comes out of the waiting <code>yield</code> on the other side. So the caller can say something to the sleeping function, here &ldquo;please start again&rdquo;. The next number is TC-0001 again.</p>
<p>The lower part prints a line whenever something really runs. &ldquo;created, nothing ran yet&rdquo; stands above &ldquo;running until the first yield&rdquo;. This proves that nothing happens until somebody asks.</p>
<p class="key">A generator stops at every yield and continues at the same place with the next call. It produces values only when somebody asks for them.</p>
<h3>Turning pages in a catalogue</h3>
<p>Many servers do not send all the data at once. They send page 1 and a note: &ldquo;continued on page 2&rdquo;. An <b>async generator</b> hides this turning of pages. It can wait for the network between two values.</p>
[[async-gen]]
<p><code>allUsers</code> fetches a page, hands out its people one after the other, and fetches the next only when somebody wants to go on. The loop outside knows nothing of pages. It sees people. When it finds omar, it stops. Look at the output: page 3 was not fetched in this run. Below, <code>Array.fromAsync</code> collects everybody, and there all three pages appear.</p>
<p><code>yield*</code> with the star means: pass on everything from this list, one after the other.</p>
<div class="qa-box">Paginated endpoints are a classic API test target: page sizes, the last page, an empty page, a stable order across pages. An async generator gives you every item in one loop, and <code>Array.fromAsync</code> collects them for one big assertion.</div>
''', qa=['Jest', 'Playwright'], qa_why='API tests often have to walk paginated endpoints, and async generators make that a plain loop.',
        kw=['generator', 'function*', 'yield', 'yield*', 'next', 'lazy', 'async generator', 'for await', 'pagination', 'Array.fromAsync']),
    part('binary', '🧱', 'Binary data: ArrayBuffer, typed arrays and DataView', '''
<h3>Under the picture there are only dots</h3>
<p>If you look at a photograph in a newspaper through a magnifying glass, you no longer see a face. You see dots. Texts, pictures and music are the same in a computer. Underneath they consist of <b>bytes</b>, which are numbers from 0 to 255.</p>
<p>Most of the time you do not need to know this. But as soon as you deal with files, pictures or the network, you get such bytes in your hand. An <b>ArrayBuffer</b> is a strip of memory with a fixed length. You cannot read it directly. You need a pair of glasses for it, called a <b>view</b>. With one pair you see every byte separately, with another you see four bytes at a time as one large number.</p>
<div class="viz" data-viz="lanes" data-k="bytes"></div>
<p>The strip on the left is always the same. When a value is written through one pair of glasses, it changes in the other column too. No copy has been made. Two people are looking at one strip.</p>
[[binary]]
<p>Let us pick out the most important lines. A large number is written, and its bytes appear in reverse order: 78, 56, 34, 12. Most computers put the smallest part first. This is called <b>little endian</b>. On the network the order is usually the other way round. Two people write the same date, one with the day first and the other with the year first. You have to know what has been agreed.</p>
<p>In the second line 256 is written into a place that can hold at most 255. It becomes 0, like the mileage counter of an old car that jumps to zero after 99,999. The variant for pictures stops at 255 instead, so that a very bright dot does not suddenly turn black.</p>
<p>And look at the line with the rupee sign: 9 bytes for 5 characters. If a database allows 10 bytes, that is something quite different from 10 letters.</p>
<p>In the last line the program recognises a picture. PNG files always begin with the same bytes. Whoever checks these cannot be fooled by a wrong file name.</p>
<ul>
<li>Typed arrays have a <b>fixed length and type</b>. Writing 256 into a <code>Uint8Array</code> wraps around to 0, and <code>Uint8ClampedArray</code>, used for canvas pixels, clamps it to 255 instead.</li>
<li><b>Byte order</b> (endianness) decides which byte comes first. Most computers store numbers little endian, while network protocols and many file formats use big endian. <code>DataView</code> lets you choose on every read and write.</li>
<li><code>TextEncoder</code> and <code>TextDecoder</code> turn text into UTF-8 bytes and back. The rupee sign takes 3 bytes, which is why a byte limit and a character limit are different things.</li>
<li><code>subarray</code> is another view on the same memory, <code>slice</code> is a copy. Mixing them up is a classic bug.</li>
</ul>
<p class="key">An ArrayBuffer is raw memory, and typed arrays and DataView are ways of looking at it. Several views can share the same bytes.</p>
<h3>Four people, one tally sheet</h3>
[[shared]]
<p>Normally each thread works with its own copy. A <b>SharedArrayBuffer</b> is a sheet on which several people write at the same time. If two of them read &ldquo;17&rdquo; at the same moment and both write &ldquo;18&rdquo;, one stroke has been lost. <code>Atomics.add</code> makes reading and writing one single move into which nobody can interfere. So four times 100,000 is exactly 400,000, in every run.</p>
<div class="qa-box">Testers meet binary data in file upload and download tests. Check the first bytes (the "magic number") to prove a downloaded report is really a PDF or PNG, compare file sizes in bytes, and hash files with <code>crypto.subtle.digest</code> to prove two downloads are identical.</div>
''', qa=['Playwright', 'Node.js'], qa_why='Upload and download tests check real bytes: file signatures, sizes and hashes.',
        kw=['ArrayBuffer', 'typed array', 'Uint8Array', 'Int32Array', 'Float64Array', 'Uint8ClampedArray', 'DataView', 'endianness', 'little endian', 'big endian', 'TextEncoder', 'TextDecoder', 'UTF-8', 'subarray', 'slice', 'SharedArrayBuffer', 'Atomics', 'magic number', 'file signature']),
    part('symbols', '🔣', 'Symbols', '''
<h3>The invisible stamp</h3>
<p>On the back of some banknotes there is a mark that you see only under a special lamp. In daily life it disturbs nobody. Whoever has the lamp finds it.</p>
<p>A <b>symbol</b> is a key that is guaranteed to be unique and that most tools overlook. You create one with <code>Symbol("id")</code>. The word in brackets is only a label for people. If you create two with the same label, they are still two.</p>
[[symbols]]
<p>The user has a name and a hidden number, 42. If you ask for the keys, you see only the name. In the JSON text it is missing too. Whoever has the symbol <code>id</code> in hand can read it. In the second line two symbols are compared and are not equal. With <code>Symbol.for</code> you fetch one from a common register, and there you do get the same one.</p>
<p>The lower part shows the second use. JavaScript itself has a few well known symbols with which you can tell your object how to behave. <code>Symbol.toPrimitive</code> answers the question: what are you as a text, and what are you as a number. That is how the same amount becomes &ldquo;₹2,695&rdquo; in a sentence and 2695 in a calculation.</p>
<p class="key">A symbol is a unique key that ordinary tools skip. The well known symbols are the places where your own objects join in with loops, conversions and other parts of the language.</p>
<p>You have already met one of them without a great announcement: <code>Symbol.iterator</code>, which made the countdown usable in a loop. {{Ch:js-modern}} shows another, <code>Symbol.dispose</code>, for clearing up after yourself.</p>
<p>For everyday work it is enough to recognise symbols when you see them. You will read them more often than write them.</p>
''', kw=['Symbol', 'Symbol.for', 'unique key', 'well known symbols', 'Symbol.iterator', 'Symbol.toPrimitive', 'Symbol.asyncIterator']),
    part('scenario', '🎬', 'Real world scenario: compare a menu and walk every page', '''
<h3>Checking the menu card and counting the guests</h3>
<p>A restaurant has new menu cards printed. The cook holds the old list next to the new card. What is missing. What is on it that nobody ordered. Is something there twice. He does not need to compare every dish with every other dish. He has two lists, and that is enough.</p>
<div class="scenario"><b>The situation</b>A release changed the site menu. You must report which items the spec asks for but the page lacks, which the page has that the spec does not mention, any duplicates, and whether the shared items keep their order. Then you must count every user across a paginated list.</div>
[[scenario]]
<p>First the two menus become Sets, and <code>difference</code> in both directions names &ldquo;Deals&rdquo; as missing and &ldquo;Blog&rdquo; as unexpected. For the duplicates the program needs the original list, because in the Set they have already disappeared. It asks for each entry: is this the first place where you appear. For the second &ldquo;Help&rdquo; the answer is no.</p>
<p>The question about the order is answered by comparing only what both have in common. If one compared everything, the missing &ldquo;Deals&rdquo; would shift all the rest, and the report would show an error that is none.</p>
<p>Below, an async generator goes through the pages of the user list, 10, 10 and 3, and the loop adds up to 23.</p>
<h3>A second example: the library van in Telavi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Nino drives a library van through the villages around Telavi. In spring she has to check whether all the books are still there. In the van stand about 2,000 books, and the list in the town hall has 2,000 lines. In the past two people sat there for a whole day. One read aloud, the other searched.</p>
<p>Her cousin Giorgi scans the numbers of the books in the van and puts them in a Set. The list from the town hall becomes a second one. Then he writes one line for &ldquo;on the list but not in the van&rdquo; and one for &ldquo;in the van but not on the list&rdquo;. The first gives 14 books, the second 3. The whole calculation takes less time than it takes to pour a cup of tea.</p>
<p>Nino looks at the three extra ones. &ldquo;These belong to the school in the next village. The children put them back on the wrong shelf.&rdquo; Then she looks at the 14. &ldquo;Nine of them are with my aunt.&rdquo; That makes five that are really missing.</p>
<p>A week later Giorgi wants to show the whole list on a small device in the van, and it gets stuck while loading. He had fetched all 2,000 at once. With an async generator he now fetches 50 at a time, and only when Nino scrolls on. Most days she never gets past the second page.</p>
<h3>A wrong belief: these are things for clever people only</h3>
<p>Many programmers use lists for everything and are happy with it. Up to a few hundred entries that works well. But the reason to reach for a Set or a Map is not speed in the first place. It is that the code then says what you mean. &ldquo;Is it in there&rdquo; and &ldquo;what is missing&rdquo; are questions people ask. With a Set they stand in the program as they would in a conversation.</p>
<p class="key">Turn both lists into Sets and take the difference both ways. Hide the turning of pages in an async generator, so that the rest of the program sees one simple stream.</p>
<h3>What you should take with you</h3>
<p>A Map is a cloakroom, a Set is a guest list, and a WeakMap is a drawer whose slips disappear with the thing they describe. Iterators hand out one piece at a time, generators can stop in the middle, and together they make it possible to work with things that are too long or too slow to have all at once. Bytes are what everything consists of underneath, and you need glasses to look at them.</p>
<p>Something for today: write down ten things you bought last week and ten things from this week&rsquo;s shopping list. Make two Sets and let the program tell you what you buy every week, and what is new. Then do it once more with two loops, and compare which version you would rather explain to somebody.</p>
''', qa=True, kw=['compare menu', 'expected vs actual', 'set difference', 'duplicates', 'pagination', 'async generator', 'for await']),
]

LANES = {
    'bytes': {'t': 'Three views on the same eight bytes',
              'code': 'const buf = new ArrayBuffer(8);\nconst bytes = new Uint8Array(buf);\nconst words = new Uint32Array(buf);\nwords[0] = 0x12345678;\nbytes[4] = 255;',
              'lanes': ['Raw memory (8 bytes)', 'Uint8Array view', 'Uint32Array view'], 'tone': [5, 2, 3],
              'steps': [{'l': 1, 'v': [['00 00 00 00 00 00 00 00'], [], []], 'm': 'new ArrayBuffer(8) reserves 8 bytes, all zero. You cannot read them without a view.'},
                        {'l': 2, 'v': [['00 00 00 00 00 00 00 00'], ['[0, 0, 0, 0, 0, 0, 0, 0]'], []], 'm': 'A Uint8Array sees every byte as its own number from 0 to 255. Length 8.'},
                        {'l': 3, 'v': [['00 00 00 00 00 00 00 00'], ['[0, 0, 0, 0, 0, 0, 0, 0]'], ['[0, 0]']], 'm': 'A Uint32Array sees the same memory as two numbers of 4 bytes each. Length 2. Nothing was copied.'},
                        {'l': 4, 'v': [['78 56 34 12 00 00 00 00'], ['[120, 86, 52, 18, 0, 0, 0, 0]'], ['[305419896, 0]']], 'm': 'Writing one 32 bit number fills 4 bytes. On a little endian CPU the lowest byte, 78, is stored first. The byte view sees the change at once.'},
                        {'l': 5, 'v': [['78 56 34 12 ff 00 00 00'], ['[120, 86, 52, 18, 255, 0, 0, 0]'], ['[305419896, 255]']], 'm': 'Writing one byte through the byte view changes the second 32 bit number too. All views share one memory.'}]},

    'gen': {'t': 'A generator pauses at every yield', 'code': 'function* steps() {\n  yield "open";\n  yield "click";\n  return "done";\n}\nconst g = steps();\ng.next();\ng.next();\ng.next();',
            'lanes': ['Caller', 'Generator', 'next() returned'], 'tone': [2, 3, 1],
            'steps': [{'l': 6, 'v': [['g = steps()'], ['paused before line 2'], []], 'm': 'Calling steps() runs nothing. It only creates the paused generator g.'},
                      {'l': [7, 2], 'v': [['g.next()'], ['runs to yield "open"', 'paused'], ['{ value: "open", done: false }']], 'm': 'The first next() runs the body until the first yield and hands out its value.'},
                      {'l': [8, 3], 'v': [['g.next()'], ['resumes after yield', 'runs to yield "click"', 'paused'], ['{ value: "open", done: false }', '{ value: "click", done: false }']], 'm': 'The next call resumes exactly where it stopped.'},
                      {'l': [9, 4], 'v': [['g.next()'], ['runs to return', 'finished'], ['{ value: "open", done: false }', '{ value: "click", done: false }', '{ value: "done", done: true }']], 'm': 'return ends the generator. done becomes true. for...of ignores this final value.'}]},
}

INFO = {'title': 'Collections that do one job well', 'panels': [
    panel([['e', '🗺️'], ['t', 'map.set(page, 3)', {'b': 1}]], 'Map', 'Any value can be a key.', 'Great for caches and counters that grow while the program runs.'),
    panel([['e', '🧺'], ['t', 'expected.difference(actual)', {'b': 1, 'size': 11}]], 'Set', 'Unique values with real set operations.', 'Missing and unexpected items fall out in one line each.'),
    panel([['e', '🔁'], ['t', '{ value, done }', {'b': 1}]], 'Iterators', 'One value at a time, on demand.', 'for...of, spread and destructuring all use this protocol.'),
    panel([['e', '⏯️'], ['t', 'yield, pause, resume', {'b': 1}]], 'Generators', 'Functions that pause.', 'Async generators turn paginated APIs into simple loops.')],
    'remember': 'Set for unique, Map for lookups, generators for sequences you consume one by one.'}

REAL = [
    ['🧭', 'A navigation audit', 'A nightly job compares every menu on the site with the spec using Set.difference and posts the gaps to the team chat.'],
    ['🎟️', 'Ticket numbers', 'A generator hands out TC-0001, TC-0002 and so on to each new test case in a test management script.'],
    ['📜', 'Export every customer', 'An admin export reads a paginated customers API with an async generator and writes rows as they arrive.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers Map, Set and its new operations, weak collections, iterators, generators and symbols.',
        'यह अध्याय Map, Set और उसके नए operations, weak collections, iterators, generators और symbols सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ Map, Set ಮತ್ತು ಹೊಸ operations, weak collections, iterators, generators ಮತ್ತು symbols ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ Map, Set ଓ ଏହାର ନୂଆ operations, weak collections, iterators, generators ଓ symbols ଶିଖାଏ।',
        'يتناول هذا الفصل Map وSet وعملياتها الجديدة والمجموعات الضعيفة والمكررات والمولدات والرموز.',
        'Dieses Kapitel behandelt Map, Set und seine neuen Operationen, schwache Sammlungen, Iteratoren, Generatoren und Symbole.'),
    say('map', 'Map', 'A Map stores pairs with any kind of key, keeps insertion order and has a size. Use it for caches and counters.',
        'Map किसी भी तरह की key के साथ pairs रखता है, insertion order याद रखता है और उसका size होता है। Caches और counters के लिए इस्तेमाल करें।',
        'Map ಯಾವುದೇ key ಜೊತೆ pairs ಇಡುತ್ತದೆ, insertion order ನೆನಪಿಡುತ್ತದೆ, size ಇದೆ. Caches ಮತ್ತು counters ಗೆ ಬಳಸಿ.',
        'Map ଯେକୌଣସି key ସହ pairs ରଖେ, insertion order ମନେ ରଖେ ଏବଂ size ଅଛି। Caches ଓ counters ପାଇଁ ବ୍ୟବହାର କରନ୍ତୁ।',
        'يخزن Map أزواجًا بمفاتيح من أي نوع ويحفظ ترتيب الإدخال وله حجم. استخدمه للتخزين المؤقت والعدادات.',
        'Eine Map speichert Paare mit beliebigen Schlüsseln, behält die Reihenfolge und hat eine Größe. Ideal für Caches und Zähler.'),
    say('set', 'Set', 'A Set holds unique values. Union, intersection and difference compare two lists in one line, which makes expected against actual checks easy.',
        'Set unique values रखता है। Union, intersection और difference दो lists को एक line में compare करते हैं।',
        'Set unique values ಇಡುತ್ತದೆ. Union, intersection ಮತ್ತು difference ಎರಡು lists ಅನ್ನು ಒಂದು ಸಾಲಿನಲ್ಲಿ ಹೋಲಿಸುತ್ತವೆ.',
        'Set unique values ରଖେ। Union, intersection ଓ difference ଦୁଇଟି lists କୁ ଗୋଟିଏ ଧାଡ଼ିରେ ତୁଳନା କରନ୍ତି।',
        'تحتفظ Set بقيم فريدة. الاتحاد والتقاطع والفرق تقارن قائمتين في سطر واحد، مما يسهل فحص المتوقع مقابل الفعلي.',
        'Ein Set enthält eindeutige Werte. Vereinigung, Schnitt und Differenz vergleichen zwei Listen in einer Zeile.'),
    say('weak', 'Weak collections', 'Weak collections hold objects without keeping them alive, so entries can vanish. They help libraries avoid memory leaks.',
        'Weak collections objects को ज़िंदा रखे बिना रखते हैं, इसलिए entries गायब हो सकती हैं। ये libraries को memory leaks से बचाते हैं।',
        'Weak collections objects ಅನ್ನು ಜೀವಂತವಾಗಿಡದೆ ಇಡುತ್ತವೆ, entries ಕಾಣೆಯಾಗಬಹುದು. Libraries memory leaks ತಪ್ಪಿಸಲು ಬಳಸುತ್ತವೆ.',
        'Weak collections objects କୁ ଜୀବିତ ନରଖି ରଖନ୍ତି, ତେଣୁ entries ହଜିପାରେ। Libraries memory leaks ଏଡ଼ାଇବାକୁ ବ୍ୟବହାର କରନ୍ତି।',
        'تحتفظ المجموعات الضعيفة بالكائنات دون إبقائها حية، لذا قد تختفي المدخلات. تساعد المكتبات على تجنب تسرب الذاكرة.',
        'Schwache Sammlungen halten Objekte, ohne sie am Leben zu halten, Einträge können verschwinden. Bibliotheken vermeiden so Speicherlecks.'),
    say('iterators', 'Iterators', 'Iterables hand out values one at a time through next. Iterator helpers such as map, filter and take work lazily on any iterator.',
        'Iterables next से एक एक value देते हैं। map, filter और take जैसे iterator helpers किसी भी iterator पर lazily काम करते हैं।',
        'Iterables next ಮೂಲಕ ಒಂದೊಂದೇ value ಕೊಡುತ್ತವೆ. map, filter, take ನಂತಹ iterator helpers lazily ಕೆಲಸ ಮಾಡುತ್ತವೆ.',
        'Iterables next ମାଧ୍ୟମରେ ଗୋଟିଏ ଗୋଟିଏ value ଦିଅନ୍ତି। map, filter, take ପରି iterator helpers lazily କାମ କରନ୍ତି।',
        'تعطي القابلات للتكرار القيم واحدة تلو الأخرى عبر next. وتعمل مساعدات المكررات مثل map وfilter وtake بشكل كسول.',
        'Iterierbare liefern Werte einzeln über next. Iterator-Helfer wie map, filter und take arbeiten verzögert auf jedem Iterator.'),
    say('generators', 'Generators', 'A generator pauses at each yield and resumes on the next call. Async generators with for await turn paginated APIs into simple loops.',
        'Generator हर yield पर रुकता है और अगली call पर फिर चलता है। for await के साथ async generators paginated APIs को आसान loops बनाते हैं।',
        'Generator ಪ್ರತಿ yield ನಲ್ಲಿ ನಿಲ್ಲುತ್ತದೆ, ಮುಂದಿನ call ನಲ್ಲಿ ಮುಂದುವರಿಯುತ್ತದೆ. Async generators paginated APIs ಅನ್ನು ಸರಳ loops ಮಾಡುತ್ತವೆ.',
        'Generator ପ୍ରତ୍ୟେକ yield ରେ ଅଟକେ ଏବଂ ପରବର୍ତ୍ତୀ call ରେ ଚାଲେ। Async generators paginated APIs କୁ ସରଳ loops କରନ୍ତି।',
        'يتوقف المولد عند كل yield ويستأنف في الاستدعاء التالي. المولدات غير المتزامنة مع for await تحول واجهات الصفحات إلى حلقات بسيطة.',
        'Ein Generator pausiert bei jedem yield und macht beim nächsten Aufruf weiter. Asynchrone Generatoren machen seitenweise APIs zu einfachen Schleifen.'),
    say('binary', 'Binary data', 'An ArrayBuffer is raw memory. Typed arrays and DataView are views on it that read bytes as numbers. SharedArrayBuffer is shared between threads, and Atomics keeps updates safe.',
        'ArrayBuffer raw memory है। Typed arrays और DataView उस पर views हैं जो bytes को numbers की तरह पढ़ते हैं। SharedArrayBuffer threads में बँटता है और Atomics updates को सुरक्षित रखता है।',
        'ArrayBuffer raw memory. Typed arrays ಮತ್ತು DataView ಅದರ ಮೇಲಿನ views. SharedArrayBuffer threads ನಡುವೆ ಹಂಚಲ್ಪಡುತ್ತದೆ, Atomics updates ಸುರಕ್ಷಿತವಾಗಿಡುತ್ತದೆ.',
        'ArrayBuffer raw memory। Typed arrays ଓ DataView ଏହା ଉପରେ views। SharedArrayBuffer threads ମଧ୍ୟରେ ବଣ୍ଟା ହୁଏ, Atomics updates ସୁରକ୍ଷିତ ରଖେ।',
        'ArrayBuffer ذاكرة خام، والمصفوفات المحددة النوع وDataView نوافذ عليها تقرأ البايتات كأرقام. تتشارك الخيوط SharedArrayBuffer وتحمي Atomics التحديثات.',
        'Ein ArrayBuffer ist roher Speicher. Typisierte Arrays und DataView sind Sichten darauf. SharedArrayBuffer teilen sich Threads, Atomics hält Änderungen sicher.'),
    say('symbols', 'Symbols', 'Symbols are unique hidden keys. Well known symbols such as Symbol iterator let your objects work with the language.',
        'Symbols unique छिपी keys हैं। Symbol.iterator जैसे well known symbols आपके objects को language के साथ जोड़ते हैं।',
        'Symbols unique ಅಡಗಿದ keys. Symbol.iterator ನಂತಹ well known symbols ನಿಮ್ಮ objects ಅನ್ನು language ಜೊತೆ ಕೆಲಸ ಮಾಡಿಸುತ್ತವೆ.',
        'Symbols unique ଲୁଚିଥିବା keys। Symbol.iterator ପରି well known symbols ଆପଣଙ୍କ objects କୁ language ସହ କାମ କରାନ୍ତି।',
        'الرموز مفاتيح مخفية فريدة. الرموز المعروفة مثل Symbol.iterator تجعل كائناتك تعمل مع اللغة.',
        'Symbole sind eindeutige versteckte Schlüssel. Bekannte Symbole wie Symbol.iterator binden deine Objekte an die Sprache an.'),
    say('scenario', 'Scenario', 'Set operations report missing, unexpected and duplicated menu items, and an async generator counts users across pages.',
        'Set operations missing, unexpected और duplicate menu items बताते हैं, और async generator pages में users गिनता है।',
        'Set operations missing, unexpected ಮತ್ತು duplicate menu items ವರದಿ ಮಾಡುತ್ತವೆ, async generator pages ನಲ್ಲಿ users ಎಣಿಸುತ್ತದೆ.',
        'Set operations missing, unexpected ଓ duplicate menu items ଜଣାନ୍ତି, ଏବଂ async generator pages ରେ users ଗଣେ।',
        'تبلغ عمليات Set عن عناصر القائمة المفقودة وغير المتوقعة والمكررة، ويعد المولد غير المتزامن المستخدمين عبر الصفحات.',
        'Set-Operationen melden fehlende, unerwartete und doppelte Menüpunkte, ein asynchroner Generator zählt Nutzer über Seiten.'),
    say('practice', 'Hands-on', 'Practise unique lists, list differences, a range generator and a small LRU cache.',
        'Unique lists, list differences, range generator और एक छोटा LRU cache का अभ्यास करें।',
        'Unique lists, list differences, range generator ಮತ್ತು ಚಿಕ್ಕ LRU cache ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Unique lists, list differences, range generator ଓ ଛୋଟ LRU cache ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على القوائم الفريدة والفروق بين القوائم ومولد نطاق وذاكرة LRU صغيرة.',
        'Übe eindeutige Listen, Listendifferenzen, einen Bereichsgenerator und einen kleinen LRU-Cache.'),
]

QUIZ = [
    quiz('m', 'What does new Uint8Array([256])[0] hold?', ['0, the value wraps around', '256', '255', 'It throws a RangeError'], 0, 'Only 0 to 255 fit in one byte.', 'Typed arrays store the value modulo 256. Uint8ClampedArray would store 255.'),
    quiz('h', 'Two Uint8Array objects are made with subarray and slice from the same array. Which one changes when the original changes?', ['The subarray, it shares the memory', 'The slice, it shares the memory', 'Both', 'Neither'], 0, 'View against copy.', 'subarray creates a new view over the same ArrayBuffer. slice copies the bytes.'),
    quiz('e', 'What is new Set([1, 1, 2, 2, 3]).size?', ['3', '5', '2', '1'], 0, 'Duplicates are kept once.', 'A Set keeps 1, 2 and 3.'),
    quiz('e', 'Which can be a key in a Map but not (as itself) in a plain object?', ['An object', 'A string', 'A symbol', 'A text key with spaces'], 0, 'Object keys become strings.', 'Plain objects turn keys into strings (or symbols). A Map keeps any value, including objects.'),
    quiz('e', 'What does calling a generator function do?', ['Returns a paused iterator without running the body', 'Runs the whole body', 'Runs until the first yield', 'Throws unless you use await'], 0, 'Nothing runs until next().', 'The body only starts on the first <code>next()</code>.'),
    quiz('m', 'expected = {A, B, C}, actual = {B, C, D}. What is expected.difference(actual)?', ['{A}', '{D}', '{A, D}', '{B, C}'], 0, 'In expected but not in actual.', 'Only A is in expected and missing from actual.'),
    quiz('m', 'Which loop reads values from an async generator?', ['for await (const x of gen())', 'for (const x of gen())', 'gen().forEach(...)', 'for (const x in gen())'], 0, 'Each value is a promise to wait for.', '<code>for await</code> waits for each value an async iterator hands out.'),
    quiz('m', 'Why does JSON.stringify skip a property whose key is a symbol?', ['Symbol keys are hidden from JSON and Object.keys', 'Symbols cannot be values', 'JSON only supports numbers', 'It is a bug'], 0, 'Symbols are meant to be hidden keys.', 'Symbol keyed properties are ignored by JSON and by <code>Object.keys</code>.'),
    quiz('h', 'What makes iterator helpers different from array methods?', ['They are lazy and work one value at a time', 'They are faster on small arrays', 'They change the original', 'They only work on Maps'], 0, 'Think of an endless sequence.', 'Nothing is computed until a value is asked for, so <code>take(4)</code> on an endless generator stops after four.'),
    quiz('h', 'A loop over an async generator of pages breaks after the 4th user, with 3 users per page. How many pages are fetched?', ['2', '3', '1', 'All of them'], 0, 'The 4th user is on page 2.', 'Users 1 to 3 come from page 1, the 4th from page 2. The loop stops before page 3 is requested.'),
    quiz('h', 'What does [...new Map([["a", 1]])] give?', ['[["a", 1]]', '["a"]', '[1]', '[{ a: 1 }]'], 0, 'A Map iterates as pairs.', 'Spreading a Map gives its entries as <code>[key, value]</code> arrays.'),
    quiz('x', 'Why can a WeakMap not be iterated or report its size?', ['Entries may disappear whenever the garbage collector runs', 'It is a bug kept for compatibility', 'Its keys are encrypted', 'It only has one entry'], 0, 'What does weak mean here?', 'Its contents depend on garbage collection timing, so listing them would give unpredictable results.'),
    quiz('x', 'What does next(true) do in the idMaker generator?', ['Makes the paused yield expression evaluate to true, which resets the counter', 'Skips one id', 'Ends the generator', 'Throws an error'], 0, 'Values can flow into a generator.', 'The argument of <code>next</code> becomes the result of the <code>yield</code> where the generator paused.'),
    quiz('x', 'Which is true of Symbol("id") === Symbol("id")?', ['false, every Symbol() call creates a new symbol', 'true, same description', 'It throws', 'true only with Symbol.for'], 0, 'Descriptions are just labels.', 'Each <code>Symbol()</code> is unique. <code>Symbol.for("id")</code> returns the same registered symbol each time.'),
]

CALC = [
    calc('e', 'What is the size of the Map after these lines?', '2', 'Setting an existing key replaces its value.', ['"a" and "b" are set, then "a" is set again. Two keys.'], code='const m = new Map();\nm.set("a", 1);\nm.set("b", 2);\nm.set("a", 3);'),
    calc('e', 'How many unique letters are in "mississippi"?', '4', 'Use a Set in your head.', ['m, i, s, p.']),
    calc('m', 'A = {1,2,3,4}, B = {3,4,5}. What is the size of A.union(B)?', '5', 'Count each value once.', ['{1, 2, 3, 4, 5} has 5 values.']),
    calc('m', 'What is the size of A.symmetricDifference(B) for the same sets?', '3', 'In exactly one of them.', ['Only in A: 1, 2. Only in B: 5.', 'That is 3 values.']),
    calc('h', 'An API has 23 users and returns 10 per page. How many requests does reading every page take?', '3', 'Round up.', ['<span class="eq">23 ÷ 10 = 2.3</span>', 'Pages hold 10, 10 and 3 users, so 3 requests.']),
    calc('h', 'How many times does next() return done: false for a generator with three yields and a return?', '3', 'The return gives done: true.', ['Each yield gives one done: false result.', 'The return gives done: true.']),
    calc('x', 'What does naturals().map(n => n * n).filter(n => n % 2 === 0).take(4).toArray() return? Answer with the last number.', '64', 'Even squares come from even numbers.', ['Even squares: 4, 16, 36, 64.', 'The fourth one is 64.']),
    calc('x', 'An LRU cache with limit 2 receives set a, set b, get a, set c. Which key is evicted?', 'b', 'Least recently used.', ['After get a, a is the most recently used.', 'b has gone the longest without use, so it is removed when c is added.']),
]

EX = [
    ex('unique', 'e', 'Unique, in order', '<p>Write <code>unique(list)</code> that removes duplicates and keeps the order of first appearance.</p>',
       'function unique(list) {\n  \n}\n', [('unique([3, 1, 3, 2, 1])', [3, 1, 2]), ('unique(["a", "a"])', ['a']), ('unique([])', [])],
       'function unique(list) {\n  return [...new Set(list)];\n}', hint='A Set keeps insertion order.', why='Spreading a Set back into an array keeps the first time each value was added.'),
    ex('diff', 'm', 'Expected against actual', '<p>Write <code>compareLists(expected, actual)</code> that returns <code>{ missing, extra }</code>: items in expected but not actual, and items in actual but not expected. Both lists sorted alphabetically.</p>',
       'function compareLists(expected, actual) {\n  \n}\n',
       [('compareLists(["Home", "Shop", "Deals"], ["Shop", "Blog", "Home"])', {'missing': ['Deals'], 'extra': ['Blog']}),
        ('compareLists(["a"], ["a"])', {'missing': [], 'extra': []}), ('compareLists([], ["z", "b"])', {'missing': [], 'extra': ['b', 'z']})],
       'function compareLists(expected, actual) {\n  const e = new Set(expected), a = new Set(actual);\n  return {\n    missing: [...e.difference(a)].sort(),\n    extra: [...a.difference(e)].sort(),\n  };\n}',
       hint='Turn both into Sets and use <code>difference</code> twice. If your browser lacks it, use <code>filter</code> with <code>has</code>.', why='Sorting makes the result stable, so the test does not depend on the order items happened to appear in.'),
    ex('range', 'h', 'A range generator', '<p>Write a generator <code>range(start, end, step = 1)</code> that yields <code>start</code>, <code>start + step</code> and so on while the value is less than <code>end</code>.</p>',
       'function* range(start, end, step = 1) {\n  \n}\n',
       [('[...range(0, 5)]', [0, 1, 2, 3, 4]), ('[...range(0, 10, 3)]', [0, 3, 6, 9]), ('[...range(5, 5)]', []), ('(() => { const it = range(1, 100); it.next(); return it.next().value; })()', 2)],
       'function* range(start, end, step = 1) {\n  for (let n = start; n < end; n += step) {\n    yield n;\n  }\n}', hint='A normal counting loop with <code>yield</code> inside.', why='The loop only advances when someone asks for the next value, so even a huge range costs nothing until it is used.'),
    ex('lru', 'x', 'A small LRU cache', '<p>Write <code>lruCache(limit)</code> returning <code>{ get(key), set(key, value), keys() }</code>. <code>get</code> returns the value or <code>undefined</code> and marks the key as recently used. When <code>set</code> would go over the limit, remove the least recently used key. <code>keys()</code> returns the keys from least to most recently used.</p>',
       'function lruCache(limit) {\n  const map = new Map();\n  return {\n    get(key) {},\n    set(key, value) {},\n    keys() { return [...map.keys()]; },\n  };\n}\n',
       [('(() => { const c = lruCache(2); c.set("a", 1); c.set("b", 2); c.get("a"); c.set("c", 3); return c.keys(); })()', ['a', 'c']),
        ('(() => { const c = lruCache(2); c.set("a", 1); c.set("a", 5); c.set("b", 2); return [c.get("a"), c.keys()]; })()', [5, ['b', 'a']]),
        ('(() => { const c = lruCache(1); c.set("x", 1); return c.get("y") === undefined; })()', True)],
       'function lruCache(limit) {\n  const map = new Map();\n  return {\n    get(key) {\n      if (!map.has(key)) return undefined;\n      const value = map.get(key);\n      map.delete(key);\n      map.set(key, value);\n      return value;\n    },\n    set(key, value) {\n      map.delete(key);\n      map.set(key, value);\n      if (map.size > limit) map.delete(map.keys().next().value);\n    },\n    keys() { return [...map.keys()]; },\n  };\n}',
       hint='A Map keeps insertion order. Deleting and setting a key again moves it to the end, so the first key is always the least recently used.',
       why='Re-inserting on every use keeps the Map ordered from oldest to newest, and <code>map.keys().next().value</code> is the oldest key.'),
]

T = {
    'slug': 'js-collections-iterators', 'title': 'Map, Set, Iterators and Generators', 'short': 'Collections and generators', 'emoji': '🗂️', 'module': MODULE, 'minutes': 21,
    'lead': 'Map for lookups with any key, Set with the new union and difference methods, weak collections, the iteration protocol and lazy iterator helpers, generators, async generators for paginated APIs, binary data with ArrayBuffer, typed arrays, DataView and Atomics, and symbols.',
    'desc': 'Map, Set, set operations, WeakMap, WeakRef, ArrayBuffer, typed arrays, DataView, SharedArrayBuffer, Atomics, iterators, iterator helpers, generators, async generators, for await and symbols.',
    'summary': 'Map and when it beats an object, getOrInsert, Set with union, intersection and difference, WeakMap and WeakRef, the iteration protocol, lazy iterator helpers, generators that pause and resume, async generators and for await for paginated APIs, binary data with typed arrays, DataView, encodings, SharedArrayBuffer and Atomics, symbols and well known symbols, and comparing an expected menu with the real one.',
    'keywords': ['Map', 'Set', 'ArrayBuffer', 'typed array', 'Uint8Array', 'DataView', 'SharedArrayBuffer', 'Atomics', 'union', 'intersection', 'difference', 'WeakMap', 'WeakRef', 'iterator', 'iterable', 'iterator helpers', 'generator', 'yield', 'async generator', 'for await', 'pagination', 'Symbol'],
    'qa_intro': 'Set operations make expected against actual list checks a one liner, and async generators make paginated API tests a plain loop.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
