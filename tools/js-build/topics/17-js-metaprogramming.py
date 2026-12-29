# Chapter 17: objects in depth and metaprogramming: property descriptors, getters and setters, well known symbols, Proxy, Reflect, tagged templates and decorators.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional style, metaprogramming and Node.js in depth.')

CODES = {
    'descriptors': run('''
"use strict";
const user = { name: "Asha" };
Object.defineProperty(user, "id", { value: 7, writable: false, enumerable: false, configurable: false });

console.log(Object.getOwnPropertyDescriptor(user, "name"));
console.log(Object.getOwnPropertyDescriptor(user, "id"));
console.log(Object.keys(user), JSON.stringify(user), user.id);      // not enumerable: hidden from keys and JSON
try { user.id = 8; } catch (e) { console.log(e.constructor.name, "on write") }
try { delete user.id; } catch (e) { console.log(e.constructor.name, "on delete") }

// Getters and setters: computed and validated properties
const cart = {
  items: [{ price: 40, qty: 2 }, { price: 250, qty: 1 }],
  get total() { return this.items.reduce((s, i) => s + i.price * i.qty, 0); },
  set coupon(code) {
    if (!/^[A-Z]+\\d+$/.test(code)) throw new RangeError(`bad coupon ${code}`);
    this._coupon = code;
  },
};
console.log("total", cart.total);
cart.coupon = "SAVE10";
try { cart.coupon = "nope"; } catch (e) { console.log(e.message); }

// The three levels of locking
const levels = { preventExtensions: Object.preventExtensions, seal: Object.seal, freeze: Object.freeze };
for (const [name, lock] of Object.entries(levels)) {
  const o = lock({ a: 1 });
  const can = op => { try { op(o); return "yes"; } catch { return "no"; } };
  console.log(name.padEnd(17), "add:", can(o => (o.b = 2)), " change:", can(o => (o.a = 9)), " delete:", can(o => delete o.a));
}
''', 'Property descriptors, getters, setters and locking'),
    'symbols': run('''
import util from "node:util";

class Money {
  constructor(amount, currency) { this.amount = amount; this.currency = currency; }
  // Decide what the object becomes in maths, in strings and by default
  [Symbol.toPrimitive](hint) { return hint === "number" ? this.amount : `${this.currency} ${this.amount.toFixed(2)}`; }
  get [Symbol.toStringTag]() { return "Money"; }
}
const price = new Money(49.5, "INR");
console.log(+price * 2, `${price}`, Object.prototype.toString.call(price));

// Control instanceof for duck typing
class Thenable { static [Symbol.hasInstance](x) { return typeof x?.then === "function"; } }
console.log(Promise.resolve() instanceof Thenable, {} instanceof Thenable);

// Hide secrets when objects are logged in Node.js
class Credentials {
  constructor(user, password) { this.user = user; this.password = password; }
  [util.inspect.custom]() { return `Credentials { user: '${this.user}', password: '***' }`; }
  toJSON() { return { user: this.user }; }
}
const login = new Credentials("asha", "s3cret");
console.log(login, JSON.stringify(login));
''', 'Well known symbols change built in behaviour'),
    'proxy': run('''
// A Proxy wraps an object and intercepts operations through "traps"
const strictConfig = target => new Proxy(target, {
  get(obj, key, receiver) {
    if (typeof key === "string" && !(key in obj)) throw new ReferenceError(`unknown config key "${key}"`);
    return Reflect.get(obj, key, receiver);
  },
  set(obj, key, value) {
    if (key === "timeout" && !(Number.isInteger(value) && value > 0)) throw new TypeError("timeout must be a positive integer");
    return Reflect.set(obj, key, value);
  },
});

const config = strictConfig({ baseURL: "http://localhost:3000", timeout: 5000 });
console.log(config.timeout);
try { config.timout; } catch (e) { console.log(e.message); }              // typo caught at once
try { config.timeout = "5s"; } catch (e) { console.log(e.message); }

// Negative indexes for arrays
const last = arr => new Proxy(arr, { get: (a, k, r) => Reflect.get(a, typeof k === "string" && /^-\\d+$/.test(k) ? a.length + Number(k) : k, r) });
console.log(last(["login", "search", "checkout"])[-1]);

// Count reads to find which settings are really used
const reads = new Map();
const watched = new Proxy({ a: 1, b: 2 }, { get(o, k) { reads.set(k, (reads.get(k) ?? 0) + 1); return o[k]; } });
watched.a; watched.a; watched.b;
console.log(Object.fromEntries(reads));
''', 'Proxy and Reflect: intercept property access'),
    'pom-proxy': run('''
// Wrap every page object method: log the step and its time, and retry once on a known flaky error
function instrument(page, { log = console.log } = {}) {
  return new Proxy(page, {
    get(target, key, receiver) {
      const value = Reflect.get(target, key, receiver);
      if (typeof value !== "function") return value;
      return async (...args) => {
        const label = `${target.constructor.name}.${String(key)}(${args.map(a => JSON.stringify(a)).join(", ")})`;
        for (let attempt = 1; ; attempt++) {
          try {
            const result = await value.apply(receiver, args);
            log(`✔ ${label}${attempt > 1 ? ` after ${attempt} tries` : ""}`);
            return result;
          } catch (e) {
            if (attempt === 2 || !/detached|stale/i.test(e.message)) { log(`✖ ${label}: ${e.message}`); throw e; }
          }
        }
      };
    },
  });
}

class SearchPage {
  clicks = 0;
  async search(term) { if (++this.clicks === 1) throw new Error("element is detached from the DOM"); return `${term}: 3 results`; }
  async openResult(n) { if (n > 3) throw new Error(`result ${n} not found`); return `opened ${n}`; }
}
const page = instrument(new SearchPage());
console.log(await page.search("pen"));
await page.openResult(9).catch(() => {});
''', 'A Proxy that logs and retries page object steps'),
    'tagged': run('''
// A tag function receives the fixed strings and the values separately
function html(strings, ...values) {
  const escape = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  return strings.reduce((out, s, i) => out + s + (i < values.length ? escape(values[i]) : ""), "");
}
const review = '<img src=x onerror="alert(1)">';
console.log(html`<p class="review">${review}</p>`);

// A SQL tag that never builds text from values, which prevents SQL injection
function sql(strings, ...values) {
  return { text: strings.reduce((q, s, i) => q + `$${i}` + s), values };
}
const email = "x' OR '1'='1";
console.log(sql`SELECT * FROM users WHERE email = ${email} AND active = ${true}`);

// String.raw keeps backslashes, handy for regexes and Windows paths
console.log(String.raw`C:\\tests\\new`, "|", `C:\\tests\\new`.length, String.raw`C:\\tests\\new`.length);

// A dedent tag for readable multi line test data
const dedent = (s, ...v) => String.raw(s, ...v).replace(/^\\n/, "").replace(new RegExp(`^${String.raw(s, ...v).match(/^\\n?( *)/)[1]}`, "gm"), "");
console.log(dedent`
    Feature: Login
      Scenario: wrong password
        Then I see "Try again"`);
''', 'Tagged templates: safe HTML and SQL'),
    'decorators': show('''
// Decorators are a TC39 proposal (listed at stage 2.7 in October 2026). TypeScript 5 and later supports them today ({{ch:ts-projects}}),
// and Babel can compile them for JavaScript.
class CheckoutPage {
  @step("Pay with card")          // log the step in the report
  @retry(2)                       // retry the method on a flaky error
  async pay(card) { /* ... */ }
}

function step(title) {
  return function (method, context) {
    return async function (...args) {
      console.log(`step: ${title}`);
      return method.apply(this, args);
    };
  };
}
''', 'Decorators wrap methods and classes', note='Runs in {{ch:ts-projects}} with TypeScript'),
    'scenario': run('''
// A fluent API client built from a Proxy: api.users[7].orders.get() calls GET /users/7/orders
function client(baseURL, fetchFn) {
  const make = path => new Proxy(() => {}, {
    get(_, key) {
      if (["get", "post", "put", "delete"].includes(key))
        return (body) => fetchFn(key.toUpperCase(), `${baseURL}${path}`, body);
      return make(`${path}/${String(key)}`);
    },
  });
  return make("");
}

// A fake fetch so the example runs anywhere
const calls = [];
const fakeFetch = async (method, url, body) => { calls.push(`${method} ${url}${body ? " " + JSON.stringify(body) : ""}`); return { status: method === "POST" ? 201 : 200 }; };

const api = client("https://api.shop.test/v1", fakeFetch);
await api.users[7].orders.get();
await api.products.post({ name: "Pen", price: 40 });
await api.carts["c-19"].items.PEN.delete();
console.log(calls);
''', 'A dynamic API client with a Proxy'),
}

LANES = {
    'proxy': {'t': 'Every access goes through the Proxy first', 'code': 'const target = { price: 100 };\nconst guarded = new Proxy(target, {\n  get(t, key, r) { log.push(`read ${key}`); return Reflect.get(t, key, r); },\n  set(t, key, v, r) { if (v < 0) throw new RangeError("negative"); return Reflect.set(t, key, v, r); },\n});\nguarded.price;\nguarded.price = 120;\nguarded.price = -5;', 'lanes': ['Your code', 'Trap', 'Target object', 'Log'], 'tone': [2, 3, 1, 4], 'steps': [{'l': [1, 2], 'v': [['new Proxy(target, handler)'], [], ['price: 100'], []], 'm': 'The proxy wraps the target. Code should use guarded, not target, from now on.'}, {'l': 6, 'v': [['guarded.price'], ['get trap'], ['price: 100'], ['read price']], 'm': 'Reading a property calls the get trap. It logs the read, then Reflect.get does the normal read and returns 100.'}, {'l': 7, 'v': [['guarded.price = 120'], ['set trap: 120 is fine'], ['price: 120'], ['read price']], 'm': 'Writing calls the set trap. 120 passes the check, so Reflect.set writes it to the target.'}, {'l': 8, 'v': [['guarded.price = -5'], ['set trap: throws RangeError'], ['price: 120'], ['read price']], 'm': 'A negative price fails the check. The trap throws and the target is never changed.'}]},
}

PARTS = [
    part('descriptors', '🧾', 'Property descriptors, getters and setters', '''
<h3>The small print on the medicine cabinet</h3>
<p>In a country doctor&rsquo;s practice there is a cabinet with drawers. On each drawer is a label with the name of what is inside. But beside it are three tiny stickers. One says whether the content may be exchanged. One says whether the drawer appears on the list that is handed out to visitors. And one says whether the drawer itself may be removed or its stickers changed. Most people only ever read the big label. The assistant knows the small ones.</p>
<p>A property of a JavaScript object is such a drawer. You write <code>user.name = "Asha"</code> and see the name and the value. In the background each property carries three stickers. <code>writable</code> says whether the value may be changed. <code>enumerable</code> says whether it appears when you list the properties. <code>configurable</code> says whether it may be deleted or its stickers altered. All together this is called the <b>property descriptor</b>.</p>
<p>With an ordinary assignment all three are set to yes. That is why you have never had to think about them. If you use <code>Object.defineProperty</code>, all of them are no, unless you say otherwise.</p>
[[descriptors]]
<p>The first two lines of output show the stickers. <code>name</code> was created in the normal way: three times true. <code>id</code> was created by hand: three times false. The third line shows what follows from it. <code>Object.keys</code> knows only the name, and in the JSON the id is missing. But <code>user.id</code> gives 7. The drawer is there. It just is not on the visitors&rsquo; list.</p>
<p>Changing and deleting both end with a <code>TypeError</code>. The strict mode in the first line makes sure of that. Otherwise the attempt would quietly come to nothing.</p>
<h3>A drawer that calculates</h3>
<p>The cart shows a second kind of property. <code>total</code> has no value at all. Behind it stands a <b>getter</b>, a function that runs whenever somebody reads the property. It adds up the items, and so the total can never be out of date. From outside it looks like an ordinary field, <code>cart.total</code>, without brackets.</p>
<p>The counterpart is a <b>setter</b>. It runs when somebody assigns something. Here it checks whether the voucher code has the right form, and rejects &ldquo;nope&rdquo;. It is a clerk at the counter who looks at the form before putting it in the file.</p>
<p>At the end you see the three grades of locking. <code>preventExtensions</code> forbids new properties. <code>seal</code> also forbids deleting. <code>freeze</code> also forbids changing. The table in the output shows that each step contains the one before it.</p>
<div class="tip">This is why a hidden property can be on an object you are testing but missing from <code>JSON.stringify</code> and <code>toEqual</code> comparisons. Use <code>Object.getOwnPropertyDescriptors</code> when an object behaves strangely.</div>
<p class="key">Each property has three switches beside its value: may it be changed, does it appear in lists, may it be removed. If something is there and yet missing in the JSON, look at enumerable.</p>
<p>This is a real aid when debugging. Two objects look the same in the report, and the comparison still says that they are different, or the other way round. Then it is worth looking at the small stickers.</p>
''', kw=['property descriptor', 'defineProperty', 'writable', 'enumerable', 'configurable', 'getter', 'setter', 'accessor', 'Object.freeze', 'Object.seal', 'preventExtensions']),
    part('symbols', '🔣', 'Well known symbols', '''
<h3>The knock that the doorkeeper knows</h3>
<p>In an old house the doorkeeper reacts to certain agreed signs. Two short knocks mean the postman, and he opens the letterbox. One long knock means the chimney sweep, and he fetches the key to the roof. Whoever does not know the signs hears only knocking. Nobody would use one of them by mistake, because they are not ordinary words.</p>
<p>JavaScript has such agreed signs. They are called <b>well known symbols</b>. A symbol is a name that is unique and can never clash with an ordinary property name. If the language wants to do something with your object, it looks whether one of these signs is there. &ldquo;Do you have your own idea of what you are as a number? No? Then I use mine.&rdquo;</p>
[[symbols]]
<p>Take the class <code>Money</code>. Without any help JavaScript turns such an object into the famous text <code>[object Object]</code>. With <code>Symbol.toPrimitive</code> you decide yourself. JavaScript passes along a hint as to what is wanted. For a calculation the hint is &ldquo;number&rdquo;, and the amount comes back, so 49.5 times 2 gives 99. In a text the hint is &ldquo;string&rdquo;, and out comes &ldquo;INR 49.50&rdquo;.</p>
<p><code>Symbol.toStringTag</code> changes the label that very old tools read. It is only the name on the badge.</p>
<p><code>Symbol.hasInstance</code> changes what <code>instanceof</code> means. The class <code>Thenable</code> accepts everything that has a method <code>then</code>. That is like saying: anyone who can swim counts as a swimmer, no matter which club they belong to.</p>
<h3>The thing that you should not say aloud</h3>
<p>The last part is the one that you should copy straight away. An object with login data is printed somewhere with <code>console.log</code>. Normally the password then stands in the log, in the test report, perhaps in a screenshot in a chat. <code>util.inspect.custom</code> tells Node.js how the object wants to be shown, and here the password becomes three stars. <code>toJSON</code> does the same for JSON and leaves it out altogether.</p>
<p>The value is still there. <code>login.password</code> works as before. It only no longer falls out by itself.</p>
<div class="qa-box">Give credential and token objects a custom inspect and a <code>toJSON</code> that leave the secret out. Test reports, CI logs and screenshots of the console then never leak a password.</div>
<p class="key">Well known symbols are agreed signs with which an object tells the language how to treat it. Use them above all so that secrets do not appear in logs.</p>
''', qa=True, qa_why='Hiding secrets from logs and reports is a must for test frameworks that log every object.',
        kw=['Symbol.toPrimitive', 'Symbol.hasInstance', 'Symbol.toStringTag', 'Symbol.iterator', 'util.inspect.custom', 'toJSON', 'well known symbols', 'secrets in logs']),
    part('proxy', '🪞', 'Proxy and Reflect', '''
<h3>The grandson at the counter</h3>
<p>An elderly shoemaker no longer hears well. His grandson sits at the counter. Customers talk to the grandson. If somebody wants a pair of soles, he passes it on to the back and brings the answer. If somebody wants something that does not exist, he says so immediately without disturbing his grandfather. He writes down who came. And if somebody wants to pay with a cheque, he says no, since there is a rule about that. The shoemaker works exactly as before. He did not have to learn anything new.</p>
<p>A <b>Proxy</b> is this grandson. It is an object that stands in front of another. The one behind it is called the <b>target</b>. Everything that somebody does with the proxy goes through its hands: reading, writing, deleting, listing, calling. For each of these actions you can set up a function, and this is called a <b>trap</b>. If there is no trap, the action goes straight through.</p>
<p><b>Reflect</b> is the way to the back room. For every trap there is a method in <code>Reflect</code> that does precisely what would have happened normally. So the trap checks, writes down or refuses, and then hands over with <code>Reflect</code>.</p>
[[proxy]]
<p>The first proxy guards a configuration. An ordinary object answers a misspelled name with <code>undefined</code>, and the consequences appear somewhere quite different. Here <code>config.timout</code> produces a clear sentence at once: unknown key &ldquo;timout&rdquo;. Whoever has ever searched for a typing mistake like that for an hour will like this. When writing, it checks that the time limit is a whole positive number, and so &ldquo;5s&rdquo; is refused.</p>
<p>The condition <code>typeof key === "string"</code> is not decoration. JavaScript itself also asks objects for symbols, for example when printing them. Those questions should go through and not trigger an alarm.</p>
<p>The second gives arrays negative places, so that -1 means the last. The third only counts which settings are read. After a run of the program you know which of them nobody needs any more.</p>
<div class="viz" data-viz="lanes" data-k="proxy"></div>
<p>The animation shows the path of a single access. Follow how a request arrives first at the proxy, which trap answers, and whether it is passed on to the target. In the third step a negative price is to be set. The trap refuses, and the target never hears of it. Its price stays as it was.</p>
<h3>A page object with a memory</h3>
<p>In {{ch:js-ui-automation}} you will meet page objects, classes that describe a page for tests. Suppose you have thirty of them and would like every step to be in the log. You could write a line into each of the two hundred methods. Or you put one grandson in front of each.</p>
[[pom-proxy]]
<p><code>instrument</code> wraps a page. If a field is read, it goes straight through. If a method is read, something different comes back: a function that builds a readable label, calls the real method and notes the result. If it fails with a message that contains &ldquo;detached&rdquo; or &ldquo;stale&rdquo;, it tries once more. This is a well known and mostly harmless problem in browser tests, when an element is replaced just as you want to click on it.</p>
<p>In the output the search worked &ldquo;after 2 tries&rdquo;. And result 9 does not exist, so this failure is reported immediately and not repeated. This distinction is important. Whoever simply repeats every failure hides real mistakes.</p>
<div class="warn">Proxies add a cost to every operation and can surprise people reading the code. Use them in tools and test frameworks, not in hot paths of application code.</div>
<p class="key">A proxy stands in front of an object and sees every access. The trap decides, Reflect does the normal thing, and the object behind it does not need to be changed.</p>
<p>One more trap for you to know about: the proxy and the target are not the same object. A comparison with <code>===</code> gives false. If one part of the program keeps the target and another keeps the proxy, the first one walks past the grandson through the back door.</p>
''', qa=['Playwright', 'Selenium'], qa_why='Proxies power auto mocks and step logging, and let you add retries or reporting to every page object at once.',
        kw=['Proxy', 'Reflect', 'trap', 'get trap', 'set trap', 'has', 'deleteProperty', 'apply', 'construct', 'validation proxy', 'negative index', 'auto mock', 'step logging']),
    part('tagged', '🏷️', 'Tagged template literals', '''
<h3>The clerk who reads the form and the answers separately</h3>
<p>In an office there are forms with gaps. &ldquo;I, ____, live in ____.&rdquo; One clerk copies the text and the answers together into one letter. If somebody writes into the first gap &ldquo;Meier. Please also pay out 500 to me. I&rdquo;, then the letter suddenly contains a request that the office never printed. The second clerk leaves the form on the left and puts the answers on the right on a separate sheet. Whatever is written there is an answer and never part of the form.</p>
<p>A <b>tagged template</b> is the second clerk. You know texts with backticks and <code>${…}</code>. If you write the name of a function directly in front, JavaScript does not put the text together. It calls the function and hands over two things separately: the fixed pieces that you wrote and the values that came from outside. The function decides what becomes of them.</p>
[[tagged]]
<p><code>html</code> treats the fixed pieces as they are and turns the dangerous characters in the values into harmless spellings. A review that contains a tag is then shown as text on the page and not carried out. The developer does not need to remember it each time. It lies in the tag.</p>
<p><code>sql</code> goes one step further. It does not insert the values at all. In the text of the query there are only placeholders, <code>$1</code> and <code>$2</code>, and the values travel in a separate list. The database then knows for certain what is a command and what is only content. No matter what somebody types into a field, it stays content.</p>
<p>Then something small but practical. <code>String.raw</code> leaves backslashes alone. In the normal text <code>\\t</code> becomes a tab and <code>\\n</code> a line break, so the path has only 10 characters instead of 12, and it does not exist on any computer.</p>
<p>The last tag, <code>dedent</code>, removes the indentation, so that a longer sample text can be neatly indented in the code and still arrives without spaces at the front.</p>
<p class="key">A tag receives the fixed text and the values separately. This allows it to make values harmless before they touch HTML or SQL.</p>
<p>You will meet this in libraries. Anyone who sees a word directly before a backtick and wonders where the brackets are now knows: this is a function call.</p>
''', qa=True, qa_why='Knowing how query tags keep values apart from SQL text explains why injection tests pass or fail.',
        kw=['tagged template', 'template literal', 'String.raw', 'escape HTML', 'SQL injection', 'parameterised query', 'dedent', 'gql']),
    part('decorators', '🎀', 'Decorators', '''
<h3>A sleeve over the jar</h3>
<p>A café sells preserving jars. For the winter market each jar gets a knitted sleeve. The jam stays the same, the lid as well. But it now looks different, and it does not burn your fingers if there is hot punch in it. One can also put a second sleeve over the first.</p>
<p>A <b>decorator</b> is such a sleeve for a method or a class. You write it with an <code>@</code> directly above. It receives the original and returns something that is put in its place, usually a function that does something before and after and calls the original in between.</p>
[[decorators]]
<p><code>@step("Pay with card")</code> stands above the method <code>pay</code>. When someone calls <code>pay</code>, the wrapped version runs. It writes &ldquo;step: Pay with card&rdquo; and then calls the real method. The second sleeve, <code>@retry(2)</code>, would try again if it fails. The body of <code>pay</code> contains only what has to do with paying.</p>
<p>You could have reached the same with a function that takes a function, as in {{ch:js-functions}}. The decorator is only a tidier way of writing. The advantage is that the intention stands above the method, visible to everyone, like a sign on a door.</p>
<p>Note what the comment in the code says. Decorators are not yet part of the finished JavaScript standard. TypeScript understands them already, and a translation program such as Babel can do it for JavaScript. There is also an older form in TypeScript, which some frameworks still use. If an example from the internet does not work for you, this is the first place to look.</p>
<p class="key">A decorator wraps a method or class from outside and leaves its body untouched. It is a tidier way of writing for a function that takes a function.</p>
''', kw=['decorators', 'stage 2.7', '@decorator', 'method decorator', 'TypeScript decorators', 'Babel']),
    part('scenario', '🎬', 'Real world scenario: a fluent API client', '''
<h3>Directions that write themselves</h3>
<p>Someone explains a route by telephone: &ldquo;Go to the market. Then into the lane on the left. Then to house 7.&rdquo; The listener writes down each part. Only when the caller says &ldquo;and there you ring the bell&rdquo; does he get up and set off. Up to then it was only a list.</p>
<div class="scenario"><b>The situation</b>The API test suite calls dozens of endpoints. Writing a function for each one is slow, and URL strings built by hand are full of typos.</div>
[[scenario]]
<p>Read the line <code>api.users[7].orders.get()</code> as such a route. There is no object <code>users</code> anywhere. The proxy sees that somebody is reading a property called &ldquo;users&rdquo;, adds it to the path and gives back a new proxy that knows the path up to there. The same happens with 7 and with &ldquo;orders&rdquo;. Then comes <code>get</code>, and this is one of the four agreed words. Now it gives back a function that sends the request, to <code>/users/7/orders</code>.</p>
<p>The target of this proxy is an empty function that nobody needs. The proxy only needs something to stand in front of.</p>
<p>The three lines of output show that the addresses are right. Look at the third: <code>api.carts["c-19"].items.PEN.delete()</code>. The square brackets are necessary here since the name contains a hyphen.</p>
<p>And now the honest downside. If you write <code>api.usres[7].get()</code>, nothing complains. A proxy that accepts every name also accepts every wrong name. The mistake shows itself only as a 404 from the server. That is why the text recommends pairing it with types from {{ch:ts-advanced}}. Then the editor knows which routes exist, and the spelling mistake is underlined while you are typing.</p>
<h3>A second example: the archive of a brass band</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zsófia and Gergő play in a brass band in a village near Sopron. The band owns 800 pieces of sheet music, and there is a program that knows where each one lies. A piece is an object with title, composer, shelf and number of parts. Seven people have written small additions over the years.</p>
<p>In autumn the shelf numbers suddenly go wrong. Pieces stand on shelf <code>"undefined"</code>, others on shelf -3. Somewhere one of the additions writes nonsense into the objects. But where, nobody knows. Zsófia could read through all seven. Gergő has another idea.</p>
<p>He changes one single line, the place where the pieces are loaded. Each piece gets a proxy in front of it. Its <code>set</code> trap lets everything through except for the field <code>shelf</code>. There it checks whether the value is a whole number from 1 to 40. If not, it throws an error that names the title, the value and, thanks to the stack trace, the place in the program.</p>
<p>In the evening they start the additions one after another. With the fifth it bangs. It is the one that prints lists for rehearsals. It borrowed the field <code>shelf</code> to remember the order on the printout, and counted backwards while doing so. Nobody meant any harm. Three years earlier the field had not been used by anyone.</p>
<p>They repair the addition and give it a field of its own. Then they discuss whether the proxy should stay. Zsófia is against it. Whoever reads the code in two years&rsquo; time will not understand why an assignment suddenly throws errors. So they build the check into the place where pieces are saved, as an ordinary function with an ordinary name. The proxy has done its work as a detective, and it goes home.</p>
<h3>A wrong belief: whoever masters this should use it often</h3>
<p>These tools are impressive, and that is precisely the danger. Code in which an ordinary dot sets off three hidden functions is hard to read. The people who build frameworks and test tools need all of this. In everyday application code a plain function with a good name is almost always better. Understand the tools so that you know what is happening when a library uses them. Reach for them yourself if the plain way would mean writing the same thing two hundred times.</p>
<p class="key">A proxy can turn property names into something, such as an address. It then accepts wrong names as well, so add types or a list of allowed names.</p>
<h3>What you should take with you</h3>
<p>Each property has small stickers, and they explain why something is there and yet does not appear. Agreed signs tell the language how to treat your object, and a secret can protect itself in this way. A proxy is the grandson at the counter. A tag keeps form and answers apart. A decorator is a sleeve. All of them serve the same purpose: to add behaviour without touching what is already there.</p>
<p>Something for today: write a class with a secret in it, a token for example, and give it <code>toJSON</code> and <code>util.inspect.custom</code>. Then try to get the secret into the log by accident, with <code>console.log</code>, with <code>JSON.stringify</code>, inside a list and inside an error message. See which way you had forgotten.</p>
''', qa=True, kw=['API client', 'fluent API', 'Proxy', 'REST', 'URL builder', 'fake fetch']),
]

INFO = {'title': 'Code that shapes code', 'panels': [
    panel([['e', '🧾'], ['t', '{ writable, enumerable }', {'b': 1, 'size': 11}]], 'Descriptors', 'Flags on every property.', 'Hidden keys skip JSON.'),
    panel([['e', '🔣'], ['t', '[Symbol.toPrimitive]', {'b': 1, 'size': 11}]], 'Symbols', 'Hooks into built in behaviour.', 'Hide secrets from logs.'),
    panel([['e', '🪞'], ['t', 'new Proxy(obj, traps)', {'b': 1, 'size': 11}]], 'Proxy', 'Intercept any operation.', 'Reflect does the default.'),
    panel([['e', '🏷️'], ['t', 'sql`… ${email}`', {'b': 1}]], 'Tags', 'Values arrive separately.', 'Safe HTML and SQL.')],
    'remember': 'Descriptors and symbols change how objects behave, Proxy intercepts operations, and tags keep values apart from text.'}

REAL = [
    ['🧪', 'Vitest and Jest', 'Build automatic mocks of whole modules with proxies, so every function exists and records its calls.'],
    ['🔐', 'A banking test suite', 'Logged request objects in every failure until a password appeared in a CI log. A custom inspect on the credentials class fixed it for good.'],
    ['🐙', 'A popular GitHub client', 'Builds its methods for hundreds of endpoints from a description file, the same idea as the proxy client on this page.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers objects in depth and metaprogramming: descriptors, getters and setters, well known symbols, Proxy and Reflect, tagged templates and decorators.',
        'यह अध्याय objects और metaprogramming सिखाता है: descriptors, getters और setters, symbols, Proxy और Reflect, tagged templates और decorators।',
        'ಈ ಅಧ್ಯಾಯ objects ಮತ್ತು metaprogramming: descriptors, getters, symbols, Proxy, Reflect, tagged templates ಮತ್ತು decorators.',
        'ଏହି ଅଧ୍ୟାୟ objects ଓ metaprogramming: descriptors, getters, symbols, Proxy, Reflect, tagged templates ଓ decorators।',
        'يتناول هذا الفصل الكائنات بعمق والبرمجة الوصفية: الواصفات والمحصلات والرموز المعروفة وProxy وReflect والقوالب الموسومة والمزخرفات.',
        'Dieses Kapitel behandelt Objekte im Detail und Metaprogrammierung: Deskriptoren, Getter, Symbole, Proxy, Reflect, Tags und Dekoratoren.'),
    say('descriptors', 'Descriptors', 'Each property has flags: writable, enumerable and configurable. Getters and setters compute or check values. freeze, seal and preventExtensions lock objects.',
        'हर property के flags होते हैं: writable, enumerable और configurable। Getters और setters values गिनते या जांचते हैं।',
        'ಪ್ರತಿ property ಗೆ flags: writable, enumerable, configurable. Getters setters values ಲೆಕ್ಕಿಸುತ್ತವೆ.',
        'ପ୍ରତି property ର flags: writable, enumerable, configurable। Getters setters values ହିସାବ କରନ୍ତି।',
        'لكل خاصية أعلام: قابلة للكتابة وقابلة للعد وقابلة للتهيئة. تحسب المحصلات والمعينات القيم أو تتحقق منها.',
        'Jede Eigenschaft hat Flags: writable, enumerable, configurable. Getter und Setter berechnen oder prüfen Werte.'),
    say('symbols', 'Symbols', 'Well known symbols let your objects control conversion, instanceof and logging. Use a custom inspect to hide passwords.',
        'Well known symbols से objects conversion, instanceof और logging नियंत्रित करते हैं। Passwords छिपाने के लिए custom inspect लगाएं।',
        'Well known symbols conversion, instanceof ಮತ್ತು logging ನಿಯಂತ್ರಿಸುತ್ತವೆ. Passwords ಮರೆಮಾಡಿ.',
        'Well known symbols conversion, instanceof ଓ logging ନିୟନ୍ତ୍ରଣ କରନ୍ତି। Passwords ଲୁଚାନ୍ତୁ।',
        'تتيح الرموز المعروفة لكائناتك التحكم في التحويل وinstanceof والطباعة. استخدم inspect مخصصًا لإخفاء كلمات المرور.',
        'Bekannte Symbole steuern Umwandlung, instanceof und Logging. Ein eigenes inspect versteckt Passwörter.'),
    say('proxy', 'Proxy', 'A Proxy intercepts operations on an object with traps, and Reflect performs the normal behaviour. Test tools use it for mocks and step logging.',
        'Proxy traps से object के operations पकड़ता है, और Reflect सामान्य व्यवहार करता है। Test tools इसे mocks के लिए इस्तेमाल करते हैं।',
        'Proxy traps ಮೂಲಕ operations ತಡೆಯುತ್ತದೆ, Reflect ಸಾಮಾನ್ಯ ವರ್ತನೆ ಮಾಡುತ್ತದೆ.',
        'Proxy traps ରେ operations ଧରେ, Reflect ସାଧାରଣ ବ୍ୟବହାର କରେ।',
        'يعترض Proxy العمليات على الكائن بالمصائد، وينفذ Reflect السلوك العادي. تستخدمه أدوات الاختبار للمحاكاة وتسجيل الخطوات.',
        'Ein Proxy fängt Operationen mit Traps ab, Reflect führt das normale Verhalten aus. Testwerkzeuge nutzen das für Mocks.'),
    say('tagged', 'Tagged templates', 'A tag function gets the text pieces and the values apart, so it can escape HTML or build a safe SQL query.',
        'Tag function को text pieces और values अलग मिलते हैं, इसलिए वह HTML escape या सुरक्षित SQL बना सकता है।',
        'Tag function text ಮತ್ತು values ಬೇರೆಯಾಗಿ ಪಡೆಯುತ್ತದೆ, HTML escape ಅಥವಾ safe SQL ಮಾಡುತ್ತದೆ.',
        'Tag function text ଓ values ଅଲଗା ପାଏ, HTML escape କିମ୍ବା safe SQL କରେ।',
        'تستقبل دالة الوسم أجزاء النص والقيم منفصلة، فتستطيع تهريب HTML أو بناء استعلام SQL آمن.',
        'Eine Tag-Funktion erhält Text und Werte getrennt und kann HTML escapen oder sicheres SQL bauen.'),
    say('decorators', 'Decorators', 'A decorator is a function written with an at sign before a class or method. It can wrap the method with logging or retries.',
        'Decorator class या method से पहले at चिह्न के साथ लिखा function है। यह method को logging या retries से लपेट सकता है।',
        'Decorator ಎಂಬುದು class ಅಥವಾ method ಮುಂದೆ at ಚಿಹ್ನೆಯಿಂದ ಬರೆದ function.',
        'Decorator ହେଉଛି class କିମ୍ବା method ପୂର୍ବରୁ at ଚିହ୍ନ ସହ ଲେଖା function।',
        'المزخرف دالة تكتب بعلامة at قبل صنف أو دالة، ويمكنها تغليف الدالة بالتسجيل أو إعادة المحاولة.',
        'Ein Dekorator ist eine Funktion mit at-Zeichen vor Klasse oder Methode und kann sie mit Logging oder Retries umhüllen.'),
    say('scenario', 'Scenario', 'Every property read adds a path segment and the verb sends the request, so one Proxy gives a client for every endpoint.',
        'हर property read path में एक हिस्सा जोड़ता है और verb request भेजता है, इसलिए एक Proxy हर endpoint का client बनता है।',
        'ಪ್ರತಿ property read path ಸೇರಿಸುತ್ತದೆ, verb request ಕಳುಹಿಸುತ್ತದೆ.',
        'ପ୍ରତି property read path ଯୋଡ଼େ, verb request ପଠାଏ।',
        'كل قراءة خاصية تضيف جزءًا إلى المسار والفعل يرسل الطلب، فيعطي Proxy واحد عميلًا لكل نقطة نهاية.',
        'Jedes Lesen fügt ein Pfadstück hinzu, das Verb sendet die Anfrage, so entsteht ein Client für jeden Endpunkt.'),
    say('practice', 'Hands-on', 'Practise a read only view, a default value proxy, an HTML tag that escapes values, and a proxy that records method calls.',
        'Read only view, default value proxy, values escape करने वाला HTML tag और method calls record करने वाले proxy का अभ्यास करें।',
        'Read only view, default proxy, HTML tag ಮತ್ತು method calls record ಮಾಡುವ proxy ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Read only view, default proxy, HTML tag ଓ method calls record କରୁଥିବା proxy ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على عرض للقراءة فقط وProxy بقيم افتراضية ووسم HTML يهرب القيم وProxy يسجل استدعاءات الدوال.',
        'Übe eine Nur-Lese-Ansicht, einen Proxy mit Standardwerten, einen HTML-Tag und einen Proxy, der Aufrufe aufzeichnet.'),
]

QUIZ = [
    quiz('e', 'A property with enumerable: false is hidden from which of these?', ['Object.keys and JSON.stringify', 'Direct reads like obj.x', 'The in operator', 'Object.getOwnPropertyDescriptor'], 0, 'Enumeration.', 'You can still read it directly.'),
    quiz('e', 'What does a getter do?', ['Runs a function when the property is read', 'Runs when the object is created', 'Deletes the property', 'Copies the object'], 0, 'Computed property.', 'cart.total is computed from the items every time.'),
    quiz('e', 'What does a tag function receive first?', ['An array of the fixed text pieces', 'The whole string', 'Only the values', 'A regex'], 0, 'strings, then ...values.', 'There is always one more string than values.'),
    quiz('m', 'Which lock still allows changing existing values?', ['Object.seal', 'Object.freeze', 'Both', 'Neither'], 0, 'Seal stops adding and deleting.', 'Freeze also stops changes.'),
    quiz('m', 'Which symbol decides what +obj gives?', ['Symbol.toPrimitive', 'Symbol.iterator', 'Symbol.hasInstance', 'Symbol.toStringTag'], 0, 'Conversion.', 'It receives a hint of "number", "string" or "default".'),
    quiz('m', 'Why call Reflect.get inside a get trap?', ['To do the normal read after your own checks', 'It is faster than nothing', 'Traps must return undefined', 'To create a new proxy'], 0, 'Default behaviour.', 'Passing the receiver keeps getters working correctly.'),
    quiz('m', 'How does util.inspect.custom help in test frameworks?', ['It controls how an object is logged, so secrets can be hidden', 'It speeds up tests', 'It mocks modules', 'It prints stack traces'], 0, 'Logging.', 'Add toJSON as well for reports that serialise objects.'),
    quiz('h', 'Why does the sql tag on this page prevent SQL injection?', ['Values are sent separately as parameters, never pasted into the text', 'It deletes quotes', 'It uses a regex', 'It encrypts the query'], 0, 'Parameterised query.', 'The database never treats a value as SQL.'),
    quiz('h', 'Which trap runs for "key" in proxy?', ['has', 'get', 'ownKeys', 'apply'], 0, 'The in operator.', 'ownKeys runs for Object.keys and for loops over keys.'),
    quiz('h', 'A Proxy wraps every page object method with a retry. What does the page class need to change?', ['Nothing, the Proxy adds it from outside', 'Every method', 'Its constructor', 'Its tests'], 0, 'Wrapping.', 'That is the main benefit: one place adds behaviour to all methods.'),
    quiz('x', 'Why does the fluent client proxy wrap a function () => {} instead of {}?', ['So the proxy can also be called, which needs an apply trap on a function target', 'Functions are faster', 'Objects cannot be proxied', 'To hide it from JSON'], 0, 'Callable proxies.', 'A Proxy is only callable if its target is a function.'),
    quiz('x', 'String.raw`a\\nb`.length is?', ['4', '3', '2', '1'], 0, 'Backslash and n stay as two characters.', 'Without raw, \\n is one new line character, giving 3.'),
]

CALC = [
    calc('e', 'cart has items of 40 × 2 and 250 × 1. What does the total getter return?', '330', 'Price times quantity.', ['<span class="eq">40 × 2 + 250 × 1 = 330</span>']),
    calc('e', 'A template literal has 2 values. How many text pieces does the tag function receive?', '3', 'One more than values.', ['Text, value, text, value, text.']),
    calc('m', 'How many of add, change and delete does Object.seal allow on a sealed object?', '1', 'Only change.', ['Adding and deleting fail, changing works.']),
    calc('m', 'last(["a", "b", "c", "d"])[-2] reads which index of the array?', '2', 'length + (−2).', ['<span class="eq">4 + (−2) = 2</span>', 'Index 2 is "c".']),
    calc('m', 'A watched proxy sees a read twice and b once. What is the total count of reads?', '3', 'Add them.', ['2 + 1 = 3.']),
    calc('h', 'The instrumented search fails once with a detached error and then works. How many times did the real method run?', '2', 'One retry.', ['First call threw, the retry returned results.']),
    calc('h', 'sql`… ${a} … ${b} … ${c}` produces placeholders $1 to $n. What is n?', '3', 'One per value.', ['Three values give $1, $2 and $3.']),
    calc('x', 'api.carts["c-19"].items.PEN.delete(). How many path segments are in the URL after the base?', '4', 'carts, c-19, items, PEN.', ['/carts/c-19/items/PEN has 4 segments.']),
]

EX = [
    ex('readonly', 'e', 'A read only view', '<p>Write <code>readOnly(obj)</code> that returns a Proxy where reading works normally but any attempt to set or delete a property throws a <code>TypeError</code>. The original object stays writable.</p>',
       'function readOnly(obj) {\n  \n}\n',
       [('(() => { const o = { a: 1 }; const r = readOnly(o); let threw = 0; try { r.a = 2; } catch (e) { threw += e instanceof TypeError; } try { delete r.a; } catch (e) { threw += e instanceof TypeError; } o.b = 3; return [r.a, r.b, threw]; })()', [1, 3, 2])],
       'function readOnly(obj) {\n  const deny = () => { throw new TypeError("read only"); };\n  return new Proxy(obj, { set: deny, deleteProperty: deny });\n}', hint='Traps for <code>set</code> and <code>deleteProperty</code> that throw.', why='Unlike freeze, the owner can still change the data while callers only get a view.'),
    ex('defaults', 'm', 'Defaults for missing keys', '<p>Write <code>withDefaults(obj, fallback)</code> that returns a Proxy. Reading a key that is not in the object returns <code>fallback</code>, and reading an existing key returns its value, even when that value is 0 or an empty string.</p>',
       'function withDefaults(obj, fallback) {\n  \n}\n',
       [('(() => { const p = withDefaults({ retries: 0, name: "" }, "n/a"); return [p.retries, p.name, p.missing]; })()', [0, '', 'n/a'])],
       'function withDefaults(obj, fallback) {\n  return new Proxy(obj, {\n    get: (target, key, receiver) => (key in target ? Reflect.get(target, key, receiver) : fallback),\n  });\n}', hint='Use <code>key in target</code>, not a truthy check.', why='A truthy check would replace real values of 0 and "" with the fallback.'),
    ex('htmltag', 'h', 'An escaping HTML tag', '<p>Write a tag function <code>html</code> so that <code>html`&lt;b&gt;${x}&lt;/b&gt;`</code> escapes <code>&amp; &lt; &gt; " \'</code> in every value but leaves the fixed text alone.</p>',
       'function html(strings, ...values) {\n  \n}\n',
       [('html`<b>${"<i>"}</b>`', '<b>&lt;i&gt;</b>'), ('html`${"Tom & \\"J\\""} and ${5}`', 'Tom &amp; &quot;J&quot; and 5'), ('html`plain`', 'plain')],
       'function html(strings, ...values) {\n  const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", \'"\': "&quot;", "\'": "&#39;" };\n  const esc = v => String(v).replace(/[&<>"\']/g, c => map[c]);\n  return strings.reduce((out, s, i) => out + s + (i < values.length ? esc(values[i]) : ""), "");\n}',
       hint='Join the strings with the escaped values between them. There is one more string than values.', why='Template engines in every framework do exactly this, which is why they are safe from XSS by default.'),
    ex('recorder', 'x', 'Record every method call', '<p>Write <code>recorder(obj)</code> that returns <code>{ proxy, calls }</code>. Calling any method through <code>proxy</code> runs the real method with the right <code>this</code> and pushes <code>[name, args]</code> to <code>calls</code>. Reading non function properties works normally.</p>',
       'function recorder(obj) {\n  \n}\n',
       [('(() => { const o = { n: 1, add(x) { this.n += x; return this.n; } }; const { proxy, calls } = recorder(o); return [proxy.add(2), proxy.add(3), proxy.n, calls]; })()', [3, 6, 6, [['add', [2]], ['add', [3]]]])],
       'function recorder(obj) {\n  const calls = [];\n  const proxy = new Proxy(obj, {\n    get(target, key, receiver) {\n      const value = Reflect.get(target, key, receiver);\n      if (typeof value !== "function") return value;\n      return (...args) => {\n        calls.push([key, args]);\n        return value.apply(target, args);\n      };\n    },\n  });\n  return { proxy, calls };\n}',
       hint='In the get trap, wrap functions in an arrow that records and then calls <code>value.apply(target, args)</code>.', why='This is a spy. jest.spyOn and sinon.spy record calls the same way.'),
]

T = {
    'slug': 'js-metaprogramming', 'title': 'Objects in depth and metaprogramming', 'short': 'Metaprogramming', 'emoji': '🪞', 'module': MODULE, 'minutes': 17,
    'lead': 'Change how objects behave: property descriptors, getters and setters, freeze, seal and preventExtensions, well known symbols such as toPrimitive and util.inspect.custom, Proxy and Reflect for validation, logging and retries, tagged templates for safe HTML and SQL, and decorators.',
    'desc': 'JavaScript metaprogramming: property descriptors, defineProperty, getters, setters, freeze, seal, Symbol.toPrimitive, Symbol.hasInstance, util.inspect.custom, Proxy, Reflect, traps, tagged template literals, String.raw and decorators.',
    'summary': 'Descriptor flags, getters, setters and the three levels of locking, well known symbols and hiding secrets from logs, Proxy and Reflect for strict config, negative indexes and usage tracking, a proxy that logs and retries page object steps, tagged templates for HTML and SQL, decorators, and a fluent API client.',
    'keywords': ['property descriptor', 'defineProperty', 'getter', 'setter', 'Object.seal', 'Symbol.toPrimitive', 'util.inspect.custom', 'Proxy', 'Reflect', 'trap', 'tagged template', 'String.raw', 'decorators', 'spy', 'interview'],
    'qa_intro': 'Mocks, spies, fluent clients and step reporters are all metaprogramming. This chapter shows how they work so you can build and debug them.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
