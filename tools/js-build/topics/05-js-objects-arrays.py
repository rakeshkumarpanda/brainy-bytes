# Chapter 5: objects, destructuring, spread and copies, arrays and every array method, grouping.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('📦', 'Working with data', 'js-data', 'Objects, arrays, text, numbers, dates, JSON and collections: the data every app and every test handles.')

CODES = {
    'objects': run('''
const product = {
  id: 101,
  name: "Wireless Mouse",
  "list-price": 899,            // a key with a dash needs quotes
  tags: ["electronics", "office"],
  seller: { name: "TechMart", rating: 4.6 },
  label() { return `${this.name} (#${this.id})`; },   // a method
};

console.log(product.name, product["list-price"], product.seller.rating);
const field = "id";
console.log(product[field]);       // brackets take any expression
console.log(product.label());

product.stock = 25;                // add
product.name = "Silent Mouse";     // change
delete product.tags;               // remove
console.log("stock" in product, Object.hasOwn(product, "tags"));
console.log(Object.keys(product));
''', 'Creating and changing objects'),
    'object-tools': run('''
const name = "Asha", role = "admin";
const key = "lastLogin";
const user = { name, role, [key]: "2026-10-20" };   // shorthand and a computed key
console.log(user);

console.log(Object.values(user));
for (const [k, v] of Object.entries(user)) console.log(`${k} -> ${v}`);

const prices = { pen: 20, book: 350, bag: 1200 };
const withTax = Object.fromEntries(
  Object.entries(prices).map(([item, p]) => [item, Math.round(p * 1.18)])
);
console.log(withTax);

const config = Object.freeze({ baseUrl: "https://shop.example", retries: 2 });
config.retries = 99;               // ignored (it would throw in strict code)
console.log(config.retries);
''', 'Shorthand, entries and freeze', file='objtools.cjs'),
    'destructure': run('''
const response = {
  status: 200,
  data: { user: { id: 7, name: "Asha", email: "asha@example.com" }, roles: ["admin", "editor"] },
};

const { status, data: { user: { name, email }, roles: [firstRole, ...otherRoles] } } = response;
console.log(status, name, email, firstRole, otherRoles);

const { timeout = 5000, retries: maxRetries = 1 } = { retries: 3 };   // defaults and renaming
console.log(timeout, maxRetries);

let a = 1, b = 2;
[a, b] = [b, a];                    // swap without a temporary variable
console.log(a, b);

const [, second, , fourth = "none"] = ["x", "y", "z"];
console.log(second, fourth);

const { id, ...withoutId } = response.data.user;   // take one field, keep the rest
console.log(id, withoutId);
''', 'Destructuring objects and arrays'),
    'fixture-shape': show('''
// Playwright: the test receives one object and destructures the fixtures it needs
test("search shows results", async ({ page, request, baseURL }) => {
  await page.goto(baseURL + "/search?q=phone");
});

// Jest and Vitest: test.each rows are destructured too
test.each([
  { input: "Secret12", valid: true },
  { input: "short", valid: false },
])("password $input is valid: $valid", ({ input, valid }) => {
  expect(isValidPassword(input)).toBe(valid);
});
''', 'Destructuring inside test runners', note='Snippets, full runs in chapters {{n:js-unit-testing}} to {{n:js-ui-automation}}'),
    'spread': run('''
const defaults = { browser: "chromium", headless: true, retries: 0 };
const ciConfig = { ...defaults, retries: 2 };           // later keys win
console.log(ciConfig);

const base = [1, 2, 3];
const more = [0, ...base, 4];
console.log(more);

const order = { id: 1, items: [{ sku: "A1", qty: 1 }] };
const shallow = { ...order };
shallow.items[0].qty = 99;                               // nested objects are still shared
console.log(order.items[0].qty);

const deep = structuredClone(order);
deep.items[0].qty = 1;
console.log(order.items[0].qty, deep.items[0].qty);
''', 'Spread, shallow copies and deep copies'),
    'arrays': run('''
const tests = ["login", "search"];
tests.push("checkout");          // add to the end
tests.unshift("setup");          // add to the start
console.log(tests, tests.length);
console.log(tests[0], tests.at(-1));   // at(-1) is the last item

const last = tests.pop();        // remove from the end
const first = tests.shift();     // remove from the start
console.log(first, last, tests);

const nums = [10, 20, 30, 40, 50];
console.log(nums.slice(1, 3));           // copy part, original unchanged
const removed = nums.splice(1, 2, 99);   // remove 2 items at index 1 and insert 99
console.log(removed, nums);

console.log(nums.includes(99), nums.indexOf(40), nums.join(" | "));
console.log(Array.from({ length: 4 }, (_, i) => i * i));
console.log([1, [2, [3, [4]]]].flat(Infinity));
''', 'Array basics'),
    'non-mutating': run('''
const scores = [72, 95, 61, 88];

const sortedCopy = scores.toSorted((a, b) => a - b);   // ES2023: a new sorted array
const reversedCopy = scores.toReversed();
const replaced = scores.with(0, 100);                 // copy with index 0 replaced
console.log(scores);
console.log(sortedCopy, reversedCopy, replaced);

scores.sort();                                        // sorts in place, and as TEXT by default
console.log(scores);
console.log([10, 9, 100, 1].sort());                  // the classic surprise
console.log([10, 9, 100, 1].sort((a, b) => a - b));   // numbers need a compare function
''', 'Sorting, and copies instead of changes'),
    'methods': run('''
const cart = [
  { sku: "A1", name: "Mouse", price: 899, qty: 2, inStock: true },
  { sku: "B2", name: "Keyboard", price: 2499, qty: 1, inStock: true },
  { sku: "C3", name: "Webcam", price: 3999, qty: 1, inStock: false },
  { sku: "D4", name: "Pad", price: 299, qty: 3, inStock: true },
];

const names = cart.map(item => item.name);
const available = cart.filter(item => item.inStock);
const total = available.reduce((sum, item) => sum + item.price * item.qty, 0);
const webcam = cart.find(item => item.sku === "C3");
const cheapIndex = cart.findIndex(item => item.price < 500);
const anyOut = cart.some(item => !item.inStock);
const allPriced = cart.every(item => item.price > 0);

console.log(names);
console.log(available.length, total);
console.log(webcam.name, cheapIndex, anyOut, allPriced);
console.log(cart.findLast(item => item.inStock).name);
console.log(cart.flatMap(item => Array(item.qty).fill(item.sku)));
''', 'map, filter, reduce, find, some and every'),
    'chain': run('''
const orders = [
  { id: 1, customer: "asha", total: 1200, status: "delivered" },
  { id: 2, customer: "ravi", total: 450, status: "cancelled" },
  { id: 3, customer: "asha", total: 3100, status: "delivered" },
  { id: 4, customer: "mei", total: 980, status: "delivered" },
];

const topDelivered = orders
  .filter(o => o.status === "delivered")
  .toSorted((a, b) => b.total - a.total)
  .slice(0, 2)
  .map(o => `#${o.id} ${o.customer} ₹${o.total}`);
console.log(topDelivered);
''', 'Chaining methods into a pipeline'),
    'group': run('''
const results = [
  { name: "login", suite: "auth", status: "passed" },
  { name: "logout", suite: "auth", status: "failed" },
  { name: "search", suite: "catalog", status: "passed" },
  { name: "filters", suite: "catalog", status: "passed" },
  { name: "pay", suite: "checkout", status: "failed" },
];

const bySuite = Object.groupBy(results, r => r.suite);       // ES2024
console.log(Object.keys(bySuite), bySuite.auth.length);

const counts = results.reduce((acc, r) => {
  acc[r.status] = (acc[r.status] ?? 0) + 1;
  return acc;
}, {});
console.log(counts);

const suites = [...new Set(results.map(r => r.suite))];      // unique values
console.log(suites);

const failedSuites = Object.entries(bySuite)
  .filter(([, list]) => list.some(r => r.status === "failed"))
  .map(([suite]) => suite);
console.log(failedSuites);
''', 'Grouping, counting and unique values'),
    'scenario': run('''
// Text read from the product cards of a listing sorted by "Price: low to high"
const cardTexts = [
  "Wireless Mouse ₹899",
  "USB Hub ₹1,299",
  "Keyboard ₹2,499",
  "USB Hub ₹1,299",
  "Webcam ₹2,199",
];

const products = cardTexts.map(text => {
  const [, name, price] = text.match(/^(.*) ₹([\\d,]+)$/);
  return { name, price: Number(price.replaceAll(",", "")) };
});
const prices = products.map(p => p.price);

const outOfOrder = prices.findIndex((p, i) => i > 0 && p < prices[i - 1]);
const isSorted = outOfOrder === -1;
const seen = new Set();
const duplicates = products.filter(p => seen.has(p.name) || !seen.add(p.name)).map(p => p.name);

console.log("prices:", prices);
console.log("sorted:", isSorted, isSorted ? "" : `(breaks at position ${outOfOrder}: ${prices[outOfOrder - 1]} then ${prices[outOfOrder]})`);
console.log("duplicates:", duplicates);
console.log("cheapest:", Math.min(...prices), "dearest:", Math.max(...prices));
''', 'Check a sorted product listing'),
    'vitest-arrays': test({
        'package.json': pkg('listing', 'module', {'test': 'vitest run'}),
        'listing.js': '''
export function parseCards(texts) {
  return texts.map(text => {
    const [, name, price] = text.match(/^(.*) ₹([\\d,]+)$/);
    return { name, price: Number(price.replaceAll(",", "")) };
  });
}

export const isSortedAsc = list => list.every((x, i) => i === 0 || list[i - 1] <= x);
''',
        'listing.test.js': '''
import { describe, test, expect } from "vitest";
import { parseCards, isSortedAsc } from "./listing.js";

const cards = ["Wireless Mouse ₹899", "USB Hub ₹1,299", "Keyboard ₹2,499"];

describe("product listing", () => {
  test("parses every card into name and price", () => {
    expect(parseCards(cards)).toEqual([
      { name: "Wireless Mouse", price: 899 },
      { name: "USB Hub", price: 1299 },
      { name: "Keyboard", price: 2499 },
    ]);
  });

  test("contains the hub, whatever else is there", () => {
    expect(parseCards(cards)).toContainEqual({ name: "USB Hub", price: 1299 });
    expect(parseCards(cards)).toEqual(expect.arrayContaining([expect.objectContaining({ name: "Keyboard" })]));
  });

  test.each([
    [[1, 2, 2, 5], true],
    [[3, 1], false],
    [[], true],
  ])("isSortedAsc(%j) is %s", (list, expected) => {
    expect(isSortedAsc(list)).toBe(expected);
  });
});
''',
    }, 'npx vitest run --reporter=verbose', 'Array and object matchers in Vitest', show=['listing.js', 'listing.test.js'],
        replace=[(r' \d+ms', ''), (r'Start at\s+[\d:]+', 'Start at  10:00:00'), (r'Duration\s+[^\n]+', 'Duration  310ms'), (r'(?m)^ RUN .*$', ' RUN  v5 /project')]),
}

PARTS = [
    part('objects', '🗃️', 'Objects', '''
<h3>The card in the card file</h3>
<p>At the vet’s every animal has a card. Name: Bruno. Kind: dog. Weight: 14 kilos. Owner: Mrs Nowak, and below it her telephone number. If Bruno puts on weight, the 14 is crossed out. If he gets a chip, a new line is added. The card holds together what belongs together.</p>
<p>An <b>object</b> in JavaScript is such a card. Each line has a <b>key</b> on the left and a <b>value</b> on the right. A value can be a number, a text, a list or another card, just like the owner with her own number.</p>
[[objects]]
<p>The product has an id, a name, a list of tags and a seller, who is an object himself. The last entry is a function. A function in an object is called a <b>method</b>. It can use <code>this</code> to read the other lines of its own card.</p>
<p>There are two ways to read. With a dot when the key is an ordinary word: <code>product.name</code>. With square brackets when it is unusual, like <code>"list-price"</code> with its hyphen, or when the key itself stands in a variable. In the example <code>field</code> contains the word &ldquo;id&rdquo;, so <code>product[field]</code> reads the line id and gives 101.</p>
<p>Then the card is changed. A new line is added simply by writing to it. An existing one is overwritten. <code>delete</code> removes one. At the end the keys are listed, and <code>tags</code> is gone while <code>stock</code> has appeared.</p>
<ul>
<li>Use dot notation (<code>user.name</code>) for normal keys and brackets (<code>user["list-price"]</code>, <code>user[field]</code>) for unusual keys or keys held in a variable.</li>
<li>Reading a missing key gives <code>undefined</code>, not an error. Reading a key <i>of</i> a missing object is the error.</li>
<li><code>Object.hasOwn(obj, key)</code> checks whether the object itself has the key.</li>
</ul>
<p>The second point in the list is the most important in everyday life. If you ask for a line that is not there, you get <code>undefined</code> and no error. The error comes only when you want to go on from there. Bruno&rsquo;s card without a line for insurance is no problem. Asking for the telephone number of the insurance that does not exist is one.</p>
<p class="key">An object keeps values under names. Read a normal key with a dot, a key from a variable with brackets, and remember that a missing key gives undefined.</p>
<h3>Working with the whole card</h3>
[[object-tools]]
<p>The first lines save writing. If the variable has the same name as the key, you write the name once. <code>[key]</code> in square brackets uses the content of the variable as the key.</p>
<p>Then <code>Object.values</code> gives all values, and <code>Object.entries</code> gives pairs of key and value. The part with the prices shows what this is good for. Objects have no <code>map</code>. So you turn the object into pairs, work on the pairs, and put them together again with <code>Object.fromEntries</code>. Twenty rupees for a pen become 24 with 18 percent tax, rounded.</p>
<p>At the end the configuration is laminated with <code>Object.freeze</code>. The attempt to set <code>retries</code> to 99 has no effect. In strict code it would even be an error, and that is better, because then you notice it.</p>
<div class="tip"><code>Object.entries</code> and <code>Object.fromEntries</code> together let you use every array method on an object: turn it into pairs, transform them, turn them back.</div>
''', qa=True, kw=['object', 'property', 'key', 'dot notation', 'bracket notation', 'computed key', 'shorthand', 'Object.keys', 'Object.values', 'Object.entries', 'Object.fromEntries', 'Object.hasOwn', 'Object.freeze', 'delete']),
    part('destructuring', '✂️', 'Destructuring', '''
<h3>Unpacking the shopping bag</h3>
<p>You come home, put the bag on the table and take things out: the milk goes in the fridge, the bread in the bread bin. You do not go back to the bag every time you want milk and say &ldquo;bag dot milk&rdquo;. You unpack once.</p>
<p><b>Destructuring</b> is this unpacking. On the left side of the equals sign you draw the shape of the bag and write names in the places that interest you.</p>
[[destructure]]
<p>The first line looks wild, so take it slowly. The answer from the server contains <code>status</code> and <code>data</code>. In <code>data</code> there is a <code>user</code>, and in it <code>name</code> and <code>email</code>. The left side copies exactly this structure. At the end there are five simple variables: 200, Asha, her address, the first role &ldquo;admin&rdquo;, and with three dots the rest of the roles as a list.</p>
<p>Below that come the small extras. <code>timeout = 5000</code> means: if it is missing, take this. <code>retries: maxRetries</code> means: take the value from <code>retries</code>, but call it <code>maxRetries</code> in my code. The swap of <code>a</code> and <code>b</code> works without a third variable. In a list you can skip places by leaving out the name and only writing the comma.</p>
<p>The last line is a trick that you will see often. <code>const { id, ...withoutId }</code> takes one thing out and keeps the rest. That is how you remove a password from a user before you send the user on.</p>
<p class="key">Destructuring unpacks an object or a list into variables in one line. It can rename, set defaults, skip places and collect the rest.</p>
<p>Do not overdo it. If somebody needs a minute to understand the left side, two short lines are better than one clever one.</p>
<h3>Where you have seen it without knowing</h3>
[[fixture-shape]]
<p>The two curly brackets in <code>async ({ page }) =&gt;</code> puzzle everybody who opens a Playwright test for the first time. They are nothing special. Playwright hands over one single bag with everything it has, and the test takes out only what it needs. The outer round brackets are those of the function, the inner curly ones unpack.</p>
<div class="qa-box">In Playwright, <code>async ({ page })</code> is destructuring: the runner passes one object of fixtures and you pick the ones you need. Only the fixtures you name are set up, which keeps tests fast.</div>
<p>It is a bit like a hotel buffet at which the dish is cooked only when somebody orders it. If no test asks for <code>request</code>, it is not prepared.</p>
''', qa=['Playwright', 'Jest', 'Vitest'], qa_why='Playwright fixtures and test.each rows arrive as objects you destructure.',
        kw=['destructuring', 'object destructuring', 'array destructuring', 'default values', 'rename', 'rest in destructuring', 'swap', 'fixtures', 'test.each']),
    part('spread', '🧬', 'Spread, copies and immutability', '''
<h3>Last year&rsquo;s form</h3>
<p>Every spring a sports club needs a letter to its members. Nobody writes it anew. They take last year&rsquo;s letter, make a copy and change the date and the fee. The old letter remains in the folder as it was.</p>
<p>With three dots you make such a copy. <code>{ ...defaults, retries: 2 }</code> means: take everything from the defaults, and then retries is 2. If a key occurs twice, the later one wins. So the changes always stand on the right.</p>
[[spread]]
<p>The first output shows the settings for the test machine. Browser and headless come from the defaults, retries is new. The second shows the same with a list: a 0 in front, a 4 behind, and in between everything that was there.</p>
<p>Then follows a surprise. The program copies an order and changes the quantity in the copy to 99. And in the original it now also says 99.</p>
<div class="viz" data-viz="lanes" data-k="copies"></div>
<p>The animation shows why. In step 2 a second outer object appears. But its line <code>items</code> holds an arrow, and the arrow leads to the same list. The copying machine has copied the slip that says &ldquo;see folder 12&rdquo;. It has not copied folder 12. This is called a <b>shallow copy</b>.</p>
<p><code>structuredClone</code> also goes through all the folders inside. That is a <b>deep copy</b>. After that you can change what you like, and the original stays untouched. The last output shows 99 in the original and 1 in the copy.</p>
<div class="exam">Spread makes a <b>shallow</b> copy: the outer object is new, but nested objects and arrays are shared. Use <code>structuredClone</code> for a full deep copy.</div>
<p class="key">Three dots copy only the outer layer, and later keys win. Nested objects are still shared, and structuredClone copies everything down to the bottom.</p>
<h3>Why people prefer copying to changing</h3>
<p>You may think that all this copying is laborious. Simply changing the object would be shorter. But then it changes for everybody who has the key to it. If you copy, the old state still exists and nobody is surprised. Libraries such as React even rely on it. They look only at whether it is a new object, and if not, they do not draw anything.</p>
<div class="qa-box">Shared nested test data is a common cause of tests that pass alone and fail together. Give each test its own copy with <code>structuredClone(baseOrder)</code>, or build data with a factory function as in {{ch:js-functions}}.</div>
''', qa=True, kw=['spread', 'shallow copy', 'deep copy', 'structuredClone', 'immutability', 'defaults and overrides', 'object merge']),
    part('arrays', '📚', 'Arrays', '''
<h3>The queue at the bakery</h3>
<p>On Saturday morning people are standing in front of the bakery. The first one is served and leaves at the front. New ones join at the back. Now and then somebody lets a friend in. An <b>array</b> is such a queue: a list in which the order matters.</p>
<p>There is one thing to get used to. Counting begins at 0. The first person has number 0, the second number 1. Imagine the number as the answer to the question: how many people are standing in front of me.</p>
[[arrays]]
<p><code>push</code> joins at the back, <code>unshift</code> pushes in at the front. <code>pop</code> takes from the back, <code>shift</code> from the front. <code>at(-1)</code> reads the last one without your having to know how many there are.</p>
<p>The pair <code>slice</code> and <code>splice</code> sounds alike and does very different things. <code>slice(1, 3)</code> takes a photograph of places 1 and 2. The queue remains as it is. <code>splice(1, 2, 99)</code> reaches in: from place 1 remove two and put a 99 in their place. You can see it in the output. The removed ones are 20 and 30, and the list is now 10, 99, 40, 50.</p>
<p>Then come three questions: is 99 in it, at which place is 40, and please join everything with a line between. <code>Array.from</code> makes a new list by a rule, here the squares of 0 to 3. <code>flat</code> presses nested lists into one single level.</p>
<div class="tw"><table class="jt"><tr><th>Changes the array</th><th>Returns a new array or value</th></tr>
<tr><td><code>push pop shift unshift splice sort reverse fill</code></td><td><code>slice concat map filter flat flatMap toSorted toReversed toSpliced with</code></td></tr>
</table></div>
<p class="key">An array is an ordered list that starts at 0. Some methods change the list itself and others give back a new one, and you must know which is which.</p>
<h3>Sorting and a very old surprise</h3>
<p>The left column of the table deserves respect. Whoever sorts a list that others are using too changes it for all of them.</p>
[[non-mutating]]
<p>In the first half <code>toSorted</code>, <code>toReversed</code> and <code>with</code> deliver new lists, and the original stays 72, 95, 61, 88. In the second half <code>sort</code> changes it.</p>
<p>Then look at the last two lines. <code>[10, 9, 100, 1].sort()</code> gives 1, 10, 100, 9. That looks like nonsense, but it follows a rule: without instructions <code>sort</code> compares texts, letter by letter as in a dictionary. &ldquo;100&rdquo; begins with a 1, so it stands before &ldquo;9&rdquo;. For numbers you have to say how to compare. <code>(a, b) =&gt; a - b</code> means: if the result is negative, a comes first.</p>
<div class="warn"><code>sort()</code> without a compare function sorts as <b>text</b>, so <code>100</code> comes before <code>9</code>. For numbers always pass <code>(a, b) =&gt; a - b</code>. It also changes the original array. ES2023 added <code>toSorted</code>, <code>toReversed</code>, <code>toSpliced</code> and <code>with</code>, which leave the original alone.</div>
''', kw=['array', 'index', 'length', 'at', 'push', 'pop', 'shift', 'unshift', 'splice', 'slice', 'includes', 'indexOf', 'join', 'Array.from', 'flat', 'sort', 'compare function', 'toSorted', 'toReversed', 'with']),
    part('array-methods', '⚙️', 'Array methods: map, filter, reduce and friends', '''
<h3>The conveyor belt with stations</h3>
<p>In a small juice factory apples come along a belt. At the first station a woman takes out the rotten ones. At the second each apple is washed. At the third a machine presses them all into one jug. There are fewer after the first station, just as many after the second, and at the end there is only one thing.</p>
<p>These three stations have names in JavaScript: <code>filter</code>, <code>map</code> and <code>reduce</code>. You hand a function to each, and it says what should happen to a single apple. The belt runs by itself.</p>
<div class="viz" data-viz="arr"></div>
<p>Enter your own numbers, choose a method and step through. With <code>map</code> a new number appears below for every number above. With <code>filter</code> some places stay empty. With <code>reduce</code> one single value grows. And with <code>find</code>, <code>some</code> and <code>every</code> you see the belt stop early, as soon as the answer is certain.</p>
[[methods]]
<p>A cart with four items. <code>map</code> takes the names, so four names. <code>filter</code> keeps what is in stock, three of them. <code>reduce</code> adds up: 899 times 2, plus 2499, plus 299 times 3. That is 1798 and 2499 and 897, together 5194. The <code>0</code> at the end is the empty jug with which the calculation begins. Never leave it out, because with an empty list <code>reduce</code> would otherwise fail.</p>
<p><code>find</code> delivers the first match, <code>findIndex</code> its place, <code>some</code> asks whether at least one matches, and <code>every</code> whether all do.</p>
<div class="tw"><table class="jt"><tr><th>Method</th><th>Returns</th><th>Typical use</th></tr>
<tr><td><code>map</code></td><td>new array, same length</td><td>turn elements into their text, products into prices</td></tr>
<tr><td><code>filter</code></td><td>new array, only matching items</td><td>failed tests, items in stock</td></tr>
<tr><td><code>reduce</code></td><td>one value built up step by step</td><td>totals, counts, grouping</td></tr>
<tr><td><code>find</code>, <code>findLast</code></td><td>the first (or last) matching item, or undefined</td><td>the row for one SKU</td></tr>
<tr><td><code>findIndex</code></td><td>its index, or -1</td><td>where a sort order breaks</td></tr>
<tr><td><code>some</code>, <code>every</code></td><td>true or false, and they stop early</td><td>"any error shown", "all prices positive"</td></tr>
<tr><td><code>flatMap</code></td><td>map, then flatten one level</td><td>one row per quantity</td></tr>
</table></div>
<p class="key">map changes every item, filter keeps some, reduce makes one value out of all. find, some and every stop as soon as the answer is known.</p>
<h3>Several stations in a row</h3>
[[chain]]
<p>Read a chain like this from top to bottom, like a recipe. Only delivered orders. The most expensive first. Of these the first two. Turn each into a line of text. The words are so close to the sentence you would say aloud that no comment is needed. A loop with the same task would have three variables and two <code>if</code> lines.</p>
<p>It is not true that you must always write it this way. If a step needs <code>await</code>, or if you want to stop in the middle, <code>for...of</code> is the better choice.</p>
<div class="qa-box">Playwright's <code>locator.allTextContents()</code> and Cypress's <code>.then($els =&gt; [...$els].map(el =&gt; el.innerText))</code> hand you an array of strings. From there it is plain JavaScript: <code>map</code> to numbers, <code>every</code> to check sorting, <code>filter</code> to find bad rows.</div>
''', qa=['Playwright', 'Cypress', 'Selenium'], qa_why='Lists of element texts are arrays, and checking them is map, filter and every.',
        kw=['map', 'filter', 'reduce', 'find', 'findIndex', 'findLast', 'some', 'every', 'flatMap', 'method chaining', 'allTextContents', 'array of elements']),
    part('grouping', '🧺', 'Grouping, counting and unique values', '''
<h3>Sorting the washing</h3>
<p>Before you wash, you make piles: white, dark, coloured. You take one piece after the other from the basket and throw it onto the pile where it belongs. If there is no pile yet, you start one. Afterwards you can answer questions that were difficult before. How many dark things are there. Which pile is the largest.</p>
<p>Reports consist almost entirely of such piles.</p>
[[group]]
<p><code>Object.groupBy</code> gets the list and a function that names the pile. The result is an object with one list for each suite. There are three suites, and in &ldquo;auth&rdquo; there are 2 results.</p>
<p>Then <code>reduce</code> counts. The line <code>(acc[r.status] ?? 0) + 1</code> is the moment when there is no pile yet: take the number that is there, or 0 if there is none, and add one. In the end it says 3 passed and 2 failed.</p>
<p>A <code>Set</code> is a bag that refuses to take the same thing twice. If you throw five suites in, three remain. And the last block combines everything: make pairs out of the piles, keep those in which at least one test has failed, and take only the name. Auth and checkout, there the team has to look.</p>
<p class="key">Group with Object.groupBy, count with reduce and remove duplicates with a Set. With these three you can build almost every report.</p>
<div class="tip"><code>[...new Set(list)]</code> is the shortest way to remove duplicates from a list of strings or numbers. For objects, compare a key, as the scenario below does.</div>
<p>Why not count in a loop. You can, and for a beginner it is a good exercise. The advantage of the short forms is that they carry their intention in their names. Whoever reads <code>groupBy</code> knows what is coming, before looking at the details.</p>
''', qa=True, kw=['Object.groupBy', 'Map.groupBy', 'group by', 'count', 'reduce to object', 'unique values', 'Set', 'remove duplicates']),
    part('scenario', '🎬', 'Real world scenario: verify a sorted product listing', '''
<h3>Checking the shelf with your own eyes</h3>
<p>A supermarket advertises: &ldquo;Sorted by price, cheapest first.&rdquo; A tester does not believe it and walks along the shelf with a notepad. She writes down every price, compares each with the one before, and makes a mark when something stands there twice.</p>
<div class="scenario"><b>The situation</b>A shop's "Price: low to high" sort has had bugs before. You read the text of every product card on the page and must check three things: the prices really go up, no product is listed twice, and the cheapest and dearest prices are right.</div>
[[scenario]]
<p>First each text is taken apart into a name and a price. The pattern in <code>match</code> means: any text, then the rupee sign, then digits and commas. The comma has to go, otherwise <code>Number</code> would not be able to do anything with it.</p>
<p><code>outOfOrder</code> looks for the first place where a price is smaller than the one before. That is place 3, because 2499 is followed by 1299. If there were none, the answer would be -1, and the list would be sorted.</p>
<p>For the duplicates a <code>Set</code> serves as memory. For each product the question is: have I seen you before. If not, it is entered. &ldquo;USB Hub&rdquo; is already in it the second time and ends up on the list.</p>
<p>Two findings, one cause. The second hub should not be there at all. A good report says that, instead of describing two separate problems.</p>
[[vitest-arrays]]
<p>In a real project the taking apart lives in a file of its own and has its own small tests. Look at the names of the tests in the output. One of them says that <code>isSortedAsc([])</code> is true. The empty list counts as sorted. That is a decision that somebody has to make, and here it is written down.</p>
<div class="tw"><table class="jt"><tr><th>Matcher</th><th>Passes when</th></tr>
<tr><td><code>toEqual(list)</code></td><td>same items, same order, compared deeply</td></tr>
<tr><td><code>toContainEqual(item)</code></td><td>at least one item deeply equals <code>item</code></td></tr>
<tr><td><code>expect.arrayContaining([...])</code></td><td>the listed items appear, in any order, others allowed</td></tr>
<tr><td><code>expect.objectContaining({...})</code></td><td>the listed keys match, other keys allowed</td></tr>
<tr><td><code>toHaveLength(n)</code></td><td>the length is <code>n</code></td></tr>
</table></div>
<h3>A second example: the lost property list in Kalamata</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Dimitra works in the lost property office of the bus company in Kalamata. Every evening the drivers send her a list. Umbrella, line 2. Phone, line 5. Umbrella, line 2. She types it all into one long table, and when somebody calls, she scrolls.</p>
<p>Her colleague Nikos builds her something. He groups the things by kind, and suddenly she sees: of 41 things 17 are umbrellas. He groups by line, and it turns out that 12 of the umbrellas come from line 2, which goes to the beach. Dimitra asks the driver to make an announcement at the last stop. The next week there are 4.</p>
<p>Then something strange happens. Nikos sorts the list by date for his own report, with <code>sort</code>. An hour later Dimitra calls: &ldquo;My list is in the wrong order. I had it by line.&rdquo; Both of them had the same array. Nikos had changed it for both without meaning to. He replaces <code>sort</code> with <code>toSorted</code>, one word with two more letters, and from then on each has their own order.</p>
<h3>A wrong belief: copying costs too much</h3>
<p>Many people avoid copies because they sound slow. For lists with a few hundred or a few thousand entries you will not be able to measure the difference. What you will be able to measure is the hour you spend looking for the place that changed your data behind your back. Only when a list is really large and a measurement shows it is it worth thinking about changing something in place.</p>
<p class="key">Turn the texts from the page into objects first. Then checking order, duplicates and extremes takes one short line each.</p>
<h3>What you should take with you</h3>
<p>An object is a card with names, an array is a queue with an order. You unpack both in one line, you copy both with three dots, and with both you have to remember that nested things are still shared. The great majority of the work with lists consists of keeping, changing and summing up. And before you sort anything, ask yourself who else is looking at this list.</p>
<p>Something for today: write down ten things from your fridge as objects with <code>name</code>, <code>kind</code> and <code>days</code> left until they expire. Then find with one chain everything that expires in the next three days, sorted by urgency, and print only the names. You will probably know afterwards what there is for dinner.</p>
''', qa=['Vitest', 'Jest', 'Playwright'], kw=['sorted listing', 'sort check', 'duplicates', 'toEqual', 'toContainEqual', 'arrayContaining', 'objectContaining', 'test.each', 'Vitest']),
]

LANES = {
    'copies': {'t': 'Shallow copy against deep copy', 'code': 'const order = { id: 1, items: [{ qty: 1 }] };\nconst shallow = { ...order };\nshallow.id = 2;\nshallow.items[0].qty = 99;\nconst deep = structuredClone(order);\ndeep.items[0].qty = 5;',
               'lanes': ['Names', 'Outer objects', 'Nested items'], 'tone': [2, 0, 3],
               'steps': [{'l': 1, 'v': [['order → #1'], ['#1 { id: 1, items → #A }'], ['#A [{ qty: 1 }]']], 'm': 'order points at object #1, whose items property points at array #A.'},
                         {'l': 2, 'v': [['order → #1', 'shallow → #2'], ['#1 { id: 1, items → #A }', '#2 { id: 1, items → #A }'], ['#A [{ qty: 1 }]']], 'm': 'Spread creates a new outer object #2, but copies the arrow to #A. The array is shared.'},
                         {'l': 3, 'v': [['order → #1', 'shallow → #2'], ['#1 { id: 1, items → #A }', '#2 { id: 2, items → #A }'], ['#A [{ qty: 1 }]']], 'm': 'Changing a top level key only changes #2.'},
                         {'l': 4, 'v': [['order → #1', 'shallow → #2'], ['#1 { id: 1, items → #A }', '#2 { id: 2, items → #A }'], ['#A [{ qty: 99 }]']], 'm': 'Changing a nested value changes #A, which order also uses. This is the shallow copy trap.'},
                         {'l': 5, 'v': [['order → #1', 'shallow → #2', 'deep → #3'], ['#1 { id: 1, items → #A }', '#2 { id: 2, items → #A }', '#3 { id: 1, items → #B }'], ['#A [{ qty: 99 }]', '#B [{ qty: 99 }]']], 'm': 'structuredClone copies every level, so deep gets its own array #B.'},
                         {'l': 6, 'v': [['order → #1', 'shallow → #2', 'deep → #3'], ['#1 { id: 1, items → #A }', '#2 { id: 2, items → #A }', '#3 { id: 1, items → #B }'], ['#A [{ qty: 99 }]', '#B [{ qty: 5 }]']], 'm': 'Changes to deep never reach order.'}]},
}

INFO = {'title': 'Data in, data checked', 'panels': [
    panel([['e', '🗃️'], ['t', '{ name: "Asha", role: "admin" }', {'b': 1, 'size': 11}]], 'Objects', 'Named values grouped together.', 'Dot for normal keys, brackets for keys in variables or with dashes.'),
    panel([['e', '✂️'], ['t', 'const { name } = user', {'b': 1}]], 'Destructure', 'Pull values out in one line.', 'Playwright fixtures and test.each rows use exactly this.'),
    panel([['e', '📚'], ['c', [899, 1299, 2499], {'hl': {0: 'ok', 1: 'ok', 2: 'ok'}}]], 'Arrays', 'Ordered lists with powerful methods.', 'map, filter and reduce replace most loops.'),
    panel([['e', '🧪'], ['t', 'prices.every(sorted)', {'b': 1}]], 'Check them', 'Element texts become arrays you can verify.', 'Parse once, then every, some and filter answer the test questions.')],
    'remember': 'Copy before you change, and pass numbers a compare function when sorting.'}

REAL = [
    ['🛍️', 'A shopping cart', 'The cart total is a reduce over the items: price times quantity, summed, for items still in stock.'],
    ['📊', 'A test dashboard', 'Results are grouped by suite with Object.groupBy, and each suite card shows its pass and fail counts.'],
    ['⚙️', 'Tool configuration', 'playwright.config.js spreads shared settings into each project and overrides only the browser and viewport.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers objects, destructuring, copies, arrays, the array methods and grouping data for reports.',
        'यह अध्याय objects, destructuring, copies, arrays, array methods और reports के लिए data grouping सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ objects, destructuring, copies, arrays, array methods ಮತ್ತು reports ಗಾಗಿ data grouping ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ objects, destructuring, copies, arrays, array methods ଓ reports ପାଇଁ data grouping ଶିଖାଏ।',
        'يتناول هذا الفصل الكائنات والتفكيك والنسخ والمصفوفات ودوالها وتجميع البيانات للتقارير.',
        'Dieses Kapitel behandelt Objekte, Destrukturierung, Kopien, Arrays, Array-Methoden und das Gruppieren von Daten für Berichte.'),
    say('objects', 'Objects', 'Objects group values under keys. Use dots for normal keys and brackets for keys in variables. entries and fromEntries let you transform an object.',
        'Objects values को keys के नीचे रखते हैं। Normal keys के लिए dot और variables वाली keys के लिए brackets इस्तेमाल करें।',
        'Objects values ಅನ್ನು keys ಅಡಿಯಲ್ಲಿ ಗುಂಪು ಮಾಡುತ್ತವೆ. ಸಾಮಾನ್ಯ keys ಗೆ dot, variable keys ಗೆ brackets ಬಳಸಿ.',
        'Objects values କୁ keys ତଳେ ରଖନ୍ତି। ସାଧାରଣ keys ପାଇଁ dot ଏବଂ variable keys ପାଇଁ brackets ବ୍ୟବହାର କରନ୍ତୁ।',
        'تجمع الكائنات القيم تحت مفاتيح. استخدم النقطة للمفاتيح العادية والأقواس للمفاتيح المخزنة في متغيرات.',
        'Objekte bündeln Werte unter Schlüsseln. Punkt für normale Schlüssel, eckige Klammern für Schlüssel in Variablen.'),
    say('destructuring', 'Destructuring', 'Destructuring pulls values out into variables with renaming, defaults and rest. Playwright fixtures arrive this way.',
        'Destructuring values को renaming, defaults और rest के साथ variables में निकालता है। Playwright fixtures ऐसे ही आते हैं।',
        'Destructuring values ಅನ್ನು renaming, defaults ಮತ್ತು rest ಜೊತೆ variables ಗೆ ತೆಗೆಯುತ್ತದೆ. Playwright fixtures ಹೀಗೆ ಬರುತ್ತವೆ.',
        'Destructuring values କୁ renaming, defaults ଓ rest ସହ variables ରେ ବାହାର କରେ। Playwright fixtures ଏହିପରି ଆସେ।',
        'يستخرج التفكيك القيم إلى متغيرات مع إعادة التسمية والقيم الافتراضية والباقي. هكذا تصل fixtures في Playwright.',
        'Destrukturierung holt Werte mit Umbenennen, Standardwerten und Rest in Variablen. So kommen Playwright-Fixtures an.'),
    say('spread', 'Spread and copies', 'Spread copies only the outer level, so nested objects stay shared. Use structuredClone when you need a full copy.',
        'Spread सिर्फ बाहरी level copy करता है, nested objects shared रहते हैं। पूरी copy के लिए structuredClone इस्तेमाल करें।',
        'Spread ಹೊರಗಿನ level ಮಾತ್ರ copy ಮಾಡುತ್ತದೆ, nested objects shared ಆಗಿರುತ್ತವೆ. ಸಂಪೂರ್ಣ copy ಗೆ structuredClone ಬಳಸಿ.',
        'Spread କେବଳ ବାହାର level copy କରେ, nested objects shared ରହେ। ପୂର୍ଣ୍ଣ copy ପାଇଁ structuredClone ବ୍ୟବହାର କରନ୍ତୁ।',
        'ينسخ الانتشار المستوى الخارجي فقط، فتبقى الكائنات المتداخلة مشتركة. استخدم structuredClone للنسخ الكامل.',
        'Spread kopiert nur die äußere Ebene, verschachtelte Objekte bleiben geteilt. Für eine vollständige Kopie nimm structuredClone.'),
    say('arrays', 'Arrays', 'Arrays are ordered lists starting at index zero. sort without a compare function sorts as text, and toSorted returns a copy.',
        'Arrays zero index से शुरू होने वाली ordered lists हैं। Compare function के बिना sort text की तरह sort करता है, और toSorted copy लौटाता है।',
        'Arrays zero index ನಿಂದ ಶುರುವಾಗುವ ordered lists. Compare function ಇಲ್ಲದೆ sort text ಆಗಿ sort ಮಾಡುತ್ತದೆ, toSorted copy ಹಿಂದಿರುಗಿಸುತ್ತದೆ.',
        'Arrays zero index ରୁ ଆରମ୍ଭ ହେଉଥିବା ordered lists। Compare function ବିନା sort text ଭାବେ sort କରେ, toSorted copy ଫେରାଏ।',
        'المصفوفات قوائم مرتبة تبدأ من الفهرس صفر. الترتيب بدون دالة مقارنة يرتب كنص، وtoSorted تعيد نسخة.',
        'Arrays sind geordnete Listen ab Index null. sort ohne Vergleichsfunktion sortiert als Text, toSorted gibt eine Kopie zurück.'),
    say('array-methods', 'Array methods', 'map transforms, filter keeps matches, reduce builds one value, find returns the first match, and some and every answer yes or no questions.',
        'map बदलता है, filter matches रखता है, reduce एक value बनाता है, find पहला match देता है, और some और every हाँ या ना बताते हैं।',
        'map ಬದಲಿಸುತ್ತದೆ, filter matches ಇಡುತ್ತದೆ, reduce ಒಂದು value ಕಟ್ಟುತ್ತದೆ, find ಮೊದಲ match ಕೊಡುತ್ತದೆ, some ಮತ್ತು every ಹೌದು ಅಥವಾ ಇಲ್ಲ ಹೇಳುತ್ತವೆ.',
        'map ବଦଳାଏ, filter matches ରଖେ, reduce ଗୋଟିଏ value ତିଆରି କରେ, find ପ୍ରଥମ match ଦିଏ, some ଓ every ହଁ ବା ନା କହନ୍ତି।',
        'map تحول، وfilter تحتفظ بالمطابقات، وreduce تبني قيمة واحدة، وfind تعيد أول تطابق، وsome وevery تجيبان بنعم أو لا.',
        'map wandelt um, filter behält Treffer, reduce baut einen Wert, find liefert den ersten Treffer, some und every beantworten Ja-Nein-Fragen.'),
    say('grouping', 'Grouping', 'Object groupBy groups items by a key, reduce counts them, and a Set removes duplicates.',
        'Object.groupBy items को key से group करता है, reduce गिनता है, और Set duplicates हटाता है।',
        'Object.groupBy items ಅನ್ನು key ಮೂಲಕ group ಮಾಡುತ್ತದೆ, reduce ಎಣಿಸುತ್ತದೆ, Set duplicates ತೆಗೆಯುತ್ತದೆ.',
        'Object.groupBy items କୁ key ଅନୁସାରେ group କରେ, reduce ଗଣେ, ଏବଂ Set duplicates ହଟାଏ।',
        'يجمع Object.groupBy العناصر حسب مفتاح، وreduce تعدها، وSet تزيل التكرار.',
        'Object.groupBy gruppiert nach einem Schlüssel, reduce zählt, und ein Set entfernt Duplikate.'),
    say('scenario', 'Scenario', 'Card texts from a sorted listing are parsed into numbers, then checked for order and duplicates, with unit tests for the helper.',
        'Sorted listing के card texts को numbers में parse करके order और duplicates जाँचे जाते हैं, और helper के unit tests भी हैं।',
        'Sorted listing ನ card texts ಅನ್ನು numbers ಆಗಿ parse ಮಾಡಿ order ಮತ್ತು duplicates ಪರಿಶೀಲಿಸಲಾಗುತ್ತದೆ.',
        'Sorted listing ର card texts କୁ numbers ରେ parse କରି order ଓ duplicates ଯାଞ୍ଚ ହୁଏ।',
        'تُحلل نصوص البطاقات من قائمة مرتبة إلى أرقام ثم تُفحص من حيث الترتيب والتكرار، مع اختبارات وحدة للمساعد.',
        'Kartentexte einer sortierten Liste werden in Zahlen zerlegt und auf Reihenfolge und Duplikate geprüft, mit Unit-Tests für den Helfer.'),
    say('practice', 'Hands-on', 'Practise array and object methods, from plucking a field to a deep comparison.',
        'Array और object methods का अभ्यास करें, एक field निकालने से लेकर deep comparison तक।',
        'Array ಮತ್ತು object methods ಅಭ್ಯಾಸ ಮಾಡಿ, ಒಂದು field ತೆಗೆಯುವುದರಿಂದ deep comparison ವರೆಗೆ.',
        'Array ଓ object methods ଅଭ୍ୟାସ କରନ୍ତୁ, ଗୋଟିଏ field ବାହାର କରିବାଠାରୁ deep comparison ପର୍ଯ୍ୟନ୍ତ।',
        'تدرب على دوال المصفوفات والكائنات، من استخراج حقل إلى المقارنة العميقة.',
        'Übe Array- und Objektmethoden, vom Herausziehen eines Feldes bis zum tiefen Vergleich.'),
]

QUIZ = [
    quiz('e', 'Which method returns a new array with every item transformed?', ['map', 'filter', 'forEach', 'find'], 0, 'Same length, new values.', '<code>map</code> returns a new array of the same length.'),
    quiz('e', 'What does [10, 20, 30].at(-1) return?', ['30', '10', 'undefined', '-1'], 0, 'Negative counts from the end.', '<code>at(-1)</code> is the last item.'),
    quiz('e', 'How do you read a key called list-price?', ['product["list-price"]', 'product.list-price', 'product.listPrice', 'product->list-price'], 0, 'The dash is a minus sign in code.', 'Keys with dashes or spaces need bracket notation.'),
    quiz('m', 'What does this print?', ['[ 1, 10, 100, 9 ]', '[ 1, 9, 10, 100 ]', '[ 100, 10, 9, 1 ]', 'An error'], 0, 'Default sort compares text.', 'As text, "10" and "100" come before "9".', code='console.log([10, 9, 100, 1].sort());'),
    quiz('m', 'What does this print?', ['99', '1', 'undefined', 'An error'], 0, 'Is the nested array copied?', 'Spread is shallow, so <code>items</code> is shared.', code='const a = { items: [{ qty: 1 }] };\nconst b = { ...a };\nb.items[0].qty = 99;\nconsole.log(a.items[0].qty);'),
    quiz('m', 'Which method stops at the first item that matches and returns that item?', ['find', 'filter', 'some', 'map'], 0, 'filter returns all matches.', '<code>find</code> returns the first match, or undefined.'),
    quiz('h', 'What are timeout and maxRetries?', ['5000 and 3', 'undefined and 3', '5000 and undefined', 'undefined and undefined'], 0, 'Defaults apply to missing keys.', '<code>timeout</code> is missing so it takes 5000. <code>retries</code> is 3 and is renamed.', code='const { timeout = 5000, retries: maxRetries = 1 } = { retries: 3 };'),
    quiz('h', 'Which matcher passes when an array contains an object with name "Keyboard", whatever its other keys and the other items?', ['expect(list).toEqual(expect.arrayContaining([expect.objectContaining({ name: "Keyboard" })]))', 'expect(list).toEqual([{ name: "Keyboard" }])', 'expect(list).toBe({ name: "Keyboard" })', 'expect(list).toContain("Keyboard")'], 0, 'Combine two asymmetric matchers.',
         'arrayContaining allows other items and objectContaining allows other keys.'),
    quiz('h', 'What does reduce return here?', ['{ passed: 2, failed: 1 }', '3', '[2, 1]', 'undefined'], 0, 'The start value is an object.', 'The accumulator starts as <code>{}</code> and counts each status.', code='["passed", "failed", "passed"].reduce((acc, s) => {\n  acc[s] = (acc[s] ?? 0) + 1;\n  return acc;\n}, {});'),
    quiz('x', 'Which ES2023 method returns a sorted copy and leaves the original unchanged?', ['toSorted', 'sort', 'sorted', 'Array.sort'], 0, 'The "to" methods copy.', '<code>toSorted</code>, <code>toReversed</code>, <code>toSpliced</code> and <code>with</code> never change the original.'),
    quiz('x', 'What does [1, 2, 3].some(x => x > 1) do after checking 2?', ['Stops and returns true', 'Checks 3 and returns true', 'Returns [2, 3]', 'Returns 2'], 0, 'One match is enough.', '<code>some</code> stops at the first match, <code>every</code> stops at the first failure.'),
    quiz('x', 'Why do two tests that pass alone fail together when they share a const testOrder object?', ['One test changes the shared object and the other sees the change', 'const objects cannot be shared', 'Test runners reset const values', 'Objects are copied between tests'], 0, 'const does not freeze.', 'Both tests use the same object. Build a fresh copy per test.'),
]

CALC = [
    calc('e', 'What does [3, 8, 1].map(n => n * 2) give? Write it like [a, b, c].', '[6, 16, 2]', 'Double each.', ['3 × 2 = 6, 8 × 2 = 16, 1 × 2 = 2'], alt=['[6,16,2]', '6, 16, 2', '6,16,2']),
    calc('e', 'What is the length of the array after these lines?', '4', 'Track each change.', ['Start 2, push makes 3, unshift makes 4, pop makes 3, push makes 4.'], code='const a = [1, 2];\na.push(3);\na.unshift(0);\na.pop();\na.push(9);'),
    calc('m', 'What does this reduce return?', '2695', 'Only items in stock count, price times quantity.', ['In stock: the 899 item and the 299 item.', '<span class="eq">899 × 2 = 1798</span>', '<span class="eq">299 × 3 = 897</span>', '<span class="eq">1798 + 897 = 2695</span>'],
         code='const cart = [\n  { price: 899, qty: 2, inStock: true },\n  { price: 2499, qty: 1, inStock: false },\n  { price: 299, qty: 3, inStock: true },\n  { price: 3999, qty: 1, inStock: false },\n];\ncart.filter(i => i.inStock).reduce((s, i) => s + i.price * i.qty, 0);'),
    calc('m', 'How many unique values are in [2, 3, 2, 5, 3, 2]?', '3', 'A Set keeps one of each.', ['The unique values are 2, 3 and 5.']),
    calc('h', 'What does [5, 1, 4].findIndex(x => x > 4) return?', '0', 'Is any item greater than 4, and where is the first?', ['5 > 4 is true at index 0, so the search stops there.']),
    calc('h', 'prices = [899, 1299, 2499, 2199]. What does prices.findIndex((p, i) => i > 0 && p < prices[i - 1]) return?', '3', 'Find where a price is lower than the one before.', ['Index 1: 1299 is not lower than 899.', 'Index 2: 2499 is not lower than 1299.', 'Index 3: 2199 is lower than 2499. The answer is 3.']),
    calc('x', 'What does [[1, 2], [3, [4, 5]]].flat().length give?', '4', 'flat() goes one level deep by default.', ['One level: [1, 2, 3, [4, 5]].', 'That has 4 items.']),
    calc('x', 'What is Object.keys(Object.groupBy([1, 2, 3, 4, 5, 6], n => n % 3)).length?', '3', 'n % 3 can be 0, 1 or 2.', ['Groups: 1 and 4 under "1", 2 and 5 under "2", 3 and 6 under "0".', 'Three keys.']),
]

EX = [
    ex('pluck', 'e', 'Pluck one field', '<p>Write <code>pluck(list, key)</code> that returns an array with the value of <code>key</code> from every object.</p>',
       'function pluck(list, key) {\n  \n}\n',
       [('pluck([{ id: 1 }, { id: 2 }], "id")', [1, 2]), ('pluck([{ name: "a" }, {}], "name")', ['a', None]), ('pluck([], "x")', [])],
       'function pluck(list, key) {\n  return list.map(item => item[key] ?? null);\n}', hint='<code>map</code> with bracket notation.', why='Brackets read a key held in a variable. <code>?? null</code> keeps missing values visible in JSON.'),
    ex('sorted', 'm', 'Is it sorted', '<p>Write <code>isSorted(list, order = "asc")</code> that returns true when the numbers are in ascending (or <code>"desc"</code>) order. Equal neighbours are allowed. An empty list is sorted.</p>',
       'function isSorted(list, order = "asc") {\n  \n}\n',
       [('isSorted([1, 2, 2, 5])', True), ('isSorted([3, 1])', False), ('isSorted([9, 4, 4, 1], "desc")', True), ('isSorted([1, 2], "desc")', False), ('isSorted([])', True)],
       'function isSorted(list, order = "asc") {\n  return list.every((x, i) => i === 0 || (order === "asc" ? list[i - 1] <= x : list[i - 1] >= x));\n}',
       hint='<code>every</code> gives you the index as its second argument, so you can look at <code>list[i - 1]</code>.', why='Skipping index 0 and comparing each item with the one before covers every pair exactly once.'),
    ex('count-by', 'h', 'Count by a key', '<p>Write <code>countBy(list, key)</code> that returns an object counting how many items have each value of <code>key</code>, such as <code>{ passed: 3, failed: 1 }</code>.</p>',
       'function countBy(list, key) {\n  \n}\n',
       [('countBy([{ s: "p" }, { s: "f" }, { s: "p" }], "s")', {'p': 2, 'f': 1}), ('countBy([], "s")', {}), ('countBy([{ b: "x" }, { b: "x" }], "b")', {'x': 2})],
       'function countBy(list, key) {\n  return list.reduce((acc, item) => {\n    acc[item[key]] = (acc[item[key]] ?? 0) + 1;\n    return acc;\n  }, {});\n}',
       hint='<code>reduce</code> with <code>{}</code> as the start value.', why='The accumulator object grows one key at a time. <code>?? 0</code> handles the first time a value is seen.'),
    ex('deep-equal', 'x', 'Deep equality', '<p>Write <code>deepEqual(a, b)</code> the way <code>toEqual</code> works for plain data: primitives with <code>Object.is</code>, arrays by length and items in order, plain objects by the same keys with deeply equal values.</p>',
       'function deepEqual(a, b) {\n  return a === b;\n}\n',
       [('deepEqual({ a: [1, { b: 2 }] }, { a: [1, { b: 2 }] })', True), ('deepEqual([1, 2], [2, 1])', False), ('deepEqual({ a: 1 }, { a: 1, b: 2 })', False),
        ('deepEqual(NaN, NaN)', True), ('deepEqual({ a: undefined }, { b: undefined })', False), ('deepEqual([], {})', False), ('deepEqual(null, {})', False)],
       'function deepEqual(a, b) {\n  if (Object.is(a, b)) return true;\n  if (typeof a !== "object" || typeof b !== "object" || a === null || b === null) return false;\n  if (Array.isArray(a) !== Array.isArray(b)) return false;\n  const ka = Object.keys(a), kb = Object.keys(b);\n  if (ka.length !== kb.length) return false;\n  return ka.every(k => Object.hasOwn(b, k) && deepEqual(a[k], b[k]));\n}',
       hint='Handle primitives first, then make sure both are objects of the same kind, then compare keys and recurse.',
       why='Arrays are objects whose keys are indexes, so the same key comparison works for both once you check they are the same kind.'),
]

T = {
    'slug': 'js-objects-arrays', 'title': 'Objects and Arrays', 'short': 'Objects and arrays', 'emoji': '📦', 'module': MODULE, 'minutes': 20,
    'lead': 'Objects and their tools, destructuring, spread with shallow and deep copies, arrays, sorting without surprises, map, filter, reduce and friends, and grouping data for reports.',
    'desc': 'Objects, destructuring, spread, structuredClone, arrays, sort, toSorted, map, filter, reduce, find, some, every, Object.groupBy and array matchers.',
    'summary': 'Object literals, keys, entries and freeze, destructuring with defaults and renames, spread and the shallow copy trap, structuredClone, array basics, sorting with compare functions and the ES2023 copying methods, map, filter, reduce, find, some, every and flatMap, Object.groupBy and Sets, and checking a sorted product listing with Vitest matchers.',
    'keywords': ['object', 'array', 'destructuring', 'spread', 'structuredClone', 'deep copy', 'map', 'filter', 'reduce', 'find', 'some', 'every', 'sort', 'toSorted', 'groupBy', 'Set', 'toEqual', 'arrayContaining'],
    'qa_intro': 'UI tests read lists of element texts and API tests read nested JSON. This chapter is the toolkit for turning both into clear checks.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
