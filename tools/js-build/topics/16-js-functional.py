# Chapter 16: functional programming in JavaScript: pure functions, immutability, currying and composition, lazy pipelines, recursion and composable validators.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional style, metaprogramming and Node.js in depth.')

CODES = {
    'pure': run('''
// Impure: reads the clock and changes something outside itself
let lastDiscount;
function discountImpure(total) {
  const isSale = new Date().getUTCDay() === 5;          // depends on when you run it
  lastDiscount = isSale ? total * 0.2 : 0;              // side effect
  return total - lastDiscount;
}

// Pure: the same inputs always give the same output, and nothing else changes
const discount = (total, day) => (day === 5 ? total * 0.8 : total);

console.log(discount(500, 5), discount(500, 5), discount(500, 2));

// Push the impure part to the edge and pass it in, then tests can choose the day
const todayFrom = clock => clock().getUTCDay();
const fakeFriday = () => new Date("2026-10-23T10:00:00Z");
console.log("on a Friday:", discount(500, todayFrom(fakeFriday)));
''', 'Pure functions and pushing side effects to the edge'),
    'immutable': run('''
"use strict";
const config = Object.freeze({ baseURL: "https://staging.example.test", retries: 2, users: { admin: "asha" } });

try { config.retries = 5; } catch (e) { console.log(e.constructor.name + ":", e.message.split(" of ")[0]); }
config.users.admin = "mallory";                          // freeze is shallow: nested objects still change
console.log(config.users.admin);

function deepFreeze(obj) {
  for (const value of Object.values(obj)) if (typeof value === "object" && value !== null) deepFreeze(value);
  return Object.freeze(obj);
}
const safe = deepFreeze({ users: { admin: "asha" }, tags: ["smoke"] });
try { safe.tags.push("slow"); } catch (e) { console.log("deep frozen:", e.constructor.name); }

// Immutable updates: copy the path you change, share the rest
const state = { cart: { items: [{ sku: "PEN", qty: 1 }], coupon: null }, user: { name: "Asha" } };
const next = { ...state, cart: { ...state.cart, items: state.cart.items.map(i => (i.sku === "PEN" ? { ...i, qty: i.qty + 1 } : i)) } };
console.log(state.cart.items[0].qty, next.cart.items[0].qty, "| user shared:", state.user === next.user);

const copy = structuredClone(state);                     // a full deep copy, including Dates and Maps
console.log("deep copy is separate:", copy.cart !== state.cart);
''', 'Immutability: freeze, deep freeze and copy on change'),
    'curry': run('''
// Curry: a function of many arguments becomes a chain of one argument functions
const curry = fn => function curried(...args) {
  return args.length >= fn.length ? fn.apply(this, args) : (...more) => curried.apply(this, [...args, ...more]);
};

const withinTolerance = curry((tolerance, expected, actual) => Math.abs(actual - expected) <= tolerance);
const aboutRight = withinTolerance(0.01);                // partial application: fix the tolerance
const isTotal = aboutRight(179.1);
console.log(isTotal(179.1), isTotal(179.104), isTotal(179.2), withinTolerance(1, 10, 10.5));

// Compose and pipe: build bigger functions from small ones
const compose = (...fns) => x => fns.reduceRight((v, f) => f(v), x);
const pipe = (...fns) => x => fns.reduce((v, f) => f(v), x);
const trim = s => s.trim(), lower = s => s.toLowerCase(), squash = s => s.replace(/\\s+/g, " ");
const normalise = pipe(trim, squash, lower);
console.log(JSON.stringify(normalise("   Add   TO  Cart ")), compose(lower, trim)("  OK ") === pipe(trim, lower)("  OK "));

// Point free style: pass functions without naming their arguments
const labels = ["  Login ", "CHECKOUT", " search"].map(normalise);
console.log(labels);
''', 'Currying, partial application and composition'),
    'lazy': run('''
// Eager arrays build a full new array at every step
let calls = 0;
const big = Array.from({ length: 100_000 }, (_, i) => i);
const eager = big.map(n => (calls++, n * 2)).filter(n => n % 3 === 0).slice(0, 3);
console.log(eager, "eager calls:", calls);

// Lazy iterators pull one item through all steps, and stop when they have enough
calls = 0;
const lazy = big.values().map(n => (calls++, n * 2)).filter(n => n % 3 === 0).take(3).toArray();
console.log(lazy, "lazy calls:", calls);

// reduce builds any shape: here an index by id in one pass
const products = [{ id: "p1", price: 40 }, { id: "p2", price: 250 }];
const byId = products.reduce((acc, p) => ({ ...acc, [p.id]: p }), {});
console.log(Object.keys(byId), byId.p2.price);

// flatMap maps and flattens one level, often replacing a filter then map
const orders = [{ id: 1, items: ["PEN", "INK"] }, { id: 2, items: [] }, { id: 3, items: ["BAG"] }];
console.log(orders.flatMap(o => o.items.map(sku => `${o.id}:${sku}`)));
''', 'Lazy pipelines with iterator helpers'),
    'recursion': run('''
// Walk any JSON response and collect every value under a given key, at any depth
function collect(node, key, out = []) {
  if (Array.isArray(node)) node.forEach(child => collect(child, key, out));
  else if (node && typeof node === "object")
    for (const [k, v] of Object.entries(node)) { if (k === key) out.push(v); collect(v, key, out); }
  return out;
}
const response = { id: 1, order: { id: 7, lines: [{ id: 70, sku: "PEN" }, { id: 71, sku: "INK", bundle: { id: 710 } }] } };
console.log(collect(response, "id"));

// Deep recursion can overflow the stack. A trampoline runs it in a loop instead.
const trampoline = fn => (...args) => { let r = fn(...args); while (typeof r === "function") r = r(); return r; };
const sumTo = trampoline(function sum(n, acc = 0) { return n === 0 ? acc : () => sum(n - 1, acc + n); });
console.log(sumTo(1_000_000));

// Structural equality, the core of every deepEqual assertion
const equal = (a, b) =>
  a === b || (typeof a === "object" && typeof b === "object" && a && b &&
    Object.keys(a).length === Object.keys(b).length && Object.keys(a).every(k => equal(a[k], b[k])));
console.log(equal({ a: [1, { b: 2 }] }, { a: [1, { b: 2 }] }), equal({ a: 1 }, { a: "1" }));
''', 'Recursion on trees, trampolines and deep equality'),
    'scenario': run('''
// Small checks that combine into a full API response validator
const check = (name, test) => (value, path = "$") => (test(value) ? [] : [`${path}: expected ${name}, got ${JSON.stringify(value)}`]);
const isString = check("a string", v => typeof v === "string");
const isPositive = check("a number above 0", v => typeof v === "number" && v > 0);
const matches = re => check(`text matching ${re}`, v => typeof v === "string" && re.test(v));
const oneOf = (...vals) => check(`one of ${vals.join("|")}`, v => vals.includes(v));

const shape = spec => (value, path = "$") =>
  value === null || typeof value !== "object"
    ? [`${path}: expected an object`]
    : Object.entries(spec).flatMap(([key, rule]) => rule(value[key], `${path}.${key}`));
const listOf = rule => (value, path = "$") =>
  Array.isArray(value) ? value.flatMap((item, i) => rule(item, `${path}[${i}]`)) : [`${path}: expected an array`];

const orderSchema = shape({
  id: matches(/^ORD-\\d{6}$/),
  status: oneOf("new", "paid", "shipped"),
  lines: listOf(shape({ sku: isString, qty: isPositive, price: isPositive })),
});

const good = { id: "ORD-104233", status: "paid", lines: [{ sku: "PEN", qty: 2, price: 40 }] };
const bad = { id: "104233", status: "lost", lines: [{ sku: "PEN", qty: 0, price: 40 }, { qty: 1, price: "9" }] };
console.log(orderSchema(good));
console.log(orderSchema(bad));
''', 'Composable validators for API responses'),
}

LANES = {
    'pipe': {'t': 'A value flowing through pipe', 'code': 'const pipe = (...fns) => x => fns.reduce((v, f) => f(v), x);\nconst cleanEmail = pipe(\n  s => s.trim(),\n  s => s.toLowerCase(),\n  s => s.replace(/\\+.*@/, "@"),\n);\ncleanEmail("  Asha+test@Mail.com ");', 'lanes': ['Function', 'Value in', 'Value out'], 'tone': [3, 5, 1], 'steps': [{'l': [2, 6], 'v': [['pipe(trim, lower, removeTag)'], [], []], 'm': 'pipe only stores the three functions and returns a new one. Nothing runs yet.'}, {'l': [3, 7], 'v': [['s.trim()'], ['"  Asha+test@Mail.com "'], ['"Asha+test@Mail.com"']], 'm': 'Calling cleanEmail starts reduce. The first function removes the spaces at both ends.'}, {'l': 4, 'v': [['s.toLowerCase()'], ['"Asha+test@Mail.com"'], ['"asha+test@mail.com"']], 'm': "Its output is the next function's input. Now everything is lower case."}, {'l': 5, 'v': [['s.replace(...)'], ['"asha+test@mail.com"'], ['"asha@mail.com"']], 'm': 'The last step removes the +tag part that many mail services allow.'}, {'l': 7, 'v': [['result'], [], ['"asha@mail.com"']], 'm': 'The final value comes out. Each small function is easy to test alone, and the order is read from top to bottom.'}]},
}

PARTS = [
    part('pure', '💧', 'Pure functions and side effects', '''
<h3>The scales and the cook</h3>
<p>On a kitchen shelf stand two helpers. One is a pair of scales. You put on 200 grams of flour, and it shows 200. Tomorrow it shows 200 again, on a Sunday too, and also when it is raining. The other is a cook. You bring him 200 grams of flour, and what comes out depends on his mood, on what is left in the fridge, and on whether his football team won. Besides, afterwards your butter is gone.</p>
<p>Both are useful. But if somebody asks you to check whether they work properly, you would much rather have the scales.</p>
<p>A <b>pure function</b> is like the scales. It has two properties. The same input always gives the same output. And it changes nothing outside itself. It writes to no variable elsewhere, sends no message, stores no file. Everything else is called a <b>side effect</b>: something that happens beyond the result, or that sneaks in from outside, such as the time of day or a random number.</p>
[[pure]]
<p>Look at the first function. From the outside, <code>discountImpure(500)</code> looks harmless. But inside it looks at the calendar, and on Fridays there is a discount. And it writes something into <code>lastDiscount</code>, a variable outside. A test for this passes on Thursday and fails on Friday. Nobody has changed the program.</p>
<p>The second version, <code>discount</code>, gets the day as a second input. Now everything it needs to know stands in the brackets. With 500 and day 5 it gives 400, today and in ten years. With day 2 it gives 500.</p>
<p>Somewhere, of course, the program must look at the real calendar. That happens in <code>todayFrom</code>, a tiny function at the edge. It gets handed a clock, and in the test you give it a clock that has stopped on a Friday.</p>
<p>Imagine a house with a hall. In the hall people take off their wet shoes, put down their umbrellas and hang up their coats. In the living room it is dry. The side effects belong in the hall, close to the front door: read the file, ask the server, look at the clock. Then the clean values go into the living room, where the pure functions calculate. At the end the result goes out through the hall again.</p>
<div class="qa-box">If a function is hard to test, look for a hidden side effect: <code>Date.now()</code>, <code>Math.random()</code>, a global config or a direct <code>fetch</code>. Ask the developers to inject it, and the flaky test becomes a simple one.</div>
<p class="key">A pure function depends only on its inputs and changes nothing outside. Testing it means giving it a value and comparing the result, nothing more.</p>
<p>This is the reason why testers like this style so much. No database needs to be prepared, no browser started and no clock stopped. Often you can test a hundred cases in the time in which a browser opens once.</p>
''', qa=True, qa_why='Hidden clocks and random numbers inside functions are a top cause of flaky unit tests.',
        kw=['pure function', 'side effect', 'referential transparency', 'dependency injection', 'deterministic', 'testability', 'functional programming']),
    part('immutable', '🧊', 'Immutability', '''
<h3>The minutes of the meeting</h3>
<p>A club keeps minutes of its meetings. Once they are signed, nobody scratches anything out. If a decision turns out to be wrong, there is a new page: &ldquo;The decision of March is changed as follows.&rdquo; It takes a little more paper. But three years later everybody can still read what was decided in March, and nobody has to ask who erased something and when.</p>
<p>Data that nobody may change is called <b>immutable</b>. The advantage is the same. If you hand an object to five functions, you do not need to worry whether one of them has altered it on the way. If you want something different, you make a new one.</p>
<p>JavaScript has two tools for this that are often confused. <code>const</code> is a name tag that has been glued on. The tag cannot be moved to another box. What is in the box can still be changed. <code>Object.freeze</code> locks the box itself. But it locks only the outer one. If there are boxes inside, they stay open.</p>
[[immutable]]
<p>Let us go through it. <code>config</code> is frozen, and the attempt to set <code>retries</code> to 5 ends with a <code>TypeError</code>. That is good, for the mistake becomes loud. The first line, <code>"use strict"</code>, is needed for this in ordinary scripts. Without it the change would silently do nothing. In modules this strict mode is always on.</p>
<p>Then comes the open inner box. <code>config.users.admin</code> can be overwritten, although <code>config</code> is frozen. The output says <code>mallory</code>. This is called <b>shallow</b>. The function <code>deepFreeze</code> goes into every inner object and locks that too. After this even <code>push</code> to the list of tags fails.</p>
<p>Now the most important part, changing without changing. In the shopping cart there is one pen, and there are to be two. The line for <code>next</code> looks complicated, but it follows one rule: copy everything on the path to the change, and take over the rest as it is. The state is new, the cart is new, the list is new, the entry for the pen is new. But <code>user</code> is still the very same object as before. Nobody needed to copy it.</p>
<p>Think of a folder with four sheets. One sheet changes. You take a new folder, put in the three old sheets and one new one. The old folder is still valid for anyone who needs it.</p>
<p>The output shows it: in the old state the quantity is 1, in the new one it is 2, and the user is shared. For a really complete copy there is <code>structuredClone</code> in the last lines. It copies everything down to the bottom, including dates and maps. That is convenient, and with large data it is slower.</p>
<div class="tip">This copy on change style is how React, Redux and many state libraries know something changed: a new object means new data, so a simple <code>===</code> check is enough.</div>
<p>The tip explains why this style is so popular with user interfaces. If every change creates a new object, then a single comparison is enough: is it still the same folder. Nobody has to compare every sheet.</p>
<p class="key">Do not change shared data, build a new version. Copy the path to the change and share the rest. const protects the name, freeze protects only the outer level.</p>
<p>In test suites the opposite is a well known source of trouble. One test takes the shared sample customer and sets the name to empty. The next test wonders why its customer has no name. Alone it passes, together with the others it fails.</p>
''', qa=True, qa_why='Shared test data that one test changes is a classic cause of tests that pass alone and fail together.',
        kw=['immutability', 'Object.freeze', 'deep freeze', 'shallow', 'structuredClone', 'spread', 'immutable update', 'const', 'shared state']),
    part('compose', '🧩', 'Currying, partial application and composition', '''
<h3>The key cutter&rsquo;s machine</h3>
<p>A key cutter has a machine with three settings: the type of blank, the depth and the pattern. In the morning a caretaker comes who needs forty keys for the same building. The type and the depth are the same for all. So the cutter sets these two once, locks them, and from then on only puts in the pattern. The machine with three settings has become one with a single setting.</p>
<p>This is called <b>partial application</b>: fix some of the inputs in advance and get back a simpler function. <b>Currying</b> is a way of writing functions so that this is possible at any time. Instead of all three inputs at once, it takes one after the other and each time gives back a function that waits for the rest.</p>
[[curry]]
<p><code>withinTolerance</code> has three inputs: how much deviation is allowed, what is expected and what was measured. In the next line only the first is given, and <code>aboutRight</code> appears, a function that knows that a deviation of 0.01 is allowed. In the line after that the expected value is fixed as well. What remains is <code>isTotal</code>, which needs only one number. 179.1 is fine, 179.104 is still fine, 179.2 is not.</p>
<p>How does <code>curry</code> do that. It counts. <code>fn.length</code> says how many inputs the original function has. If enough have arrived, it is called. If not, there is a new function that remembers those that have arrived so far. That is a closure, as you know it from {{ch:js-functions}}.</p>
<p>The order of the inputs matters here. What changes rarely comes first, what changes with every call comes last. The key cutter would gain nothing if he could lock only the pattern.</p>
<h3>A row of small stations</h3>
<p>The second half is about joining together. In a laundry a shirt goes from washing to spinning, from spinning to ironing and from there to folding. Each station does one thing. What one hands over, the next takes.</p>
<p><code>pipe</code> builds such a row out of functions. <code>normalise</code> cuts off spaces at the edges, then reduces several spaces to one, then makes all letters small. From a carelessly typed &ldquo; Add TO Cart &rdquo; comes &ldquo;add to cart&rdquo;. <code>compose</code> does the same, but reads from right to left, as in mathematics. Most people find <code>pipe</code> easier, since it is written in the order in which things happen.</p>
<p>The last example hands <code>normalise</code> straight to <code>map</code>, without a detour. This is called point free. It is short and pretty as long as the name says what happens.</p>
<div class="viz" data-viz="lanes" data-k="pipe"></div>
<p>In the animation you see an email address travelling through three stations. For each step the lanes show the function, the value that goes in and the value that comes out. Watch how the output of one step appears as the input of the next. That is the one condition for such a chain: each function takes one value and gives back one that the next can work with.</p>
<p>The great benefit shows itself when something is wrong. You put a finger on a place between two stations, look at the value, and know whether the mistake lies before or after it.</p>
<p class="key">Fix the inputs that rarely change first, and you get handy special functions. Chain small functions with pipe, and each one can be tested alone.</p>
''', kw=['currying', 'curry', 'partial application', 'compose', 'pipe', 'point free', 'function arity', 'fn.length', 'higher order function']),
    part('lazy', '🦥', 'Eager and lazy collections', '''
<h3>The library and the three books</h3>
<p>You ask at a library for three novels that are set at sea. One librarian goes through the entire stock, 100,000 books, and puts a slip in every one. Then he walks through again, takes out all those with &ldquo;sea&rdquo;, and builds a mountain. Finally he hands you the top three. The other librarian takes the first book, looks, puts it back, takes the next. After seven books she has three that fit, and she stops.</p>
<p>The first one is <b>eager</b>. He finishes each step completely before he begins the next. That is how the methods of an array work: <code>map</code> creates a complete new array, <code>filter</code> creates another. The second is <b>lazy</b>. She takes one item through all steps and does only as much as is asked for. That is how the helpers of iterators work, which you met in {{ch:js-collections-iterators}}.</p>
[[lazy]]
<p>The two results are equal: 0, 6 and 12. The counter shows the difference. The eager way doubled 100,000 numbers. The lazy way doubled 7. Why seven and not three is easy to check. The numbers 0 to 6 become 0, 2, 4, 6, 8, 10, 12. Those divisible by three are 0, 6 and 12, and with the 12 there are three.</p>
<p>This does not mean that lazy is always better. With twenty items you will not notice any difference, and arrays are easier to look at while debugging. Lazy is worth it for large quantities, if you need only the beginning, and it is the only way if the source has no end.</p>
<p>The next lines show two more tools. <code>reduce</code> goes through a list once and collects something in the process, here a register in which you can look up a product by its number. The version shown copies the register at every step. That is clean and fine for a handful of products. With ten thousand it becomes noticeably slow, and then <code>Object.fromEntries</code> or a <code>Map</code> is the better way.</p>
<p><code>flatMap</code> makes any number of results out of each item and puts them all into one flat list. An order with two articles becomes two lines, one without articles becomes none. So it can enlarge and leave out in one go.</p>
<p class="key">Arrays finish every step for all items. Iterator helpers carry one item through all steps and stop when they have enough.</p>
''', kw=['lazy evaluation', 'eager', 'iterator helpers', 'take', 'reduce', 'flatMap', 'index by id', 'data pipeline']),
    part('recursion', '🌳', 'Recursion on real data', '''
<h3>The boxes in the attic</h3>
<p>Someone is clearing out an attic and is looking for all photographs. In the first box there are clothes and two more boxes. In the first of these lie photographs and another box. The instruction can be written on one note: &ldquo;Open the box. Take out the photographs. If there is another box in it, do the same with that one.&rdquo; The note does not say how deeply the boxes are nested. It does not need to.</p>
<p>A function that calls itself for a smaller part of the task is called <b>recursive</b>. It fits wherever something contains more of its own kind. A folder contains folders. An element of a web page contains elements. And the answer of an API is objects in lists in objects.</p>
[[recursion]]
<p><code>collect</code> is the note from the attic. If it is a list, look into each entry. If it is an object, look at each field, take the value along if the name is the right one, and look into the value too. If it is neither, there is nothing to do, and that is what ends the search. The result contains all five ids, from the outermost to the innermost, without the function ever having known the structure.</p>
<p>For a tester this is a handy tool. &ldquo;No id may occur twice in the whole answer&rdquo; becomes two lines.</p>
<p>Every recursion needs such an end. In {{ch:js-functions}} you saw that each call puts a card on a pile, and that the pile has a limit. For the attic this is harmless, as nobody has ten thousand boxes inside each other. But <code>sum</code> with a million steps would knock over the pile.</p>
<p>The <b>trampoline</b> gets around that. Instead of calling itself, the function returns a small package: &ldquo;this is how it goes on&rdquo;. A loop unpacks it, does one step, gets the next package. There is never more than one card on the pile. The sum of the numbers from 1 to 1,000,000 comes out as 500,000,500,000.</p>
<p>At the end stands <code>equal</code>, which compares two structures all the way down. The same content gives true, although they are two different objects. The number 1 and the text &ldquo;1&rdquo; give false.</p>
<div class="note">The <code>equal</code> function above is a tiny version of what <code>assert.deepStrictEqual</code>, Jest's <code>toEqual</code> and Chai's <code>deep.equal</code> do, with extra care for Dates, Maps, Sets, cycles and prototypes.</div>
<p class="key">Recursion fits data that contains its own kind. Take care of the end, and for very great depth use a loop or a trampoline.</p>
''', qa=True, qa_why='Searching a nested API response for every id or every price is a frequent API test task.',
        kw=['recursion', 'tree walk', 'nested JSON', 'trampoline', 'stack overflow', 'deep equality', 'deepStrictEqual', 'toEqual']),
    part('scenario', '🎬', 'Real world scenario: a validator built from tiny functions', '''
<h3>The inspector with small stamps</h3>
<p>At a border crossing for goods several inspectors stand in a row. One checks only the weight. One checks only the seal. One checks only the date. None of them could judge the entire lorry. But together they produce a list in the end: seal missing, date expired. And if a new rule comes in, one more inspector joins the row.</p>
<div class="scenario"><b>The situation</b>The API test suite needs to check the shape of order responses, and every failure must say exactly which field is wrong, such as <code>$.lines[1].sku</code>.</div>
[[scenario]]
<p>Begin at the top. <code>check</code> builds an inspector out of a description and a question. If the question is answered with yes, it returns an empty list. If not, a list with one sentence that names the place, what was expected and what was there. Out of this come <code>isString</code>, <code>isPositive</code> and the others, each a single line.</p>
<p><code>shape</code> is an inspector who sends others out. It is given an object that assigns an inspector to each field, and it gathers their complaints. <code>listOf</code> does the same for each entry in a list. Both add their part to the path, so that a place such as <code>$.lines[1].sku</code> arises, where the <code>$</code> stands for the whole answer.</p>
<p>Then the schema is put together, and it reads almost like a sentence. The id matches this pattern. The status is one of three. The lines are a list, and each entry has an article, a quantity and a price.</p>
<p>The good order gives an empty list. The bad one gives five complaints, all at once and each with its exact place. Compare that with a test that stops at the first mistake. You repair, start again, and find the second one. Here you see everything in one go.</p>
<p>This is possible because each part is pure. It receives a value, gives back a list, and does nothing else. No part knows about the others. In real projects you will rather take a ready-made library such as Zod. But now you know what it looks like inside.</p>
<h3>A second example: the honey labels of Pohorje</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Alenka and Bojan have sixty bee colonies in the hills of Pohorje. Each jar gets a label with the type of honey, the weight, the batch and the best before date. Bojan wrote a program for it once. One function, 140 lines. It reads the list of the harvest, takes today&rsquo;s date, calculates, corrects the names and prints.</p>
<p>In September it prints labels with the date of the previous year. Alenka looks for the mistake for a whole evening. She cannot simply try the function, for each time it prints forty labels. The bin is full of sticky paper.</p>
<p>Then she takes it apart. <code>bestBefore(harvested, years)</code> gets a day and a number and gives back a day. <code>batchCode(hive, day)</code> gives a text. <code>cleanName(text)</code> tidies up the spelling. <code>labelText(jar)</code> puts them together. None of these prints anything, and none looks at the calendar. At the very edge there remains a small function that reads the list, asks for today&rsquo;s date, sends everything through the others and hands the finished text to the printer.</p>
<p>Now she can try <code>bestBefore</code> with twenty dates without a single label. With the fourth one she sees it. For harvests in December the year was calculated from the date of printing and not from the date of the harvest. Nobody had noticed for years, since they had always printed in the same month. She corrects one line and writes the twenty dates down as a test.</p>
<p>In winter a neighbour asks whether they could also make labels for his jam. Of the five functions he can use four without change. Only <code>labelText</code> gets a brother for jam.</p>
<h3>A wrong belief: either everything is functional or it is wrong</h3>
<p>Some people read about this style and from then on refuse to write a loop. JavaScript is not a language that forces you to choose. A <code>for</code> loop inside a function is fine, so long as nobody outside notices. A class for a database connection is fine as well. What counts is where the side effects live. If they stand at the edge and the calculations are clean in the middle, you have most of the benefit.</p>
<p class="key">Build small checks that only return a list of complaints, and combine them. You get all faults at once, each with its exact place.</p>
<h3>What you should take with you</h3>
<p>Think of the scales and of the cook. Whatever can be calculated without a clock, without chance and without a network should be written in that way. Do not scratch around in shared data, but make a new page. Set what rarely changes first, and join small steps into a row. Take a lazy path if you only need the beginning. Follow nested data with a function that calls itself. And leave wet shoes in the hall.</p>
<p>Something for today: look for a function of yours that uses <code>Date.now()</code>, <code>new Date()</code> or <code>Math.random()</code>. Pull this value out and hand it in as an input. Then write two tests that were impossible before.</p>
''', qa=True, kw=['validator', 'schema validation', 'combinator', 'Zod', 'Joi', 'API response check', 'JSON path', 'composition']),
]

INFO = {'title': 'Small functions, combined', 'panels': [
    panel([['e', '💧'], ['t', 'f(x) is always the same', {'b': 1}]], 'Pure', 'No hidden inputs or outputs.', 'Tests are input and output.'),
    panel([['e', '🧊'], ['t', '{ ...state, cart }', {'b': 1}]], 'Immutable', 'Copy the path you change.', 'Share the rest.'),
    panel([['e', '🧩'], ['t', 'pipe(trim, lower)', {'b': 1}]], 'Composed', 'Big functions from small ones.', 'Curry to specialise.'),
    panel([['e', '🦥'], ['t', '.values().map().take(3)', {'b': 1, 'size': 11}]], 'Lazy', 'Only do the work you need.', 'Stop early.')],
    'remember': 'Keep the core pure, push effects to the edges, never change shared data, and build big checks from small functions.'}

REAL = [
    ['🧾', 'An invoicing service', 'Moved tax rules into pure functions with the date passed in. Its 600 unit tests went from flaky around midnight to stable.'],
    ['🧪', 'An API test framework', 'Builds every response check from tiny validators like those on this page, and prints the JSON path of each wrong field.'],
    ['🛒', 'A shopping cart', 'Uses copy on change updates for its state, so the UI tests can compare snapshots before and after an action with ===.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers functional programming: pure functions, immutability, currying and composition, lazy pipelines, recursion and composable validators.',
        'यह अध्याय functional programming सिखाता है: pure functions, immutability, currying और composition, lazy pipelines, recursion और validators।',
        'ಈ ಅಧ್ಯಾಯ functional programming: pure functions, immutability, currying, composition, lazy pipelines ಮತ್ತು recursion.',
        'ଏହି ଅଧ୍ୟାୟ functional programming: pure functions, immutability, currying, composition, lazy pipelines ଓ recursion।',
        'يتناول هذا الفصل البرمجة الوظيفية: الدوال النقية وعدم التغير والتجزئة والتركيب والمعالجة الكسولة والتكرار والمدققات المركبة.',
        'Dieses Kapitel behandelt funktionale Programmierung: reine Funktionen, Unveränderlichkeit, Currying, Komposition, Laziness und Rekursion.'),
    say('pure', 'Pure functions', 'A pure function gives the same output for the same input and changes nothing else. Pass the clock and random numbers in, so tests can control them.',
        'Pure function एक ही input पर एक ही output देता है और कुछ नहीं बदलता। Clock और random numbers बाहर से दें।',
        'Pure function ಒಂದೇ input ಗೆ ಒಂದೇ output ಕೊಡುತ್ತದೆ. Clock ಮತ್ತು random ಹೊರಗಿನಿಂದ ಕೊಡಿ.',
        'Pure function ସମାନ input ରେ ସମାନ output ଦିଏ। Clock ଓ random ବାହାରୁ ଦିଅନ୍ତୁ।',
        'الدالة النقية تعطي النتيجة نفسها للمدخلات نفسها ولا تغير شيئًا آخر. مرر الساعة والأرقام العشوائية من الخارج.',
        'Eine reine Funktion liefert für gleiche Eingaben gleiche Ausgaben und ändert nichts sonst. Gib Uhr und Zufall von außen hinein.'),
    say('immutable', 'Immutability', 'freeze stops changes one level deep. For updates, copy the path you change and share the rest.',
        'freeze एक level तक बदलाव रोकता है। Update के लिए बदलने वाला रास्ता copy करें और बाकी साझा करें।',
        'freeze ಒಂದು ಹಂತ ಮಾತ್ರ ತಡೆಯುತ್ತದೆ. Update ಗೆ ಬದಲಾಗುವ ಭಾಗ copy ಮಾಡಿ.',
        'freeze ଗୋଟିଏ ସ୍ତର ପର୍ଯ୍ୟନ୍ତ ଅଟକାଏ। Update ପାଇଁ ବଦଳୁଥିବା ଅଂଶ copy କରନ୍ତୁ।',
        'يمنع freeze التغيير في مستوى واحد فقط. عند التحديث انسخ المسار الذي تغيره وشارك الباقي.',
        'freeze verhindert Änderungen nur eine Ebene tief. Kopiere bei Updates nur den geänderten Pfad.'),
    say('compose', 'Composition', 'Currying turns a function of many arguments into a chain. pipe joins small functions left to right into a bigger one.',
        'Currying कई arguments वाले function को chain बनाता है। pipe छोटे functions को बाएं से दाएं जोड़ता है।',
        'Currying ಅನೇಕ arguments function ಅನ್ನು chain ಮಾಡುತ್ತದೆ. pipe ಸಣ್ಣ functions ಜೋಡಿಸುತ್ತದೆ.',
        'Currying ଅନେକ arguments function କୁ chain କରେ। pipe ଛୋଟ functions ଯୋଡ଼େ।',
        'التجزئة تحول دالة متعددة المعاملات إلى سلسلة، وتربط pipe دوال صغيرة من اليسار إلى اليمين.',
        'Currying macht aus vielen Argumenten eine Kette. pipe verbindet kleine Funktionen von links nach rechts.'),
    say('lazy', 'Lazy pipelines', 'Array methods do every step for every item. Iterator helpers pass one item at a time and stop early, which saves work on large data.',
        'Array methods हर item पर हर step करते हैं। Iterator helpers एक item पास करते हैं और जल्दी रुकते हैं।',
        'Array methods ಪ್ರತಿ item ಗೆ ಪ್ರತಿ step ಮಾಡುತ್ತವೆ. Iterator helpers ಬೇಗ ನಿಲ್ಲುತ್ತವೆ.',
        'Array methods ପ୍ରତି item ରେ ପ୍ରତି step କରେ। Iterator helpers ଶୀଘ୍ର ଅଟକେ।',
        'تنفذ دوال المصفوفات كل خطوة لكل عنصر، أما مساعدات المكررات فتمرر عنصرًا واحدًا وتتوقف مبكرًا.',
        'Array-Methoden machen jeden Schritt für jedes Element. Iterator-Helfer reichen einzeln weiter und hören früh auf.'),
    say('recursion', 'Recursion', 'JSON and the DOM are trees, so recursion walks them naturally. A trampoline avoids stack overflow for very deep recursion.',
        'JSON और DOM पेड़ हैं, इसलिए recursion उन्हें आसानी से चलता है। Trampoline गहरी recursion में stack overflow रोकता है।',
        'JSON ಮತ್ತು DOM ಮರಗಳು, recursion ಸಹಜ. Trampoline stack overflow ತಡೆಯುತ್ತದೆ.',
        'JSON ଓ DOM ଗଛ, recursion ସ୍ୱାଭାବିକ। Trampoline stack overflow ଅଟକାଏ।',
        'JSON وDOM أشجار، فالتكرار يمشي فيها بطبيعية، ويمنع الترامبولين فيض المكدس عند التكرار العميق.',
        'JSON und DOM sind Bäume, Rekursion läuft sie natürlich ab. Ein Trampolin verhindert Stack-Überläufe.'),
    say('scenario', 'Scenario', 'Tiny checks combine into a validator that reports the exact JSON path of every wrong field.',
        'छोटे checks मिलकर एक validator बनाते हैं जो हर गलत field का JSON path बताता है।',
        'ಸಣ್ಣ checks ಸೇರಿ validator ಆಗುತ್ತವೆ, ಪ್ರತಿ ತಪ್ಪು field ನ JSON path ತೋರಿಸುತ್ತದೆ.',
        'ଛୋଟ checks ମିଶି validator ହୁଏ, ପ୍ରତି ଭୁଲ field ର JSON path ଦେଖାଏ।',
        'تجتمع فحوص صغيرة في مدقق يذكر مسار JSON الدقيق لكل حقل خاطئ.',
        'Kleine Prüfungen ergeben einen Validator, der den JSON-Pfad jedes falschen Feldes nennt.'),
    say('practice', 'Hands-on', 'Practise a pipe helper, a deep freeze, an immutable cart update and a recursive key finder.',
        'pipe helper, deep freeze, immutable cart update और recursive key finder का अभ्यास करें।',
        'pipe, deep freeze, immutable cart update ಮತ್ತು recursive key finder ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'pipe, deep freeze, immutable cart update ଓ recursive key finder ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على دالة pipe والتجميد العميق وتحديث سلة دون تغيير وباحث متكرر عن المفاتيح.',
        'Übe pipe, tiefes Einfrieren, ein unveränderliches Warenkorb-Update und eine rekursive Schlüsselsuche.'),
]

QUIZ = [
    quiz('e', 'Which function is pure?', ['(a, b) => a + b', '() => Date.now()', 'x => { log.push(x) }', '() => Math.random()'], 0, 'Same input, same output.', 'The others read the clock, change outside data or are random.'),
    quiz('e', 'What does Object.freeze do to nested objects?', ['Nothing, it is shallow', 'Freezes them too', 'Deletes them', 'Copies them'], 0, 'One level.', 'Write a deepFreeze or use structuredClone for deep safety.'),
    quiz('e', 'What does pipe(f, g)(x) compute?', ['g(f(x))', 'f(g(x))', 'f(x) + g(x)', 'x'], 0, 'Left to right.', 'compose(f, g)(x) is f(g(x)).'),
    quiz('m', 'What is partial application?', ['Fixing some arguments to create a more specific function', 'Calling half a function', 'A function with no arguments', 'Skipping errors'], 0, 'Specialise.', 'withinTolerance(0.01) gives a tolerance specific check.'),
    quiz('m', 'Why are pure functions easy to test?', ['A test is just input and expected output', 'They are always fast', 'They never return', 'They have no code'], 0, 'No setup.', 'No mocks, no clocks, no network.'),
    quiz('m', 'An immutable update to state.cart.items creates new copies of which objects?', ['state, state.cart and the items array', 'Only the items array', 'Everything in state', 'Nothing'], 0, 'The changed path.', 'Unchanged branches such as state.user are shared.'),
    quiz('m', 'What does fn.length return?', ['The number of declared parameters', 'The length of the source', 'The number of calls', 'Always 0'], 0, 'Arity.', 'curry uses it to know when enough arguments have arrived.'),
    quiz('h', 'Why are iterator helpers faster than map then filter then slice on a large array with take(3)?', ['They stop once three items pass', 'They use workers', 'They skip filter', 'They are not faster'], 0, 'Lazy.', 'Eager arrays process every item at every step.'),
    quiz('h', 'What problem does a trampoline solve?', ['Stack overflow in very deep recursion', 'Slow loops', 'Async errors', 'Memory leaks'], 0, 'Return a function, loop it.', 'The stack never grows beyond one frame.'),
    quiz('h', 'Why is shared mutable test data dangerous?', ['One test can change it and break the next test', 'It uses more memory', 'It is slower', 'Tests cannot read it'], 0, 'Order dependency.', 'Give each test its own copy or freeze the shared data.'),
    quiz('x', 'In the validator scenario, why does each rule return an array instead of throwing?', ['So all problems are collected and reported together', 'Arrays are faster', 'Throwing is not allowed', 'To save memory'], 0, 'Report everything.', 'flatMap combines the lists of problems from every rule.'),
    quiz('x', 'Which pair is equal under the equal() function on this page?', ['{ a: [1, { b: 2 }] } and { a: [1, { b: 2 }] }', '{ a: 1 } and { a: "1" }', '{ a: 1 } and { a: 1, b: 2 }', '[1, 2] and [2, 1]'], 0, 'Same structure and values.', 'Strict equality is used on leaves, so 1 and "1" differ.'),
]

CALC = [
    calc('e', 'pipe(x => x + 1, x => x * 2)(3) gives?', '8', 'Left to right.', ['<span class="eq">(3 + 1) × 2 = 8</span>']),
    calc('e', 'compose(x => x + 1, x => x * 2)(3) gives?', '7', 'Right to left.', ['<span class="eq">3 × 2 + 1 = 7</span>']),
    calc('m', 'A curried function of 3 arguments is called as f(1)(2)(3). How many calls happen in total?', '3', 'One per argument.', ['f(1), then (2), then (3).']),
    calc('m', 'map then filter then slice(0, 3) on 1000 items. How many times does the map callback run?', '1000', 'Eager.', ['map runs on every item before filter starts.']),
    calc('m', 'Lazy: n => n * 2, keep multiples of 3, take 3, starting from 0. How many map calls?', '7', 'Track which pass.', ['0, 6 and 12 come from n = 0, 3 and 6.', 'n runs from 0 to 6, which is 7 calls.']),
    calc('h', 'sumTo(1000) with the trampoline returns?', '500500', 'n(n + 1) ÷ 2.', ['<span class="eq">1000 × 1001 ÷ 2 = 500,500</span>']),
    calc('h', 'How many id values does collect(response, "id") find in the recursion example?', '5', 'Count every level.', ['1, 7, 70, 71 and 710.']),
    calc('x', 'The bad order in the scenario has 2 lines. How many problems does the validator report in total?', '5', 'id, status, then each line.', ['id and status give 2.', 'Line 0 has qty 0, line 1 misses sku and has a string price.', '<span class="eq">2 + 1 + 2 = 5</span>']),
]

EX = [
    ex('pipe', 'e', 'Write pipe', '<p>Write <code>pipe(...fns)</code> that returns a function which passes its input through every function from left to right. With no functions it returns the input unchanged.</p>',
       'function pipe(...fns) {\n  \n}\n',
       [('pipe(x => x + 1, x => x * 2)(3)', 8), ('pipe()(5)', 5), ('pipe(s => s.trim(), s => s.toUpperCase())("  ok ")', 'OK')],
       'function pipe(...fns) {\n  return x => fns.reduce((value, fn) => fn(value), x);\n}', hint='<code>reduce</code> over the functions, starting with the input.', why='compose is the same with reduceRight.'),
    ex('deepfreeze', 'm', 'Deep freeze', '<p>Write <code>deepFreeze(obj)</code> that freezes the object and every nested object and array, then returns it.</p>',
       'function deepFreeze(obj) {\n  \n}\n',
       [('(() => { const o = deepFreeze({ a: { b: [1, { c: 2 }] } }); return [Object.isFrozen(o), Object.isFrozen(o.a), Object.isFrozen(o.a.b), Object.isFrozen(o.a.b[1])]; })()', [True, True, True, True]),
        ('deepFreeze({ x: null, y: 1 }).y', 1)],
       'function deepFreeze(obj) {\n  for (const value of Object.values(obj)) {\n    if (typeof value === "object" && value !== null) deepFreeze(value);\n  }\n  return Object.freeze(obj);\n}', hint='Recurse into every value that is an object, and remember <code>typeof null</code> is "object".', why='Shared fixtures frozen this way throw in strict mode the moment a test tries to change them.'),
    ex('addqty', 'h', 'An immutable cart update', '<p>Write <code>addQty(state, sku, n)</code> that returns a new state where the item with that sku has <code>qty + n</code>. Do not change the original state, and keep <code>state.user</code> as the same object.</p>',
       'function addQty(state, sku, n) {\n  \n}\n',
       [('(() => { const s = { user: { id: 1 }, cart: { items: [{ sku: "PEN", qty: 1 }, { sku: "INK", qty: 2 }] } }; const t = addQty(s, "PEN", 2); return [s.cart.items[0].qty, t.cart.items[0].qty, t.cart.items[1] === s.cart.items[1], t.user === s.user, t !== s]; })()', [1, 3, True, True, True])],
       'function addQty(state, sku, n) {\n  return {\n    ...state,\n    cart: {\n      ...state.cart,\n      items: state.cart.items.map(i => (i.sku === sku ? { ...i, qty: i.qty + n } : i)),\n    },\n  };\n}', hint='Spread each level on the path: state, cart, the items array, the one item.', why='Unchanged items stay the same objects, so a UI can skip re-rendering them.'),
    ex('findkey', 'x', 'Find every value of a key', '<p>Write <code>findAll(node, key)</code> that returns every value stored under <code>key</code> anywhere inside nested objects and arrays, in the order a depth first walk meets them.</p>',
       'function findAll(node, key) {\n  \n}\n',
       [('findAll({ id: 1, a: [{ id: 2 }, { b: { id: 3 } }] }, "id")', [1, 2, 3]), ('findAll([{ price: 5 }, [{ price: 7 }]], "price")', [5, 7]), ('findAll("text", "id")', [])],
       'function findAll(node, key) {\n  const out = [];\n  const walk = n => {\n    if (Array.isArray(n)) n.forEach(walk);\n    else if (n && typeof n === "object") {\n      for (const [k, v] of Object.entries(n)) {\n        if (k === key) out.push(v);\n        walk(v);\n      }\n    }\n  };\n  walk(node);\n  return out;\n}',
       hint='An inner <code>walk</code> function that handles arrays, objects and everything else.', why='API tests use this to check that every price in a response is positive, wherever it appears.'),
]

T = {
    'slug': 'js-functional', 'title': 'Functional programming in JavaScript', 'short': 'Functional style', 'emoji': '🧩', 'module': MODULE, 'minutes': 16,
    'lead': 'Write code that is simple to test: pure functions with side effects pushed to the edges, immutability and copy on change updates, currying, partial application and composition, lazy pipelines, recursion on real JSON trees, and an API validator built from tiny functions.',
    'desc': 'Functional JavaScript: pure functions, side effects, immutability, Object.freeze, structuredClone, currying, partial application, compose and pipe, lazy iterator helpers, reduce, recursion, trampolines and composable validators.',
    'summary': 'Pure functions and injecting the clock, freeze, deep freeze and immutable updates, curry, partial application, pipe and compose, eager arrays against lazy iterator helpers, recursion over JSON, trampolines and deep equality, and a composable validator that reports the JSON path of each wrong field.',
    'keywords': ['functional programming', 'pure function', 'side effects', 'immutability', 'Object.freeze', 'currying', 'partial application', 'compose', 'pipe', 'lazy evaluation', 'recursion', 'trampoline', 'validator', 'interview'],
    'qa_intro': 'Functional habits make code testable and test code reliable: inject the clock, never change shared fixtures, and build checks from small reusable functions.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
