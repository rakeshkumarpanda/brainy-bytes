# Chapter 2: variables, the seven primitive types, numbers, coercion, equality and every operator.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🌱', 'Foundations', 'js-foundations', 'From your first program to functions and closures. Developers and testers both start here.')

CODES = {
    'let-const': run('''
const baseUrl = "https://shop.example";   // never reassigned, so const
let attempts = 0;                          // changes, so let
attempts = attempts + 1;
attempts++;
console.log(baseUrl, attempts);

const user = { name: "Asha" };
user.name = "Ravi";        // allowed: the object changes, the binding does not
console.log(user);
user = {};                 // not allowed: const means this name always points at the same thing
''', 'let, const and what const really protects', expect='throw'),
    'var-scope': run('''
for (var i = 0; i < 3; i++) {}
console.log("var i after the loop:", i);    // var leaks out of the block

for (let j = 0; j < 3; j++) {}
console.log(typeof j);                        // let stays inside the block
''', 'var leaks out of blocks, let does not', file='var.cjs'),
    'typeof': run('''
const values = ["hello", 42, 3.14, 10n, true, undefined, null, Symbol("id"), { a: 1 }, [1, 2], function f() {}];
for (const v of values) {
  console.log(String(typeof v).padEnd(10), Array.isArray(v) ? "(an array)" : "");
}
''', 'typeof for every kind of value', replace=[(r' +\n', '\n')]),
    'copy': run('''
let a = 5;
let b = a;       // the number is copied
b = 10;
console.log(a, b);

const cart1 = { items: 1 };
const cart2 = cart1;   // both names point at ONE object
cart2.items = 99;
console.log(cart1.items, cart2.items);

const cart3 = { ...cart1 };  // a shallow copy is a second object
cart3.items = 0;
console.log(cart1.items, cart3.items);
''', 'Primitives are copied, objects are shared'),
    'numbers': run('''
console.log(0.1 + 0.2);
console.log(0.1 + 0.2 === 0.3);
console.log(Math.abs(0.1 + 0.2 - 0.3) < Number.EPSILON);
console.log((0.1 + 0.2).toFixed(2));

console.log(7 / 2, Math.floor(7 / 2), 7 % 2, 2 ** 10);
console.log(1 / 0, -1 / 0, 0 / 0);
console.log(Number.isNaN(NaN), NaN === NaN);
console.log(Number.MAX_SAFE_INTEGER);
console.log(9007199254740993);             // too big, silently rounded
console.log(9007199254740993n + 1n);       // BigInt keeps every digit
''', 'Numbers, NaN, Infinity and BigInt'),
    'money': run('''
// Work with money in the smallest unit (paise or cents) to avoid floating point errors
const pricePaise = 129950;      // ₹1299.50
const qty = 3;
const totalPaise = pricePaise * qty;
console.log(totalPaise / 100);

const fmt = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
console.log(fmt.format(totalPaise / 100));
''', 'Money without rounding errors'),
    'parse': run('''
console.log(Number("42"), Number(""), Number("42px"), Number(" 7 "));
console.log(parseInt("42px"), parseFloat("3.5kg"), parseInt("0x1F"), parseInt("101", 2));
console.log(String(42), (42).toString(2), `${42}`);
console.log(Boolean(""), Boolean("0"), Boolean(0), Boolean([]));
''', 'Converting on purpose'),
    'coercion': run('''
console.log("5" + 3);        // + with a string joins text
console.log("5" - 3);        // - only works on numbers, so "5" becomes 5
console.log("5" * "2");
console.log(true + 1);
console.log([] + []);
console.log([] + {});
console.log(null + 1, undefined + 1);
console.log("10" > "9", 10 > "9");
''', 'Conversions JavaScript does by itself'),
    'falsy': run('''
const values = [false, 0, -0, 0n, "", null, undefined, NaN, "0", "false", [], {}];
const labels = ["false", "0", "-0", "0n", '""', "null", "undefined", "NaN", '"0"', '"false"', "[]", "{}"];
values.forEach((v, i) => {
  console.log(labels[i].padEnd(10), v ? "truthy" : "falsy");
});
''', 'The eight falsy values', replace=[(r' +\n', '\n')]),
    'equality': run('''
console.log(5 == "5", 5 === "5");
console.log(0 == false, 0 === false);
console.log(null == undefined, null === undefined);
console.log(NaN === NaN, Object.is(NaN, NaN));
console.log(0 === -0, Object.is(0, -0));

const a = { id: 1 }, b = { id: 1 }, c = a;
console.log(a === b, a === c);
console.log(JSON.stringify(a) === JSON.stringify(b));
''', '==, === and Object.is'),
    'jest-eq': test({
        'package.json': pkg('eq', None, {'test': 'jest'}),
        'cart.test.js': '''
test("toBe compares with Object.is, so two equal looking objects fail", () => {
  expect({ id: 1 }).toBe({ id: 1 });
});

test("toEqual compares the contents", () => {
  expect({ id: 1, tags: ["new"] }).toEqual({ id: 1, tags: ["new"] });
});

test("toBeCloseTo is the right check for decimals", () => {
  expect(0.1 + 0.2).toBeCloseTo(0.3);
});
''',
    }, 'npx jest --verbose', 'The same idea inside a test runner', expect='fail',
        replace=[(r'Time:\s+[\d.]+ s.*', 'Time:        0.4 s'), (r'\(\d+ ms\)', '')]),
    'operators': run('''
let score = 10;
score += 5;      // 15
score *= 2;      // 30
score -= 4;      // 26
score %= 7;      // 5
console.log(score);

const age = 20;
console.log(age >= 18 ? "adult" : "minor");
console.log(age > 18 && age < 60, age < 18 || age > 60, !true);

console.log("" || "default", 0 || 10, "set" && "both true");
console.log(JSON.stringify("" ?? "default"), 0 ?? 10, null ?? "fallback");
''', 'Arithmetic, comparison, logic and ??'),
    'optional': run('''
const response = {
  user: { name: "Asha", address: null, orders: [{ id: 7, total: 1299 }] },
};

console.log(response.user?.address?.city);           // undefined, no crash
console.log(response.user?.address?.city ?? "Unknown");
console.log(response.user.orders?.[0]?.total);
console.log(response.user.orders?.[5]?.total ?? 0);
console.log(response.user.greet?.());                // call it only if it exists

const settings = { retries: 0, timeout: null };
settings.retries ||= 3;     // 0 is falsy, so it becomes 3
settings.timeout ??= 5000;  // only null or undefined is replaced
console.log(settings);
''', 'Optional chaining and logical assignment'),
    'scenario': run('''
// An API returned product data in an awkward shape. Normalise it before checking it.
const apiProducts = [
  { sku: "A1", price: "₹1,299.50", stock: "12", discount: null },
  { sku: "B2", price: "₹499", stock: "0", discount: { percent: 10 } },
  { sku: "C3", price: "", stock: undefined },
];

function toNumber(text) {
  const clean = String(text ?? "").replace(/[^0-9.]/g, "");
  return clean === "" ? null : Number(clean);
}

const products = apiProducts.map(p => ({
  sku: p.sku,
  price: toNumber(p.price),
  inStock: Number(p.stock ?? 0) > 0,
  discount: p.discount?.percent ?? 0,
}));
console.table(products);

const problems = products.filter(p => p.price === null || Number.isNaN(p.price));
console.log("Products with a missing price:", problems.map(p => p.sku));
''', 'Normalise messy test data'),
}

PARTS = [
    part('variables', '📦', 'Variables with let and const', '''
<h3>Labels on the jars</h3>
<p>In the pantry of a house in Alleppey there are jars with labels. One says &ldquo;rice&rdquo;, another one &ldquo;sugar&rdquo;. When the rice is used up, the grandmother fills the jar again and the label stays. On one jar the label is not made of paper. It is engraved in the glass: &ldquo;cardamom, from Mother&rdquo;. Nobody will ever put anything else in there.</p>
<p>A <b>variable</b> is a label for a value. You write the name, and from then on the name stands for what is behind it. JavaScript has two words with which you make one. <code>const</code> is the engraved label. <code>let</code> is the one made of paper.</p>
<div class="vs"><div><b>const</b>The name always points at the same value. Use it by default, for URLs, selectors, test data and almost everything else.</div><div><b>let</b>The name can be pointed at a new value later. Use it for counters, totals and values that really change.</div></div>
<p>It may surprise you that the engraved label is supposed to be the normal case. But think of somebody who has to read your program in a year. If they see <code>const</code>, they can stop worrying: this name means the same from the first line to the last. If they see <code>let</code>, they know they have to watch out. So begin with <code>const</code> every time. If the program complains later because you want to change the name, make it a <code>let</code>. Then the change is a decision and not an accident.</p>
[[let-const]]
<p><code>baseUrl</code> never changes, so it is <code>const</code>. <code>attempts</code> counts, so it is <code>let</code>, and after two increases it says 2. Then it gets interesting. <code>user</code> is a <code>const</code>, and still the line <code>user.name = "Ravi"</code> works. After that <code>user = {}</code> stops the program with &ldquo;Assignment to constant variable&rdquo;.</p>
<p>The jar explains it. Engraved is the label on this one jar. You may open the jar and put other things into it. What you may not do is take the label off and stick it on a different jar.</p>
<div class="exam"><code>const</code> does not freeze an object. It only stops the name from being reassigned. Use <code>Object.freeze(obj)</code> when the contents must not change either.</div>
<p class="key">Use const for every name and let only when the name must point to a new value later. const protects the label and not the contents behind it.</p>
<h3>The old word</h3>
<p>Until 2015 there was only <code>var</code>. You will find it in old code everywhere. It has one unpleasant habit: it does not respect the curly brackets.</p>
[[var-scope]]
<p>After the first loop <code>i</code> is still there, with the value 3, although it was only needed inside. After the second loop <code>j</code> is gone. Imagine a painter who leaves his ladder in your living room after work. It does no harm until somebody walks through the dark and falls over it. In long programs people fall over such leftovers. So: read <code>var</code>, but do not write it.</p>
<div class="tip">Names are case sensitive and use camelCase: <code>totalPrice</code>, <code>isLoggedIn</code>, <code>maxRetries</code>. Constants that never change across the whole project are often written as <code>MAX_RETRIES</code>.</div>
<div class="qa-box">Keep test configuration in <code>const</code> values at the top of a file or in a config module: <code>const BASE_URL = process.env.BASE_URL ?? "http://localhost:3000"</code>. Changing environments then means changing one line.</div>
''', qa=True, kw=['let', 'const', 'var', 'variable', 'reassign', 'Object.freeze', 'camelCase', 'block scope']),
    part('types', '🧬', 'The types of value', '''
<h3>What you may do with a thing depends on what it is</h3>
<p>You can pour milk. You can fold a letter. If somebody asks you to fold the milk, you will look at them in surprise. Before you do something with a thing, you know what kind of thing it is.</p>
<p>In a program every value has such a kind, called its <b>type</b>. Numbers can be multiplied. Texts can be joined. There are eight types altogether. Seven of them are simple values, called <b>primitives</b>. Everything else, from a shopping cart to a date, is an <b>object</b>.</p>
<div class="tw"><table class="jt"><tr><th>Type</th><th>Examples</th><th>typeof</th></tr>
<tr><td>string</td><td><code>"Asha"</code>, <code>'ok'</code>, <code>`Hi ${name}`</code></td><td>"string"</td></tr>
<tr><td>number</td><td><code>42</code>, <code>3.14</code>, <code>NaN</code>, <code>Infinity</code></td><td>"number"</td></tr>
<tr><td>bigint</td><td><code>9007199254740993n</code></td><td>"bigint"</td></tr>
<tr><td>boolean</td><td><code>true</code>, <code>false</code></td><td>"boolean"</td></tr>
<tr><td>undefined</td><td>a variable with no value yet, a missing property</td><td>"undefined"</td></tr>
<tr><td>null</td><td>an empty value put there on purpose</td><td>"object" (a famous old bug)</td></tr>
<tr><td>symbol</td><td><code>Symbol("id")</code>, a unique key</td><td>"symbol"</td></tr>
<tr><td>object</td><td><code>{}</code>, <code>[]</code>, functions, dates, maps</td><td>"object" or "function"</td></tr>
</table></div>
<p>Three of these rows are worth a closer look. <code>boolean</code> knows only two values, true and false, like a light switch. <code>undefined</code> and <code>null</code> both mean &ldquo;nothing&rdquo;, but not the same nothing. If a form has a field that nobody has filled in, that is <code>undefined</code>. If somebody has written &ldquo;no telephone&rdquo; in it, that is <code>null</code>. The first one happened, the second one was meant.</p>
<p>With <code>typeof</code> you ask a value about its type.</p>
[[typeof]]
<p>The output goes through eleven values. Text, two numbers, a very large whole number with an <code>n</code> at the end, true, undefined. Everything is as expected. Then comes <code>null</code>, and the answer is <code>object</code>. That is a mistake from the year 1995. It was never repaired, because too many old pages rely on it. And a list also answers <code>object</code>, so in the last column the program asks separately whether it is an array.</p>
<div class="warn"><code>typeof null</code> is <code>"object"</code> and <code>typeof []</code> is <code>"object"</code> too. Check for null with <code>value === null</code> and for arrays with <code>Array.isArray(value)</code>.</div>
<p class="key">Every value has one of eight types. Seven are simple values that are copied, and everything else is an object that is shared.</p>
<h3>A photocopy or a key</h3>
<p>A neighbour wants the recipe for your plum cake. You make a photocopy. If she writes &ldquo;less sugar&rdquo; on it, your own recipe stays as it is. Another neighbour is supposed to water your flowers. She gets a second key. If she moves the sofa, you will find it in the wrong place when you come home, because there is only one flat.</p>
<p>Simple values are photocopied. Objects are given away as a key.</p>
<div class="viz" data-viz="lanes" data-k="copy"></div>
<p>In the first three steps you see two numbers, each with its own value. From step 4 on a second column fills up, the objects in memory. <code>cart1</code> holds only an arrow to it. When <code>cart2 = cart1</code> runs, no second cart appears, only a second arrow.</p>
[[copy]]
<p>The output says the same in numbers. <code>5 10</code>: the copy of the number has changed, the original has not. <code>99 99</code>: both names lead to the same cart. The last line shows the way out. The three dots in <code>{ ...cart1 }</code> make a new object and copy the entries into it. Now <code>cart3</code> can be changed without touching <code>cart1</code>, so 99 and 0.</p>
<div class="qa-box">This explains a common test bug. A shared object used as test data is changed by one test and the next test sees the change. Build fresh data in a <code>beforeEach</code> hook or copy it with <code>structuredClone(data)</code>.</div>
<p>This one difference is behind more puzzling errors than anything else in this chapter. If a value changes and nobody seems to have changed it, look for the second key.</p>
''', qa=['Jest', 'Playwright'], kw=['primitive', 'string', 'number', 'bigint', 'boolean', 'undefined', 'null', 'symbol', 'object', 'typeof', 'reference', 'copy by value', 'shared object']),
    part('numbers', '🔢', 'Numbers, NaN and BigInt', '''
<h3>A third of a cake</h3>
<p>Divide a cake among three people and write down the share as a decimal number. 0.33. No, 0.333. No matter how many threes you write, a crumb is always missing. With three pieces it cannot be written exactly in our decimal system. As a fraction, one third, it is very easy.</p>
<p>A computer counts with twos instead of tens. For it the number 0.1 is such a case. In its system it goes on without end, and at some point the computer has to stop writing. So it stores a number that is extremely close to 0.1, but not quite the same.</p>
[[numbers]]
<p>0.1 + 0.2 gives <code>0.30000000000000004</code>. The second line asks whether that is equal to 0.3 and gets <code>false</code>. This is not a mistake of JavaScript. Python, Java and your spreadsheet store numbers in the same way, though some of them hide it when they print.</p>
<p>The third line shows how you compare properly: is the difference tiny. <code>Number.EPSILON</code> is a very small number that serves as a limit. The fourth line rounds to two places and gets a text, <code>0.30</code>.</p>
<p>After that come a few useful operations. <code>7 / 2</code> is 3.5, <code>Math.floor</code> rounds down to 3, <code>7 % 2</code> is the <b>remainder</b>, 1, and <code>2 ** 10</code> is two to the power of ten, 1024. Dividing by zero gives no error but <code>Infinity</code>, and zero divided by zero gives <code>NaN</code>. That stands for &ldquo;not a number&rdquo;, and it is the answer of a calculation that has no answer.</p>
<p>The last lines show the upper limit. Up to about nine quadrillion every whole number is exact. The program writes 9007199254740993 and gets 9007199254740992 back, one less, without a word. With an <code>n</code> at the end the number becomes a <b>BigInt</b>, and that keeps every digit.</p>
<ul>
<li><code>0.1 + 0.2</code> is not exactly <code>0.3</code>. Compare decimals with a small tolerance, or round them first.</li>
<li><code>NaN</code> means "not a number", the result of a failed calculation. It is the only value not equal to itself, so test it with <code>Number.isNaN</code>.</li>
<li>Whole numbers are exact up to <code>Number.MAX_SAFE_INTEGER</code> (about 9 quadrillion). Larger IDs, such as some database keys, need <b>BigInt</b> or must stay strings.</li>
</ul>
<p class="key">Decimal numbers are stored with a tiny error, so compare them with a tolerance. Whole numbers are exact up to about nine quadrillion, and beyond that you need BigInt or text.</p>
<h3>Why the baker counts in paise</h3>
<p>A tiny error does not matter for the weather. With money it does, because errors add up and at the end of the year the auditor asks where the one rupee has gone. The way out is old and simple. You do not count in rupees with a point, but in paise. There are only whole numbers there, and they are exact.</p>
[[money]]
<p>₹1299.50 are 129950 paise. Three pieces are 389850 paise. Only at the very end, for the eye of the customer, do we divide by 100 and let <code>Intl.NumberFormat</code> write the comma and the currency sign: ₹3,898.50.</p>
<div class="rule">Store money in the smallest unit as a whole number and format it only for display. Never add up prices as decimals.</div>
<div class="qa-box">Checking a cart total such as <code>expect(total).toBe(0.3)</code> can fail for the wrong reason. Use <code>toBeCloseTo</code> in Jest or Vitest, or compare the formatted text the user sees, such as <code>"₹3,898.50"</code>.</div>
''', qa=['Jest', 'Vitest', 'Playwright'], kw=['floating point', '0.1 + 0.2', 'NaN', 'Infinity', 'Number.EPSILON', 'MAX_SAFE_INTEGER', 'BigInt', 'toFixed', 'Intl.NumberFormat', 'money', 'toBeCloseTo']),
    part('coercion', '🔄', 'Type conversion and coercion', '''
<h3>The helpful assistant who guesses</h3>
<p>In a hardware shop you ask for &ldquo;two times five&rdquo;. The assistant wonders for a moment. Do you mean ten screws or two packs of five. A careful one asks. An overeager one guesses, puts something on the counter and says nothing. Often he is right. When he is wrong, you notice it at home.</p>
<p>JavaScript is overeager. If the types do not match, it does not ask. It converts one value into the other type and carries on. This is called <b>coercion</b>. If you do the converting yourself, on purpose, it is called <b>conversion</b>. Let us begin with that.</p>
[[parse]]
<p><code>Number</code> is strict. <code>"42"</code> becomes 42, but <code>"42px"</code> becomes <code>NaN</code>, because it is not a number as a whole. <code>parseInt</code> is generous: it reads as far as it can and gives 42. Which one is better depends on what you want. If somebody types &ldquo;12 apples&rdquo; into a field for a price, you probably do not want to accept 12. Notice also the second value in the first line. An empty text becomes 0, and a forgotten field thus turns into a price of zero.</p>
<h3>What happens when you do not say anything</h3>
[[coercion]]
<p>The first two lines are the classic. <code>"5" + 3</code> gives <code>53</code>, and <code>"5" - 3</code> gives <code>2</code>. The plus sign has two jobs, adding and joining. As soon as a text is involved, it joins. The minus sign has only one job, so it turns the text into a number.</p>
<p>That is not a game. A field on a web page always delivers text. If a customer has 5 pieces in the cart and a program adds 3 with a plus sign, the customer suddenly orders 53. So convert the text to a number at the moment when it enters your program, and not somewhere later.</p>
<p>In the last line two texts are compared, <code>"10" &gt; "9"</code>. The answer is <code>false</code>, because texts are compared letter by letter, as in a phone book, and 1 comes before 9. With a number on one side the comparison is done with numbers and gives <code>true</code>.</p>
<p class="key">JavaScript converts values without asking when the types do not match. Plus joins as soon as a text is involved, so turn input into numbers yourself as soon as it arrives.</p>
<h3>Yes or no</h3>
<p>In an <code>if</code> every value has to answer with yes or no. Eight values mean no. They are called <b>falsy</b>. All others mean yes and are called <b>truthy</b>.</p>
[[falsy]]
<p>The first eight lines are the complete list: false, the three zeros, the empty text, null, undefined and NaN. They all have something of &ldquo;nothing&rdquo; about them. The last four are the traps. The text <code>"0"</code> is not empty, there is a character in it, so it counts as yes. The text <code>"false"</code> as well. And an empty list is still a list, just as an empty box is still a box.</p>
<div class="exam">Values read from an input field, a URL or an environment variable are always strings. <code>process.env.HEADLESS</code> set to <code>"false"</code> is truthy. Compare it with the text: <code>process.env.HEADLESS === "true"</code>.</div>
''', qa=True, qa_why='Every value read from the page with textContent, inputValue or getAttribute is a string.',
        kw=['coercion', 'type conversion', 'Number()', 'String()', 'Boolean()', 'parseInt', 'parseFloat', 'truthy', 'falsy', 'string concatenation', 'environment variable']),
    part('equality', '⚖️', 'Equality: ==, === and Object.is', '''
<h3>Is it the same umbrella</h3>
<p>Two people pull an umbrella out of the stand at the same time. &ldquo;That one is mine.&rdquo; The other says: &ldquo;I have the same one.&rdquo; Both are right, and the word &ldquo;same&rdquo; means two different things. It is the same model, and it is not the same umbrella.</p>
<p>JavaScript has three ways of asking for sameness, and they differ in how strict they are.</p>
<div class="viz" data-viz="coerce"></div>
<p>In the animation you can enter two values and watch what <code>==</code> does before it compares. It converts step by step until both sides have the same type. The strict version, <code>===</code>, does not do that. If the types are different, the answer is no, and the matter is settled.</p>
[[equality]]
<p>Go through it line by line. <code>5 == "5"</code> is true, because the text was converted. <code>5 === "5"</code> is false. <code>0 == false</code> is true, which is rather a lot of helpfulness. <code>null</code> and <code>undefined</code> are equal for the loose question and different for the strict one. In the fourth line the strict comparison says that <code>NaN</code> is not equal to itself. <code>Object.is</code> sees that differently.</p>
<p>And then come the umbrellas. <code>a</code> and <code>b</code> have the same contents, but they are two objects, so <code>false</code>. <code>c</code> is another name for <code>a</code>, so <code>true</code>. If you want to compare the contents, one simple way is to turn both into text and compare the texts.</p>
<ul>
<li><code>===</code> (strict equality) compares without converting. Use it everywhere.</li>
<li><code>==</code> (loose equality) converts first, which gives surprises such as <code>0 == ""</code>. The one useful case is <code>x == null</code>, which is true for both <code>null</code> and <code>undefined</code>.</li>
<li><code>Object.is</code> is like <code>===</code> except that <code>NaN</code> equals <code>NaN</code> and <code>0</code> differs from <code>-0</code>.</li>
<li>Objects and arrays are equal only when they are the <b>same object</b>. Two objects with the same contents are not <code>===</code>.</li>
</ul>
<p class="key">Compare with === because it does not convert anything. Two objects are equal only if they are one and the same object, even if their contents match.</p>
<h3>The same question in a test</h3>
<p>Whoever writes tests has to choose between the two meanings of &ldquo;same&rdquo; every day.</p>
[[jest-eq]]
<p>The first test fails on purpose. <code>toBe</code> asks: is it the same umbrella. The message is worth remembering: &ldquo;serializes to the same string&rdquo;. In plain words: they look exactly alike, and yet they are two. When you read this, you almost always wanted <code>toEqual</code>, which compares the contents. And the third test shows the right question for decimal numbers.</p>
<div class="qa-box">Choose the matcher by what you compare: <code>toBe</code> for numbers, strings and booleans, <code>toEqual</code> or <code>toStrictEqual</code> for objects and arrays, <code>toBeCloseTo</code> for decimals. Chai uses <code>equal</code> and <code>deep.equal</code>, and Playwright's <code>expect</code> has the same <code>toBe</code> and <code>toEqual</code>.</div>
''', qa=['Jest', 'Vitest', 'Chai', 'Playwright'], qa_why='Picking the wrong equality is the most common reason a correct assertion fails.',
        kw=['==', '===', 'strict equality', 'loose equality', 'Object.is', 'NaN', 'toBe', 'toEqual', 'toStrictEqual', 'deep equal', 'reference equality']),
    part('operators', '➕', 'Operators', '''
<h3>Tools with one letter</h3>
<p>An <b>operator</b> is a sign that makes a new value out of one or two values. You have known plus and minus since your first year at school. A few others are new, and some of them save you a lot of writing.</p>
[[operators]]
<p>The first block is one number that goes through several hands: 10 plus 5 is 15, times 2 is 30, minus 4 is 26, and the remainder of 26 divided by 7 is 5. <code>score += 5</code> is just a short way of writing <code>score = score + 5</code>.</p>
<p>Then comes a small question in one line: <code>age &gt;= 18 ? "adult" : "minor"</code>. Read it as: is the age at least 18, if so adult, otherwise minor. In the next line <code>&amp;&amp;</code> means &ldquo;and&rdquo;, <code>||</code> means &ldquo;or&rdquo;, and <code>!</code> turns the answer around.</p>
<div class="tw"><table class="jt"><tr><th>Group</th><th>Operators</th></tr>
<tr><td>Arithmetic</td><td><code>+ - * / % **</code>, and <code>++</code> and <code>--</code> to add or take away one</td></tr>
<tr><td>Assignment</td><td><code>= += -= *= /= %= **=</code></td></tr>
<tr><td>Comparison</td><td><code>=== !== &lt; &gt; &lt;= &gt;=</code></td></tr>
<tr><td>Logical</td><td><code>&amp;&amp;</code> (and), <code>||</code> (or), <code>!</code> (not). They return one of their values, not just true or false.</td></tr>
<tr><td>Nullish</td><td><code>??</code> uses the right side only when the left is <code>null</code> or <code>undefined</code></td></tr>
<tr><td>Optional chaining</td><td><code>?.</code> stops and gives <code>undefined</code> instead of crashing on a missing value</td></tr>
<tr><td>Logical assignment</td><td><code>||= &amp;&amp;= ??=</code> assign only when needed</td></tr>
<tr><td>Conditional</td><td><code>condition ? a : b</code></td></tr>
</table></div>
<h3>The empty glass and the missing glass</h3>
<p>You ask your guests: &ldquo;Would you like some water?&rdquo; One has no glass in front of him. You bring one. Another has a glass and has drunk it empty on purpose, because she does not want any more. If you fill it anyway, you have not looked closely.</p>
<p>This is the difference between <code>??</code> and <code>||</code>. Both give a replacement. <code>||</code> replaces everything that counts as no, including the 0 and the empty text. <code>??</code> replaces only what is really missing, namely <code>null</code> and <code>undefined</code>.</p>
<p>If a user sets the number of retries to 0, they mean zero. With <code>||</code> you turn it into 3 and ignore their wish. In the example below you see exactly that.</p>
[[optional]]
<p>The first half shows <code>?.</code>, called <b>optional chaining</b>. The address of the user is <code>null</code>. Without the question mark the program would crash at <code>.city</code>. With it, it stops politely and delivers <code>undefined</code>. Together with <code>??</code> this gives a very common pattern: go as deep as you can, and if there is nothing there, take this. That is how &ldquo;Unknown&rdquo; appears.</p>
<p>At the end stand the settings. <code>retries</code> was 0 and has become 3, because <code>||=</code> was used. <code>timeout</code> was <code>null</code> and has become 5000. For the first one it was probably a mistake.</p>
<p class="key">Use ?? for default values, because it replaces only null and undefined and leaves a real 0 alone. Use ?. to read a value that may be missing without a crash.</p>
<div class="qa-box">API responses are full of optional fields. <code>body.data?.items?.[0]?.id</code> reads deep values without a crash, so the assertion that follows fails with a clear message instead of a TypeError.</div>
''', qa=['Playwright', 'Cypress', 'Jest'], kw=['operators', 'modulo', 'exponent', 'ternary', 'logical AND', 'logical OR', 'nullish coalescing', '??', 'optional chaining', '?.', '||=', '??=', '&&=']),
    part('scenario', '🎬', 'Real world scenario: clean up data from an API', '''
<h3>The delivery that nobody has unpacked yet</h3>
<p>Fruit arrives at a market hall in the morning. In one crate the weight is written on the lid in kilograms, in the next one in pounds, and in the third one somebody has forgotten to write it. Nobody puts these crates straight on the scales of the customers. First everything is unpacked, weighed and labelled in the same way. Data from other systems arrives in the same condition.</p>
<div class="scenario"><b>The situation</b>A product API returns prices as text with a currency sign, stock as text and a discount that is sometimes missing. Before you can check the numbers, you must turn them into real numbers without crashing on the gaps.</div>
[[scenario]]
<p>The function <code>toNumber</code> is the person who unpacks. It takes a text, removes everything that is not a digit or a point, and converts the rest. So <code>"₹1,299.50"</code> becomes 1299.5. If nothing is left, it does not return 0. It returns <code>null</code>, which means: no price known. That is an important decision. A price of 0 would mean that the thing is free.</p>
<p>After that <code>map</code> goes through the three products and builds a clean record from each. <code>p.discount?.percent ?? 0</code> says: if there is a discount, take its percentage, otherwise 0. In the finished table every column has only one type. Product C3 has the price <code>null</code>, and the last line names it, so that somebody can take care of it.</p>
<h3>A second example: the school kitchen in Hampi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Latha runs a school kitchen near Hampi. Every morning six classes send her the number of children who will eat. One teacher writes &ldquo;28&rdquo;, another one &ldquo;28 children&rdquo;, a third one leaves the field empty when his class is on a trip, and one writes &ldquo;0&rdquo; for the same reason.</p>
<p>Her nephew Kiran has written a small program that adds up the numbers. On the first day three classes have answered by eight o’clock, and the program reports 283170. Latha laughs and says that the pot is not that big. Kiran looks at the code. The numbers arrived as texts, &ldquo;28&rdquo;, &ldquo;31&rdquo; and &ldquo;70&rdquo;, and the plus sign has joined them together.</p>
<p>He converts each entry with <code>parseInt</code>. Now the sum is right, 129. But on Thursday the program says <code>NaN</code>. One field was empty, <code>parseInt("")</code> is NaN, and NaN swallows every sum that it touches. So he adds a check. If the field is empty, the class is put on a separate list: please ask. If it says 0, it is counted as 0.</p>
<p>&ldquo;Why do you not simply make it 0 if it is empty?&rdquo; asks Latha. &ldquo;Because then the children of a teacher who forgot would get nothing to eat,&rdquo; says Kiran. That is the difference between the empty glass and the missing one. This time it is about rice.</p>
<h3>A wrong belief: JavaScript calculates badly</h3>
<p>You will hear this as soon as somebody sees 0.1 + 0.2 for the first time. But the number format is the same as in nearly all languages, and an engineer can send a rocket to the moon with it. What is really special about JavaScript is something else: it converts without asking. And against that there is a simple remedy that Latha&rsquo;s kitchen uses too. Check and convert everything at the door. Inside there are only clean values.</p>
<p class="key">Clean data at the door. Convert texts to numbers once, keep &ldquo;missing&rdquo; apart from &ldquo;zero&rdquo;, and check for NaN before you calculate.</p>
<div class="dev-box">The same <code>toNumber</code> helper is useful in the app itself. Parsing input once, at the edge, keeps the rest of the code working with clean types.</div>
<h3>What you should take with you</h3>
<p>A name is a label, and <code>const</code> is the label you should reach for first. Behind the label there is a value with a type, and the type decides what you can do with it. Simple values are copied, objects are shared, and a lot of puzzling behaviour comes from forgetting this. JavaScript helps without asking, so you convert by yourself at the place where data comes in. You ask with <code>===</code>, and you replace what is missing with <code>??</code>.</p>
<p>Something for today: open the console of your browser and predict the result of four lines before you press Enter: <code>"7" + 1</code>, <code>"7" - 1</code>, <code>[] === []</code> and <code>0 ?? 5</code>. For each one that surprises you, find the part of this chapter that explains it.</p>
''', qa=True, kw=['normalise data', 'API response', 'parse price', 'test data', 'console.table', 'map', 'filter']),
]

LANES = {
    'copy': {'t': 'What a variable really holds', 's': 'Step through to see a number copied and an object shared.', 'code': 'let a = 5;\nlet b = a;\nb = 10;\nconst cart1 = { items: 1 };\nconst cart2 = cart1;\ncart2.items = 99;',
             'lanes': ['Variables', 'Objects in memory'], 'tone': [2, 0],
             'steps': [{'l': 1, 'v': [['a = 5'], []], 'm': 'a holds the number 5 itself.'},
                       {'l': 2, 'v': [['a = 5', 'b = 5'], []], 'm': 'b gets its own copy of 5.'},
                       {'l': 3, 'v': [['a = 5', 'b = 10'], []], 'm': 'Changing b does not touch a.'},
                       {'l': 4, 'v': [['a = 5', 'b = 10', 'cart1 → #1'], ['#1 { items: 1 }']], 'm': 'The object lives in memory. cart1 holds only an arrow to it.'},
                       {'l': 5, 'v': [['a = 5', 'b = 10', 'cart1 → #1', 'cart2 → #1'], ['#1 { items: 1 }']], 'm': 'cart2 copies the arrow, not the object. Both point at #1.'},
                       {'l': 6, 'v': [['a = 5', 'b = 10', 'cart1 → #1', 'cart2 → #1'], ['#1 { items: 99 }']], 'm': 'Changing the object through cart2 is visible through cart1 too.'}]},
}

INFO = {'title': 'Values, types and the comparisons between them', 'panels': [
    panel([['e', '📦'], ['t', 'const url = "..."', {'b': 1}]], 'Name a value', 'const and let give a value a name.', 'Use const unless the name really must point somewhere new.'),
    panel([['e', '🧬'], ['t', 'typeof 42 → "number"', {'b': 1}]], 'Every value has a type', 'Seven primitive types plus objects.', 'typeof null says "object", an old mistake kept for compatibility.'),
    panel([['e', '🔄'], ['t', '"5" + 3 → "53"', {'b': 1}]], 'Types get converted', 'Operators convert values that do not match.', 'Plus joins text when one side is a string. The others turn text into numbers.'),
    panel([['e', '⚖️'], ['t', '5 === "5" → false', {'b': 1}]], 'Compare strictly', 'Use === so nothing is converted behind your back.', 'Objects are equal only when they are the very same object.')],
    'remember': 'const by default, === always, ?? for defaults.'}

REAL = [
    ['🧾', 'An invoice total', 'Billing code keeps amounts in paise or cents as whole numbers and formats them with Intl.NumberFormat only on screen.'],
    ['🔐', 'A feature flag', 'A script reads FEATURE_NEW_CHECKOUT from the environment. It arrives as the string "false", which is truthy, so the code compares it with "true".'],
    ['📮', 'An API response', 'An order may have no delivery address yet. order.address?.city ?? "Not set" shows a label instead of crashing the page.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers variables, the types of value, numbers, conversions, equality and every operator you will use.',
        'यह अध्याय variables, values के types, numbers, conversions, equality और सभी operators सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ variables, values ನ types, numbers, conversions, equality ಮತ್ತು ಎಲ್ಲ operators ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ variables, values ର types, numbers, conversions, equality ଏବଂ ସମସ୍ତ operators ଶିଖାଏ।',
        'يتناول هذا الفصل المتغيرات وأنواع القيم والأرقام والتحويلات والمساواة وكل العوامل التي ستستخدمها.',
        'Dieses Kapitel behandelt Variablen, Werttypen, Zahlen, Umwandlungen, Gleichheit und alle Operatoren.'),
    say('variables', 'Variables', 'Use const by default and let when the value really changes. Avoid var in new code because it leaks out of blocks.',
        'Default रूप से const और जब value सच में बदले तब let इस्तेमाल करें। नए code में var से बचें, यह blocks से बाहर निकल जाता है।',
        'ಸಾಮಾನ್ಯವಾಗಿ const ಬಳಸಿ, value ನಿಜವಾಗಿ ಬದಲಾದರೆ let ಬಳಸಿ. ಹೊಸ code ನಲ್ಲಿ var ಬೇಡ, ಅದು blocks ಹೊರಗೆ ಹೋಗುತ್ತದೆ.',
        'Default ଭାବେ const ଏବଂ value ପ୍ରକୃତରେ ବଦଳିଲେ let ବ୍ୟବହାର କରନ୍ତୁ। ନୂଆ code ରେ var ଏଡ଼ାନ୍ତୁ, ଏହା blocks ବାହାରକୁ ଯାଏ।',
        'استخدم const افتراضيًا وlet عندما تتغير القيمة فعلًا. تجنب var في الكود الجديد لأنها تخرج من الكتل.',
        'Nimm standardmäßig const und let, wenn sich der Wert wirklich ändert. Vermeide var, weil es aus Blöcken heraussickert.'),
    say('types', 'Types', 'There are seven primitive types and objects. Primitives are copied, while objects are shared between every name that points at them.',
        'सात primitive types और objects होते हैं। Primitives copy होते हैं, जबकि objects उन सभी names में shared रहते हैं जो उनकी ओर point करते हैं।',
        'ಏಳು primitive types ಮತ್ತು objects ಇವೆ. Primitives copy ಆಗುತ್ತವೆ, objects ಅವುಗಳನ್ನು ತೋರಿಸುವ ಎಲ್ಲ names ನಡುವೆ shared ಆಗಿರುತ್ತವೆ.',
        'ସାତଟି primitive types ଏବଂ objects ଅଛି। Primitives copy ହୁଏ, objects ସେମାନଙ୍କୁ ଦେଖାଉଥିବା ସବୁ names ମଧ୍ୟରେ shared ରହେ।',
        'هناك سبعة أنواع أولية بالإضافة إلى الكائنات. الأنواع الأولية تُنسخ، أما الكائنات فتُشارك بين كل الأسماء التي تشير إليها.',
        'Es gibt sieben primitive Typen und Objekte. Primitive werden kopiert, Objekte werden zwischen allen Namen geteilt, die auf sie zeigen.'),
    say('numbers', 'Numbers', 'Decimals are stored in binary, so zero point one plus zero point two is not exactly zero point three. Keep money in whole cents and use BigInt for huge numbers.',
        'Decimals binary में store होते हैं, इसलिए 0.1 + 0.2 ठीक 0.3 नहीं होता। पैसे पूरे paise में रखें और बहुत बड़ी संख्याओं के लिए BigInt इस्तेमाल करें।',
        'Decimals binary ಯಲ್ಲಿ store ಆಗುತ್ತವೆ, ಆದ್ದರಿಂದ 0.1 + 0.2 ನಿಖರವಾಗಿ 0.3 ಅಲ್ಲ. ಹಣವನ್ನು ಪೂರ್ಣ paise ನಲ್ಲಿ ಇಡಿ, ದೊಡ್ಡ ಸಂಖ್ಯೆಗೆ BigInt ಬಳಸಿ.',
        'Decimals binary ରେ store ହୁଏ, ତେଣୁ 0.1 + 0.2 ଠିକ୍ 0.3 ନୁହେଁ। ଟଙ୍କାକୁ ପୂର୍ଣ୍ଣ paise ରେ ରଖନ୍ତୁ ଏବଂ ବହୁତ ବଡ଼ ସଂଖ୍ୟା ପାଇଁ BigInt ବ୍ୟବହାର କରନ୍ତୁ।',
        'تُخزن الكسور بالنظام الثنائي، لذا فإن 0.1 زائد 0.2 لا يساوي 0.3 بالضبط. احفظ المال بالوحدة الصغرى واستخدم BigInt للأعداد الضخمة.',
        'Dezimalzahlen werden binär gespeichert, deshalb ist 0,1 plus 0,2 nicht genau 0,3. Speichere Geld in ganzen Cent und nutze BigInt für riesige Zahlen.'),
    say('coercion', 'Coercion', 'Plus joins text when one side is a string, other operators turn text into numbers. Only eight values are falsy, and the string false is truthy.',
        'एक side string हो तो plus text जोड़ता है, बाकी operators text को numbers में बदलते हैं। सिर्फ आठ values falsy हैं, और string "false" truthy है।',
        'ಒಂದು ಬದಿ string ಆಗಿದ್ದರೆ plus text ಜೋಡಿಸುತ್ತದೆ, ಇತರ operators text ಅನ್ನು numbers ಆಗಿಸುತ್ತವೆ. ಎಂಟು values ಮಾತ್ರ falsy, string "false" truthy.',
        'ଗୋଟିଏ ପାଖ string ହେଲେ plus text ଯୋଡ଼େ, ଅନ୍ୟ operators text କୁ numbers କରନ୍ତି। କେବଳ ଆଠଟି values falsy, ଏବଂ string "false" truthy।',
        'يجمع الزائد النصوص إذا كان أحد الطرفين نصًا، والعوامل الأخرى تحول النص إلى أرقام. ثماني قيم فقط زائفة، والنص false قيمته صحيحة.',
        'Plus verbindet Text, wenn eine Seite ein String ist, andere Operatoren machen Text zu Zahlen. Nur acht Werte sind falsy, der String false ist truthy.'),
    say('equality', 'Equality', 'Use triple equals everywhere. Objects are equal only when they are the same object, which is why tests use toEqual for contents.',
        'हर जगह === इस्तेमाल करें। Objects तभी बराबर हैं जब वे एक ही object हों, इसलिए tests contents के लिए toEqual इस्तेमाल करते हैं।',
        'ಎಲ್ಲೆಡೆ === ಬಳಸಿ. Objects ಒಂದೇ object ಆಗಿದ್ದರೆ ಮಾತ್ರ ಸಮಾನ, ಆದ್ದರಿಂದ tests contents ಗಾಗಿ toEqual ಬಳಸುತ್ತವೆ.',
        'ସବୁଠି === ବ୍ୟବହାର କରନ୍ତୁ। Objects ସମାନ ହୁଏ କେବଳ ଯେତେବେଳେ ସେଗୁଡ଼ିକ ସେହି ଗୋଟିଏ object, ତେଣୁ tests contents ପାଇଁ toEqual ବ୍ୟବହାର କରନ୍ତି।',
        'استخدم المساواة الثلاثية في كل مكان. الكائنات متساوية فقط إذا كانت نفس الكائن، ولهذا تستخدم الاختبارات toEqual للمحتوى.',
        'Nutze überall dreifaches Gleich. Objekte sind nur gleich, wenn es dasselbe Objekt ist, deshalb nutzen Tests toEqual für Inhalte.'),
    say('operators', 'Operators', 'Logical operators return one of their values. Nullish coalescing replaces only null and undefined, and optional chaining stops safely at a missing value.',
        'Logical operators अपनी values में से एक लौटाते हैं। ?? सिर्फ null और undefined को बदलता है, और ?. missing value पर सुरक्षित रूप से रुक जाता है।',
        'Logical operators ತಮ್ಮ values ನಲ್ಲಿ ಒಂದನ್ನು ಹಿಂದಿರುಗಿಸುತ್ತವೆ. ?? null ಮತ್ತು undefined ಅನ್ನು ಮಾತ್ರ ಬದಲಿಸುತ್ತದೆ, ?. missing value ನಲ್ಲಿ ಸುರಕ್ಷಿತವಾಗಿ ನಿಲ್ಲುತ್ತದೆ.',
        'Logical operators ନିଜ values ମଧ୍ୟରୁ ଗୋଟିଏ ଫେରାନ୍ତି। ?? କେବଳ null ଓ undefined ବଦଳାଏ, ଏବଂ ?. missing value ରେ ସୁରକ୍ଷିତ ଭାବେ ଅଟକେ।',
        'تعيد العوامل المنطقية إحدى قيمها. عامل ?? يستبدل null وundefined فقط، والتسلسل الاختياري يتوقف بأمان عند القيمة المفقودة.',
        'Logische Operatoren geben einen ihrer Werte zurück. ?? ersetzt nur null und undefined, und optionales Verketten stoppt sicher bei einem fehlenden Wert.'),
    say('scenario', 'Scenario', 'Messy API data is turned into clean numbers with explicit conversion, nullish defaults and optional chaining, then checked for gaps.',
        'गंदा API data explicit conversion, ?? defaults और ?. से साफ numbers में बदला जाता है, फिर gaps के लिए जाँचा जाता है।',
        'ಗೊಂದಲದ API data explicit conversion, ?? defaults ಮತ್ತು ?. ಮೂಲಕ ಸ್ವಚ್ಛ numbers ಆಗುತ್ತದೆ, ನಂತರ gaps ಗಾಗಿ ಪರಿಶೀಲಿಸಲಾಗುತ್ತದೆ.',
        'ଅସଜଡ଼ା API data explicit conversion, ?? defaults ଓ ?. ଦ୍ୱାରା ସଫା numbers ହୁଏ, ତାପରେ gaps ପାଇଁ ଯାଞ୍ଚ ହୁଏ।',
        'تتحول بيانات API الفوضوية إلى أرقام نظيفة بالتحويل الصريح والقيم الافتراضية والتسلسل الاختياري، ثم تُفحص بحثًا عن الفجوات.',
        'Unordentliche API-Daten werden mit expliziter Umwandlung, Standardwerten und optionalem Verketten zu sauberen Zahlen und dann auf Lücken geprüft.'),
    say('practice', 'Hands-on', 'Practise conversions, safe reads and comparisons. Each exercise runs its tests in your browser.',
        'Conversions, safe reads और comparisons का अभ्यास करें। हर exercise अपने tests आपके browser में चलाती है।',
        'Conversions, safe reads ಮತ್ತು comparisons ಅಭ್ಯಾಸ ಮಾಡಿ. ಪ್ರತಿ exercise ನಿಮ್ಮ browser ನಲ್ಲಿ tests ಓಡಿಸುತ್ತದೆ.',
        'Conversions, safe reads ଓ comparisons ଅଭ୍ୟାସ କରନ୍ତୁ। ପ୍ରତ୍ୟେକ exercise ଆପଣଙ୍କ browser ରେ tests ଚଲାଏ।',
        'تدرب على التحويلات والقراءة الآمنة والمقارنات. كل تمرين يشغل اختباراته في متصفحك.',
        'Übe Umwandlungen, sicheres Lesen und Vergleiche. Jede Übung führt ihre Tests in deinem Browser aus.'),
]

QUIZ = [
    quiz('e', 'Which keyword should you use for a base URL that never changes?', ['const', 'let', 'var', 'static'], 0, 'It is never reassigned.', '<code>const</code> says the name will always point at this value.'),
    quiz('e', 'What does this print?', ['"53"', '8', '53', 'An error'], 2, '+ with a string joins text.', 'One side is a string, so <code>+</code> joins: <code>53</code>. console.log prints a string without quotes.', code='console.log("5" + 3);'),
    quiz('e', 'Which of these is falsy?', ['0', '"0"', '[]', '"false"'], 0, 'Only eight values are falsy.', 'The number <code>0</code> is falsy. Any non empty string and every array are truthy.'),
    quiz('m', 'What does this print?', ['0', '"Unknown"', 'Unknown', 'undefined'], 0, '?? only replaces null and undefined.', '<code>0</code> is neither null nor undefined, so <code>??</code> keeps it.', code='const qty = 0;\nconsole.log(qty ?? "Unknown");'),
    quiz('m', 'What does this print?', ['1', '99', 'undefined', 'An error'], 1, 'How many objects exist?', 'Both names point at one object, so the change made through <code>b</code> shows through <code>a</code>.', code='const a = { n: 1 };\nconst b = a;\nb.n = 99;\nconsole.log(a.n);'),
    quiz('m', 'Which Jest matcher should check that an API returned { id: 1, name: "Asha" }?', ['toEqual', 'toBe', 'toBeTruthy', 'toBeCloseTo'], 0, 'You care about the contents.', '<code>toEqual</code> compares contents recursively. <code>toBe</code> would need the very same object.'),
    quiz('h', 'What does typeof null return?', ['"object"', '"null"', '"undefined"', '"empty"'], 0, 'It is a famous bug.', 'A mistake from the first version of the language, kept so old pages keep working.'),
    quiz('h', 'process.env.HEADLESS is set to the text false. Which check correctly turns headless mode off?', ['process.env.HEADLESS === "true"', 'Boolean(process.env.HEADLESS)', '!!process.env.HEADLESS', 'process.env.HEADLESS == true'], 0, 'Environment values are always strings.',
         'The string "false" is truthy, so the Boolean based checks say true. Compare the text instead.'),
    quiz('h', 'What does this print?', ['false true', 'true true', 'false false', 'true false'], 0, '=== never converts. Object.is has two special cases.', '<code>NaN === NaN</code> is false. <code>Object.is(NaN, NaN)</code> is true.', code='console.log(NaN === NaN, Object.is(NaN, NaN));'),
    quiz('x', 'What does this print?', ['9007199254740992', '9007199254740993', 'Infinity', 'A RangeError'], 0, 'It is above MAX_SAFE_INTEGER.', 'The number cannot be stored exactly, so it is rounded to the nearest number a double can hold.', code='console.log(9007199254740993);'),
    quiz('x', 'What does [] + {} give?', ['"[object Object]"', '0', 'NaN', 'An error'], 0, 'Both sides are turned into strings first.', 'An empty array becomes "" and a plain object becomes "[object Object]". Joining them gives "[object Object]".'),
    quiz('x', 'Which expression is true only when value is null or undefined?', ['value == null', 'value === null', '!value', 'typeof value === "undefined"'], 0, 'This is the one good use of loose equality.',
         '<code>== null</code> matches null and undefined and nothing else. <code>!value</code> is also true for 0 and "".'),
]

CALC = [
    calc('e', 'What does this print?', '2', '- converts the text to a number.', ['<span class="eq">"5" - 3 = 5 - 3 = 2</span>'], code='console.log("5" - 3);'),
    calc('e', 'What is the value of score at the end?', '26', 'Work line by line.', ['10 + 5 = 15', '15 × 2 = 30', '30 - 4 = 26'], code='let score = 10;\nscore += 5;\nscore *= 2;\nscore -= 4;'),
    calc('m', 'What does 17 % 5 give?', '2', '% is the remainder after dividing.', ['<span class="eq">17 = 5 × 3 + 2</span>', 'The remainder is 2.']),
    calc('m', 'What does this print?', '3', 'The empty retries value is falsy.', ['<code>0</code> is falsy, so <code>||=</code> assigns 3.'], code='const s = { retries: 0 };\ns.retries ||= 3;\nconsole.log(s.retries);'),
    calc('h', 'A shirt costs ₹1299.50. Stored in paise, what is the total for 3 shirts in paise?', '389850', 'Turn rupees into paise first.', ['<span class="eq">1299.50 × 100 = 129950 paise</span>', '<span class="eq">129950 × 3 = 389850</span>']),
    calc('h', 'How many of these are truthy: 0, "0", "", [], null, "false", NaN, {}?', '4', 'Check each one against the falsy list.', ['Falsy: 0, "", null, NaN.', 'Truthy: "0", [], "false", {}. That is 4.']),
    calc('x', 'What does this print?', '1', 'true becomes 1 and null becomes 0.', ['<span class="eq">true + null = 1 + 0 = 1</span>'], code='console.log(true + null);'),
    calc('x', 'What is 2 ** 3 ** 2?', '512', '** groups from the right.', ['<span class="eq">3 ** 2 = 9</span>', '<span class="eq">2 ** 9 = 512</span>']),
]

EX = [
    ex('price', 'e', 'Read a price', '<p>Write <code>toPaise(text)</code>. It gets a price as shown on a page, such as <code>"₹1,299.50"</code>, and returns the amount in paise as a whole number (<code>129950</code>).</p>',
       'function toPaise(text) {\n  \n}\n', [('toPaise("₹1,299.50")', 129950), ('toPaise("₹499")', 49900), ('toPaise("₹0.99")', 99)],
       'function toPaise(text) {\n  const rupees = Number(text.replace(/[^0-9.]/g, ""));\n  return Math.round(rupees * 100);\n}',
       hint='Remove everything that is not a digit or a dot, convert with <code>Number</code>, then multiply by 100 and round.',
       why='<code>Math.round</code> removes tiny floating point errors such as 129949.99999.'),
    ex('city', 'm', 'Read a value that may be missing', '<p>Write <code>cityOf(user)</code> that returns <code>user.address.city</code>, or <code>"Unknown"</code> when the user, the address or the city is missing. An empty string city should stay an empty string.</p>',
       'function cityOf(user) {\n  return user.address.city;\n}\n',
       [('cityOf({ address: { city: "Pune" } })', 'Pune'), ('cityOf({ address: null })', 'Unknown'), ('cityOf(undefined)', 'Unknown'), ('cityOf({ address: { city: "" } })', '')],
       'function cityOf(user) {\n  return user?.address?.city ?? "Unknown";\n}', hint='Combine <code>?.</code> and <code>??</code>.',
       why='<code>??</code> keeps the empty string because it only replaces null and undefined. <code>||</code> would have turned it into "Unknown".'),
    ex('close', 'h', 'Compare decimals', '<p>Write <code>closeTo(a, b, places = 2)</code> that returns true when <code>a</code> and <code>b</code> are equal to that many decimal places, the way Jest\'s <code>toBeCloseTo</code> works: the difference must be less than <code>10 ** -places / 2</code>.</p>',
       'function closeTo(a, b, places = 2) {\n  return a === b;\n}\n',
       [('closeTo(0.1 + 0.2, 0.3)', True), ('closeTo(1.005, 1.0)', True), ('closeTo(1.01, 1.0)', False), ('closeTo(3.14159, 3.1416, 4)', True), ('closeTo(3.14159, 3.15, 2)', False)],
       'function closeTo(a, b, places = 2) {\n  return Math.abs(a - b) < 10 ** -places / 2;\n}', hint='Compare <code>Math.abs(a - b)</code> with the allowed difference.',
       why='This is exactly the rule Jest uses, which is why <code>toBeCloseTo(0.3)</code> passes for <code>0.1 + 0.2</code>.'),
    ex('same', 'x', 'Write your own Object.is', '<p>Write <code>same(a, b)</code> that behaves like <code>Object.is</code> without calling it: like <code>===</code>, except that <code>NaN</code> equals <code>NaN</code> and <code>0</code> and <code>-0</code> are different.</p>',
       'function same(a, b) {\n  return a === b;\n}\n',
       [('same(1, 1)', True), ('same(NaN, NaN)', True), ('same(0, -0)', False), ('same(-0, -0)', True), ('same("a", "a")', True), ('same({}, {})', False)],
       'function same(a, b) {\n  if (a === b) {\n    return a !== 0 || 1 / a === 1 / b;\n  }\n  return a !== a && b !== b;\n}',
       hint='Only NaN is not equal to itself. And <code>1 / 0</code> is Infinity while <code>1 / -0</code> is -Infinity.',
       why='When <code>a === b</code> and both are zero, dividing 1 by each tells +0 from -0. When they are not equal, both must be NaN to count as the same.'),
]

T = {
    'slug': 'js-values-types', 'title': 'Variables, Types and Operators', 'short': 'Variables and types', 'emoji': '🔢', 'module': MODULE, 'minutes': 18,
    'lead': 'let and const, the seven primitive types, why 0.1 + 0.2 is not 0.3, how JavaScript converts values by itself, the three kinds of equality and every operator, including ?. and ??.',
    'desc': 'Variables with let and const, primitive types, numbers and BigInt, type coercion, truthy and falsy, ==, === and Object.is, and all JavaScript operators.',
    'summary': 'let, const and var, the seven primitive types and objects, copy by value against shared objects, floating point numbers, NaN and BigInt, conversion and coercion, truthy and falsy values, ==, === and Object.is with Jest matchers, and every operator including optional chaining and nullish coalescing.',
    'keywords': ['variables', 'let', 'const', 'var', 'data types', 'typeof', 'number', 'BigInt', 'NaN', 'coercion', 'truthy', 'falsy', 'equality', '===', 'operators', 'optional chaining', 'nullish coalescing'],
    'qa_intro': 'Testers need this chapter for assertions: which equality a matcher uses, why text read from a page must be converted, and how to read optional fields from an API without crashes.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
