# Chapter 22: TypeScript fundamentals: setup, everyday types, functions, interfaces and type aliases, unions and narrowing, enums and their alternatives, and strict options.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg, ts

MODULE = ('🔷', 'TypeScript', 'ts', 'TypeScript from the first type to generics, advanced types, typed projects and test automation written in TypeScript.')

CODES = {
    'first': ts('''
// TypeScript is JavaScript plus types. The types are checked by tsc and then removed.
function lineTotal(price: number, qty: number): number {
  return price * qty;
}

const total = lineTotal(40, 3);
const wrong = lineTotal("40", 3);          // a string where a number is expected
const name: string = total;                // a number where a string is expected

console.log(total, wrong, name);
''', 'tsc finds the mistakes, Node.js runs the code anyway', errors=2),
    'tsconfig': show('''
{
  "compilerOptions": {
    "target": "es2024",            // which JavaScript features the output may use
    "module": "nodenext",          // how imports work: Node.js rules for ESM and CommonJS
    "strict": true,                // turn on every strict check, always do this
    "noUncheckedIndexedAccess": true,
    "noEmit": true,                // only type check, Node.js or a bundler runs the .ts files
    "allowImportingTsExtensions": true,
    "erasableSyntaxOnly": true,    // forbid syntax Node.js cannot simply strip, such as enum
    "types": ["node"]              // types for process, Buffer and friends from @types/node
  },
  "include": ["src", "tests"]
}
''', 'A modern tsconfig.json', lang='json', note='Explained below'),
    'everyday': ts('''
// Inference: no annotation needed when the value says it all
let retries = 3;                            // number
const browser = "chromium";                 // the literal type "chromium", because const never changes
const tags = ["smoke", "cart"];             // string[]

// Arrays, tuples, objects, optional and readonly
const timings: number[] = [840, 2310];
const pair: [string, number] = ["login", 840];
const user: { readonly id: number; name: string; email?: string } = { id: 7, name: "Asha" };

user.name = "Asha K";
user.id = 8;                                // readonly
retries = "three";                          // number only

// any switches checking off. unknown must be checked before use.
const fromApi: unknown = JSON.parse('{"status": 200}');
// fromApi.status;                          // error: 'fromApi' is of type 'unknown'
if (typeof fromApi === "object" && fromApi !== null && "status" in fromApi) console.log("status", fromApi.status);

console.log(browser, tags, timings, pair, user.email ?? "no email");
''', 'Everyday types, inference, readonly and unknown', errors=2),
    'functions': ts('''
// Parameters and returns, optional and default values, rest parameters
function greet(name: string, greeting = "Hello", punctuation?: string): string {
  return `${greeting}, ${name}${punctuation ?? "!"}`;
}
const sum = (...values: number[]): number => values.reduce((a, b) => a + b, 0);

// A function type, used for callbacks
type Matcher = (actual: string) => boolean;
const startsWith = (prefix: string): Matcher => actual => actual.startsWith(prefix);

// Overloads: one implementation, several typed call shapes
function find(id: number): { id: number };
function find(email: string): { email: string };
function find(key: number | string) {
  return typeof key === "number" ? { id: key } : { email: key };
}

// void for "returns nothing", never for "never returns"
function fail(message: string): never { throw new Error(message); }

console.log(greet("Asha"), greet("Ravi", "Hi", "."), sum(1, 2, 3), startsWith("ORD-")("ORD-7"));
console.log(find(7), find("asha@shop.test"));
greet();                                    // missing argument
sum(1, "2");                                // wrong type in the rest list
try { fail("stop"); } catch (e) { console.log((e as Error).message); }
''', 'Typing functions, callbacks and overloads', errors=2),
    'shapes': ts('''
// interface: a named object shape that can be extended and merged
interface TestResult {
  name: string;
  status: "passed" | "failed" | "skipped";
  durationMs: number;
}
interface RetriedResult extends TestResult {
  retries: number;
}

// type: a name for any type, including unions, tuples and intersections
type Browser = "chromium" | "firefox" | "webkit";
type WithBrowser = TestResult & { browser: Browser };
type ById = Record<string, TestResult>;            // an object with any string keys
type Timings = { [testName: string]: number };     // index signature, the same idea

const r: RetriedResult = { name: "checkout", status: "failed", durationMs: 2310, retries: 2 };
const w: WithBrowser = { name: "login", status: "passed", durationMs: 840, browser: "safari" };
const byId: ById = { t1: r };
const timings: Timings = { login: 840 };

console.log(r.retries, w.browser, Object.keys(byId), timings.login);
''', 'interface and type, extends and intersections', errors=1),
    'narrowing': ts('''
type ApiResult = { ok: true; data: string[] } | { ok: false; error: string; status: number };

function describe(r: ApiResult): string {
  if (r.ok) return `got ${r.data.length} items`;        // here TypeScript knows r has data
  return `failed with ${r.status}: ${r.error}`;          // and here that r has error and status
}

function formatId(id: string | number | null): string {
  if (id === null) return "none";                        // equality narrowing
  if (typeof id === "number") return `#${id.toFixed(0)}`; // typeof narrowing
  return id.toUpperCase();                               // only string is left
}

class TimeoutError extends Error {
  ms: number;
  constructor(ms: number) { super(`timeout after ${ms} ms`); this.ms = ms; }
}
function retryable(e: unknown): boolean {
  if (e instanceof TimeoutError) return e.ms < 30_000;  // instanceof narrowing
  if (e instanceof Error && "code" in e) return e.code === "ECONNRESET";   // in narrowing
  return false;
}

console.log(describe({ ok: true, data: ["a", "b"] }), "|", describe({ ok: false, error: "down", status: 503 }));
console.log(formatId(7), formatId("ord-7"), formatId(null), retryable(new TimeoutError(5000)));
''', 'Unions and narrowing'),
    'enums': ts('''
// enum creates real JavaScript, so Node.js cannot just strip it
enum Status { Passed = "passed", Failed = "failed" }

// The erasable alternative: a const object and a union type made from it
const Browser = { Chromium: "chromium", Firefox: "firefox", Webkit: "webkit" } as const;
type Browser = (typeof Browser)[keyof typeof Browser];   // "chromium" | "firefox" | "webkit"

function launch(b: Browser) { return `launching ${b}`; }
console.log(launch(Browser.Firefox), launch("webkit"), Status.Passed);
launch("edge");
''', 'enum against as const objects', errors=2, run=False, options={'erasableSyntaxOnly': True}),
    'strict': ts('''
const users = ["asha", "ravi"];
const third = users[2];                   // with noUncheckedIndexedAccess this is string | undefined
console.log(third.toUpperCase());          // could crash at run time, so tsc complains

function len(s) { return s.length; }       // noImplicitAny: s has no type

const config: { timeout?: number } = {};
const ms: number = config.timeout;         // strictNullChecks: it may be undefined
''', 'What strict mode catches', errors=3, run=False, options={'noUncheckedIndexedAccess': True}),
    'scenario': ts('''
import { readFileSync } from "node:fs";

interface Result { name: string; status: "passed" | "failed"; ms: number }

// JSON from a file or an API is unknown until it is checked
function isResult(x: unknown): x is Result {
  if (typeof x !== "object" || x === null) return false;
  const r = x as Record<string, unknown>;
  return typeof r.name === "string" && (r.status === "passed" || r.status === "failed") && typeof r.ms === "number";
}

const raw: unknown = JSON.parse(readFileSync("src/results.json", "utf8"));
if (!Array.isArray(raw)) throw new Error("expected a list of results");

const valid = raw.filter(isResult);                 // Result[] from here on
const rejected = raw.length - valid.length;
const failed = valid.filter(r => r.status === "failed").map(r => r.name);
const slowest = valid.toSorted((a, b) => b.ms - a.ms)[0];

console.log({ valid: valid.length, rejected, failed, slowest: slowest?.name });
''', 'Read untyped JSON safely', more={'src/results.json': '''
[
  { "name": "login", "status": "passed", "ms": 840 },
  { "name": "checkout", "status": "failed", "ms": 2310 },
  { "name": "search", "status": "pased", "ms": 120 },
  { "name": "profile", "status": "passed", "ms": "45" }
]
'''}),
}

PARTS = [
    part('why', '🔷', 'What TypeScript is and how it runs', '''
<h3>The proofreader before the printing press</h3>
<p>A small publisher prints a cookbook. Before the pages go to press, a proofreader reads them. She does not cook anything. She only sees that on page 40 it says &ldquo;bake for 180 minutes at 25 degrees&rdquo;, and circles it in red. Time and temperature have been swapped. If she had not read it, 2,000 copies would now be in the shops.</p>
<p>But she cannot stop anybody. If the printer presses the button in spite of the red circles, the machine prints everything exactly as it stands there. The machine does not read. It prints.</p>
<p><b>TypeScript</b> is JavaScript with such a proofreader. You write next to the values what they are supposed to be: this is a number, this is a text. These notes are called <b>types</b>. The program <code>tsc</code> reads everything and circles contradictions in red before anything runs. After that the notes are removed, and what remains is ordinary JavaScript.</p>
[[first]]
<p><code>lineTotal</code> wants two numbers. In line 7 somebody hands it the text &ldquo;40&rdquo;. In line 8 a number is to go into a variable for text. The proofreader finds both and gives the line, the column and the reason.</p>
<p>And now look at the second half of the output. Node.js runs the same file and prints three times 120. It has simply left the types out. This is the most important thing to understand at the beginning: types do not change what the program does. They are notes in the margin. If nobody reads them, they are of no use.</p>
<p>So there are always two steps. <code>tsc</code> checks, Node.js or a build tool runs. Newer versions of Node.js can start <code>.ts</code> files directly, by cutting out the types. In your editor the proofreader reads along while you type, and that is where you will meet her most often.</p>
[[tsconfig]]
<p>This file tells her how strict to be. You do not need to understand each line today. <code>strict</code> is the most important one, and it is always on. <code>noEmit</code> says: only check, do not produce any files. <code>erasableSyntaxOnly</code> forbids the few parts of TypeScript that cannot simply be cut out. You will meet one of them later in this chapter.</p>
<div class="tip">Playwright, Vitest, Jest (with a transform), Cypress and WebdriverIO all accept TypeScript tests. Most new automation projects are written in TypeScript because locators, fixtures and API responses become typed and the editor completes them.</div>
<p class="key">TypeScript checks before the program runs and is then removed. Types do not change what the program does, so tsc must run in the editor and in the build.</p>
<p>The advantage grows with the size. In a file with twenty lines you see everything yourself. In a project with 300 files, somebody changes a function, and the proofreader lists all 41 places that no longer fit.</p>
''', qa=['Playwright', 'Cypress', 'WebdriverIO'], qa_why='Most modern automation frameworks are written and used in TypeScript.',
        kw=['TypeScript', 'tsc', 'type annotation', 'type erasure', 'type stripping', 'tsconfig.json', 'strict', 'noEmit', 'erasableSyntaxOnly', '@types/node', 'tsx']),
    part('everyday', '🧱', 'Everyday types', '''
<h3>Labels on the jars</h3>
<p>In a kitchen with many cooks there are labels on the jars: sugar, salt, flour. Nobody sticks a label on the salt cellar in their hand, because everybody can see what it is. Labels belong where one person puts something down and another picks it up.</p>
<p>It is the same with types. When you write <code>let retries = 3</code>, TypeScript sees by itself that it is a number. This is called <b>inference</b>: the type is worked out from the value. You write it down where a value comes in from outside, at the inputs of functions, and with empty containers.</p>
[[everyday]]
<p>The first three lines get by without labels. There is a subtle difference between <code>let</code> and <code>const</code>. For <code>browser</code> TypeScript does not remember &ldquo;some text&rdquo; but exactly the text &ldquo;chromium&rdquo;, as a <code>const</code> can never be anything else.</p>
<p>Then come shapes with labels. <code>number[]</code> is a list of numbers. <code>[string, number]</code> is a pair with fixed places, first a text and then a number. This is called a <b>tuple</b>. An object has its fields described one by one. The question mark in <code>email?</code> means that this field may be missing. <code>readonly</code> means that it may be read but not altered.</p>
<p>The proofreader circles two things: the <code>id</code> is to be changed although it is <code>readonly</code>, and a text is to go into <code>retries</code>.</p>
<h3>The jar without a label</h3>
<p>Sometimes something comes in from outside, and nobody knows what it is. A sensible cook smells it before putting it in the soup. A careless one simply tips it in.</p>
<p>For this there are two types with very different characters. <code>any</code> means: do not check anything here. That is the careless cook. <code>unknown</code> means: I do not know what this is, so nobody may use it before having had a look. At the end of the example you see how it is done. Is it an object. Is it not <code>null</code>. Does it have a field <code>status</code>. Only then may you read it.</p>
<div class="tw"><table class="jt"><tr><th>Type</th><th>Use it for</th></tr>
<tr><td><code>string number boolean bigint symbol</code></td><td>the primitive values</td></tr>
<tr><td><code>null undefined</code></td><td>"no value", checked strictly with <code>strict</code></td></tr>
<tr><td><code>string[]</code> or <code>Array&lt;string&gt;</code></td><td>lists of one type</td></tr>
<tr><td><code>[string, number]</code></td><td>tuples: fixed positions</td></tr>
<tr><td><code>"a" | "b"</code></td><td>literal unions: a fixed set of allowed values</td></tr>
<tr><td><code>unknown</code></td><td>outside data: you must check it before use</td></tr>
<tr><td><code>any</code></td><td>switches checking off, avoid it</td></tr>
<tr><td><code>never</code></td><td>a value that cannot exist, such as the return of a function that always throws</td></tr>
</table></div>
<p class="key">Let TypeScript work out what is obvious, and write types where values arrive from outside. Take unknown for unknown data and never any, since any switches the check off.</p>
<p><code>any</code> is catching, too. A value that comes from an <code>any</code> is itself an <code>any</code>. One such jar at the entrance, and half of the kitchen cooks without labels.</p>
''', qa=True, qa_why='Typed test data and typed API responses catch typos in field names before a test even starts.',
        kw=['type inference', 'string', 'number', 'boolean', 'array type', 'tuple', 'object type', 'optional property', 'readonly', 'literal type', 'unknown', 'any', 'never', 'const inference']),
    part('functions', '🧩', 'Functions', '''
<h3>The order form of the carpenter</h3>
<p>A carpenter has a form for window frames. Width and height must be filled in. &ldquo;Colour&rdquo; has a printed remark: if nothing is given, white. &ldquo;Special wishes&rdquo; may stay empty. And at the bottom stands what you will get: one frame. If somebody forgets the width, he does not begin to saw. He sends the form back.</p>
<p>The first line of a function is such a form. For each input it says what belongs there, and at the end what comes out.</p>
[[functions]]
<p><code>greet</code> has all three kinds. The name is required. The greeting has a default, <code>"Hello"</code>, and from that the type follows as well. The third with the question mark may be left out. After the bracket stands <code>: string</code>, the promise about the result.</p>
<p><code>sum</code> takes as many numbers as you like and collects them in a list. <code>startsWith</code> is a function that builds another one. The type <code>Matcher</code> describes what this looks like: one text in, yes or no out. Such types are useful for <b>callbacks</b>, functions that you hand over to be called later.</p>
<p><b>Overloads</b> are for a special case. If you give <code>find</code> a number, you get an object with <code>id</code>. If you give it a text, you get one with <code>email</code>. The two upper lines describe this for the outside, the third does the work. It is like a counter at which you show either your number or your name and get something suitable in each case.</p>
<p><code>void</code> says that nothing useful comes back. <code>never</code> says that nothing comes back at all, for the function always throws an error.</p>
<p>The two red circles: <code>greet()</code> without a name, and a text among the numbers in <code>sum</code>. Notice that the call itself is circled, exactly at the place where you made the mistake. In pure JavaScript you would have got &ldquo;Hello, undefined!&rdquo; and would have wondered.</p>
<p class="key">Write types for the inputs of every function, and for public ones the output too. A question mark means may be missing, a default gives type and value at once.</p>
''', kw=['function types', 'parameter types', 'return type', 'optional parameter', 'default parameter', 'rest parameter', 'overloads', 'void', 'never', 'callback type', 'type assertion', 'as']),
    part('shapes', '📐', 'interface and type', '''
<h3>The outline on the tool wall</h3>
<p>In some workshops the outlines of the tools are painted on the wall. Here hangs the hammer, there the saw. You see at a glance what belongs where, and also what is missing. Whether the hammer has a red or a blue handle does not matter. If it fits the outline, it may hang there.</p>
<p>In TypeScript an <b>interface</b> is such an outline. It says which fields an object must have and of what kind they are. When comparing, only the shape counts and not the name or the origin. If something has all the fields, it fits.</p>
[[shapes]]
<p><code>TestResult</code> describes a test result with name, status and duration. For the status only three words are allowed, and this is one of the nicest things in TypeScript. Instead of &ldquo;some text&rdquo; you say &ldquo;one of these three&rdquo;, and a typing mistake is noticed at once.</p>
<p><code>RetriedResult</code> takes everything over and adds a field. That is <code>extends</code>.</p>
<p>The second way is called <b>type</b>. It gives a name to anything at all, not only to objects. <code>Browser</code> is a choice of three words. <code>WithBrowser</code> combines two outlines with <code>&amp;</code>: it must fit both. <code>Record&lt;string, TestResult&gt;</code> is a register: any names, and behind each one a result.</p>
<p>The proofreader finds &ldquo;safari&rdquo;. The list has only chromium, firefox and webkit. That is a real mistake, by the way, which happens easily, because WebKit is the engine inside Safari.</p>
<p>Whether to take <code>interface</code> or <code>type</code> is something teams like to argue about. For the shape of objects both are fine. An interface can be extended later in another place. A <code>type</code> can do unions and combinations. Agree on one for objects and move on.</p>
<p class="key">An interface or a type describes the outline of an object. What counts is whether the fields fit. Use fixed words instead of any text where only a few are allowed.</p>
''', qa=True, qa_why='Interfaces describe API responses, test data and page object options in typed test projects.',
        kw=['interface', 'type alias', 'extends', 'intersection', '&', 'Record', 'index signature', 'declaration merging', 'object shape']),
    part('narrowing', '🔍', 'Unions and narrowing', '''
<h3>Letter or parcel</h3>
<p>A postman takes something out of his bag. It is either a letter or a parcel. As long as he does not know which, he can do only what is possible with both: look at the address. As soon as he has felt that it is a parcel, he knows: it does not fit through the slot, I have to ring.</p>
<p>A type such as <code>string | number</code> means &ldquo;one of the two&rdquo; and is called a <b>union</b>. As long as it is open, TypeScript allows only what works with both. If you check, it learns along with you. Within the branch it knows exactly what it has before it. This is called <b>narrowing</b>.</p>
[[narrowing]]
<p><code>formatId</code> shows it step by step. The input can be text, a number or <code>null</code>. First <code>null</code> is dealt with. After this line it is out of the question. Then numbers are dealt with. What remains in the last line can only be text, and so <code>toUpperCase</code> is allowed there. You do not have to tell TypeScript this. It follows your logic.</p>
<p><code>retryable</code> shows further ways of feeling the parcel: <code>instanceof</code> asks which class an error comes from, and <code>in</code> asks whether a field exists.</p>
<p>The best way stands at the top. <code>ApiResult</code> consists of two shapes that share a field <code>ok</code>. In one it is always <code>true</code>, in the other always <code>false</code>. If you check it, everything is clear: with <code>true</code> there are data, with <code>false</code> there are an error and a status. Nobody can by mistake read the data of a failed request.</p>
<div class="note">A union of objects with a common literal field, such as <code>ok: true</code> or <code>ok: false</code>, is a <b>discriminated union</b>. It is the best way to type API results, test outcomes and state machines, and {{ch:ts-advanced}} makes it exhaustive.</div>
<p class="key">A union says one of these. Check with typeof, in, instanceof or a common field, and in each branch TypeScript knows which one it is.</p>
<p>Compare this with a shape where everything is optional: <code>{ data?, error?, status? }</code>. There, nonsense would be possible, such as both data and an error, or neither. With the union such states cannot even be written down.</p>
''', qa=True, qa_why='API responses are usually "success or error", which discriminated unions model exactly.',
        kw=['union type', 'narrowing', 'typeof', 'instanceof', 'in operator', 'equality narrowing', 'discriminated union', 'control flow analysis', 'type guard']),
    part('enums', '🏷️', 'Enums and their modern alternative', '''
<h3>The menu with three soups</h3>
<p>In a small restaurant there are three soups. The waiter does not write &ldquo;something with tomato&rdquo; on his pad but one of three abbreviations that the kitchen knows. If he writes a fourth, the cook comes out and asks.</p>
<p>For a fixed set of values many languages have an <b>enum</b>, a list with names. TypeScript has it too. But it has a drawback that goes back to the very beginning of this chapter. An enum is not a note in the margin. It produces real code. If you simply cut out the types, something is missing afterwards. That is why Node.js cannot run such a file directly, and why the check in our configuration forbids it.</p>
[[enums]]
<p>The first red circle is about <code>enum Status</code>. The second is about &ldquo;edge&rdquo;, a browser that is not on the menu.</p>
<p>In between stands the modern way. <code>Browser</code> is an ordinary object with three entries. <code>as const</code> says: these values are fixed, not just some text. The line below it looks strange and is worth reading slowly from the inside out. <code>typeof Browser</code> is the shape of the object. <code>keyof</code> gives its keys. And the whole thing says: any of the values that stand behind these keys. So the type becomes &ldquo;chromium&rdquo; or &ldquo;firefox&rdquo; or &ldquo;webkit&rdquo;.</p>
<p>That the object and the type have the same name is allowed, since one lives in the program and the other only in the margin.</p>
<p>The gain: you may write <code>Browser.Firefox</code>, and the editor completes it. But you may also simply write <code>"webkit"</code>. If a fourth browser is added, you write it in one place, and both know about it.</p>
<p class="key">Instead of an enum take an object with as const and a type made of its values. It stays ordinary JavaScript and accepts names and texts.</p>
<p>If you need only the type and not the object, it is even shorter: <code>type Browser = "chromium" | "firefox" | "webkit"</code>. In everyday life this is enough most of the time.</p>
''', kw=['enum', 'const enum', 'as const', 'keyof typeof', 'erasableSyntaxOnly', 'literal union', 'string enum']),
    part('strict', '🛡️', 'Strict options', '''
<h3>The ladder with a missing rung</h3>
<p>A painter climbs a ladder every day without looking. If one rung is missing, it is discovered at the worst possible moment. A careful colleague checks each rung in the morning before anybody goes up. It costs him two minutes, and some find it a nuisance.</p>
<p><code>strict</code> is this colleague. It is a bundle of checks, and two of them find most of the mistakes. The first is about things that may be missing. The second is about things of which nobody has said what they are.</p>
[[strict]]
<p>Three red circles. In the first the list has two names, and somebody reads the third. In JavaScript this gives <code>undefined</code>, and <code>undefined.toUpperCase()</code> crashes. The switch <code>noUncheckedIndexedAccess</code> reminds you that behind every number in square brackets there may be nothing.</p>
<p>In the second an input has no type. TypeScript does not guess, it asks. In the third the field <code>timeout</code> may be missing but is to go into a variable that needs a number.</p>
<p>How do you answer the proofreader. Not by silencing her, but by saying what should happen in that case. <code>config.timeout ?? 5000</code>: if it is missing, take 5,000. Or <code>if (!third) return</code>. The question &ldquo;what if there is nothing&rdquo; would have come up in any case. Now it comes on your screen and not at a customer&rsquo;s.</p>
<div class="warn">A project without <code>strict</code> lets most of these bugs through, so TypeScript gives a false sense of safety. Turn it on from day one. When moving an old JavaScript project, turn on <code>checkJs</code> and fix files one folder at a time ({{ch:ts-projects}}).</div>
<p class="key">Turn strict on from the first day. It asks what should happen if something is missing, and it does not accept values without a type.</p>
<p>There is a tempting short cut: an exclamation mark after a value, <code>third!</code>. It means &ldquo;trust me, there is something&rdquo;. Sometimes that is true. But each exclamation mark is a rung that you have promised to be there without looking.</p>
''', qa=True, qa_why='Strict null checks catch the "cannot read properties of undefined" errors that make tests crash.',
        kw=['strict', 'strictNullChecks', 'noImplicitAny', 'noUncheckedIndexedAccess', 'exactOptionalPropertyTypes', 'tsconfig options', 'undefined', 'null']),
    part('scenario', '🎬', 'Real world scenario: typed results from untyped JSON', '''
<h3>The delivery note is only a piece of paper</h3>
<p>On the delivery note it says: 40 boxes of apples, grade one. The warehouseman could sign and put the boxes in the store. An experienced one opens a few. In one there are pears. The note was all right. It was just that nobody had compared it with the contents.</p>
<div class="scenario"><b>The situation</b>A dashboard script reads test results from a JSON file written by another tool. Some rows have typos such as "pased" or a duration stored as a string.</div>
<p><code>JSON.parse</code> returns something of which TypeScript knows nothing. You could write <code>as Result[]</code> behind it, and the red circles would be gone. That is signing the delivery note without opening a box. TypeScript believes you, and in the middle of the report everything falls apart.</p>
[[scenario]]
<p>The function <code>isResult</code> opens each box. Is it an object. Is the name a text. Is the status one of the two allowed words. Is the duration a number. The special thing is the promise in the first line, <code>x is Result</code>. It says to TypeScript: if this function returns true, you may treat the thing as a <code>Result</code> from now on. This is called a <b>type predicate</b>.</p>
<p>After <code>raw.filter(isResult)</code> the list is properly typed. The editor completes <code>ms</code> and <code>status</code>, and typing mistakes are noticed.</p>
<p>Two of the four rows are rejected. In one it says &ldquo;pased&rdquo;, in the other the duration is a text. They are counted and not swallowed. In the report stands <code>rejected: 2</code>, and somebody can look after the program that writes this file.</p>
<h3>A second example: the seed bank of Svaneti</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ketevan and Levan collect seeds of old kinds of wheat in the valleys of Svaneti in Georgia. For each sample there is an entry: village, height above sea level, year, number of grains, and the temperature of storage. Four people enter data, and a program prints a list each spring of what has to be sown again.</p>
<p>In the third year something is missing. The wheat from one village at 2,000 metres is not on the list, although it is nine years old. Levan searches in the program. The rule is simple: older than eight years means sow. He finds nothing.</p>
<p>Ketevan opens the file itself. In the entry it says <code>"year": "2017 "</code>, a text with a space behind it. In another the height is &ldquo;2100 m&rdquo;. The program had calculated with it, had got <code>NaN</code>, and <code>NaN</code> is never greater than eight. No error, no message, only a line that was missing.</p>
<p>Levan rewrites it in TypeScript. He describes a sample as an outline: the village is text, the year a number, the temperature a number or missing. When he switches on <code>strict</code>, eleven red circles appear. Nine are trifles. One is a place that had assumed that there is always a temperature, and for 40 samples there is none. In the old report 0 degrees had stood there.</p>
<p>But he does not leave it at that. Types alone would not have helped with the file, as it comes from outside. So he writes a check for each entry. On the first run it rejects 23 out of 612. Ketevan spends an evening with the four people and the 23 slips of paper. Then the check is built into the input form, and you can no longer save &ldquo;2100 m&rdquo; at all.</p>
<p>In April they sow. The wheat from the village at the top is there.</p>
<h3>A wrong belief: if it compiles, it is right</h3>
<p>The proofreader checks whether time and temperature have been swapped. Whether the cake tastes good she does not know. A function <code>lineTotal</code> that adds instead of multiplying passes without a red circle, because numbers go in and a number comes out. Types take a whole class of mistakes off your hands. Tests are needed for the rest.</p>
<p class="key">Data from outside must be checked while the program runs. A type predicate checks and at the same time tells TypeScript what it is from then on.</p>
<h3>What you should take with you</h3>
<p>The proofreader reads before printing, and the machine prints regardless. Put labels where things change hands. A function is a form with required and optional boxes. An outline decides by shape. If it could be a letter or a parcel, feel it first. A small menu is better than any text at all. Have the rungs checked, and open a few boxes even when the delivery note looks good.</p>
<p>Something for today: take a JavaScript file of your own, rename a copy to <code>.ts</code> and have it checked with <code>strict</code>. Do not repair anything yet. Read the red circles one after the other, and for each write down whether it is only a missing note or whether something could really happen there.</p>
''', qa=True, kw=['unknown', 'JSON.parse', 'type predicate', 'is', 'runtime validation', 'type guard', 'filter', 'test results']),
]

INFO = {'title': 'Types that catch bugs early', 'panels': [
    panel([['e', '🔷'], ['t', 'price: number', {'b': 1}]], 'Annotate', 'Say what a value must be.', 'tsc checks, Node.js runs.'),
    panel([['e', '🧠'], ['t', 'let n = 3 // number', {'b': 1}]], 'Infer', 'Most types come for free.', 'Annotate inputs and APIs.'),
    panel([['e', '🔍'], ['t', 'if (r.ok) …', {'b': 1}]], 'Narrow', 'Check, then use.', 'Each branch knows the type.'),
    panel([['e', '🛡️'], ['t', '"strict": true', {'b': 1}]], 'Be strict', 'Handle undefined and null.', 'No silent any.')],
    'remember': 'Turn on strict, annotate inputs, let the rest be inferred, treat outside data as unknown and narrow before you use it.'}

REAL = [
    ['🎭', 'A Playwright team', 'Moved its tests to TypeScript and found 14 typos in locator option names and fixture names on the first tsc run, all of them silent bugs.'],
    ['🧾', 'A billing API', 'Typed its response as a discriminated union of success and error. The client code could no longer read data from an error by mistake.'],
    ['🧪', 'A test data tool', 'Treats every CSV and JSON input as unknown and checks it with type predicates, so a typo in a data file is reported with its row number.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter starts TypeScript: how it runs, everyday types, functions, interfaces and types, unions and narrowing, enums and strict options.',
        'यह अध्याय TypeScript शुरू करता है: यह कैसे चलता है, रोज़ के types, functions, interfaces और types, unions और narrowing, enums और strict options।',
        'ಈ ಅಧ್ಯಾಯ TypeScript ಆರಂಭಿಸುತ್ತದೆ: types, functions, interfaces, unions, narrowing, enums ಮತ್ತು strict options.',
        'ଏହି ଅଧ୍ୟାୟ TypeScript ଆରମ୍ଭ କରେ: types, functions, interfaces, unions, narrowing, enums ଓ strict options।',
        'يبدأ هذا الفصل TypeScript: كيف يعمل والأنواع اليومية والدوال والواجهات والاتحادات والتضييق والتعدادات والخيارات الصارمة.',
        'Dieses Kapitel startet TypeScript: wie es läuft, Alltagstypen, Funktionen, Interfaces, Unions, Narrowing, Enums und strikte Optionen.'),
    say('why', 'What TypeScript is', 'TypeScript adds types to JavaScript. tsc checks them and then they are erased. Node runs ts files by stripping types, without checking them.',
        'TypeScript JavaScript में types जोड़ता है। tsc उन्हें जांचता है फिर वे हट जाते हैं। Node बिना जांचे types हटाकर ts files चलाता है।',
        'TypeScript JavaScript ಗೆ types ಸೇರಿಸುತ್ತದೆ. tsc ಪರಿಶೀಲಿಸುತ್ತದೆ, ನಂತರ ತೆಗೆಯಲಾಗುತ್ತದೆ.',
        'TypeScript JavaScript ରେ types ଯୋଡ଼େ। tsc ଯାଞ୍ଚ କରେ, ତାପରେ ହଟିଯାଏ।',
        'تضيف TypeScript الأنواع إلى JavaScript، ويتحقق منها tsc ثم تُزال. يشغل Node ملفات ts بإزالة الأنواع دون فحصها.',
        'TypeScript ergänzt JavaScript um Typen. tsc prüft sie, dann werden sie entfernt. Node führt ts-Dateien ohne Prüfung aus.'),
    say('everyday', 'Everyday types', 'TypeScript infers most types. Use readonly, optional properties and tuples, treat outside data as unknown and avoid any.',
        'TypeScript ज़्यादातर types खुद समझ लेता है। readonly, optional properties और tuples इस्तेमाल करें, बाहर का data unknown मानें।',
        'TypeScript ಹೆಚ್ಚಿನ types ಊಹಿಸುತ್ತದೆ. readonly, optional, tuples ಬಳಸಿ, ಹೊರಗಿನ data unknown.',
        'TypeScript ଅଧିକାଂଶ types ଅନୁମାନ କରେ। readonly, optional, tuples ବ୍ୟବହାର କରନ୍ତୁ, ବାହାର data unknown।',
        'تستنتج TypeScript أغلب الأنواع. استخدم readonly والخصائص الاختيارية والصفوف، واعتبر البيانات الخارجية unknown وتجنب any.',
        'TypeScript leitet die meisten Typen ab. Nutze readonly, optionale Felder und Tupel, behandle externe Daten als unknown.'),
    say('functions', 'Functions', 'Type the parameters, use optional and default values, describe callbacks with function types, and use overloads for several call shapes.',
        'Parameters को type दें, optional और default values इस्तेमाल करें, callbacks के लिए function types और कई रूपों के लिए overloads।',
        'Parameters ಗೆ type ಕೊಡಿ, callbacks ಗೆ function types, ಅನೇಕ ರೂಪಗಳಿಗೆ overloads.',
        'Parameters କୁ type ଦିଅନ୍ତୁ, callbacks ପାଇଁ function types, ଅନେକ ରୂପ ପାଇଁ overloads।',
        'حدد أنواع المعاملات واستخدم القيم الاختيارية والافتراضية، وصف الاستدعاءات الراجعة بأنواع الدوال، واستخدم التحميل الزائد لأشكال متعددة.',
        'Typisiere Parameter, nutze optionale und Standardwerte, beschreibe Callbacks mit Funktionstypen und Overloads.'),
    say('shapes', 'interface and type', 'interface names an object shape and can be extended. type can name anything, including unions and intersections.',
        'interface object का आकार बताता है और extend हो सकता है। type कुछ भी नाम दे सकता है, unions और intersections भी।',
        'interface object ಆಕಾರ ಹೆಸರಿಸುತ್ತದೆ, extend ಆಗುತ್ತದೆ. type ಯಾವುದನ್ನೂ ಹೆಸರಿಸಬಹುದು.',
        'interface object ଆକାର ନାମ ଦିଏ, extend ହୁଏ। type ଯାହା ବି ନାମ ଦେଇପାରେ।',
        'تسمي interface شكل كائن ويمكن توسيعها، ويمكن لـ type تسمية أي شيء بما فيه الاتحادات والتقاطعات.',
        'interface benennt eine Objektform und lässt sich erweitern. type kann alles benennen, auch Unions.'),
    say('narrowing', 'Narrowing', 'A union means one of several types. Narrow it with typeof, instanceof, in, equality or a shared literal field, and each branch knows the exact type.',
        'Union का मतलब कई में से एक type। typeof, instanceof, in, equality या literal field से narrow करें।',
        'Union ಎಂದರೆ ಹಲವು types ನಲ್ಲಿ ಒಂದು. typeof, instanceof, in ಮೂಲಕ narrow ಮಾಡಿ.',
        'Union ମାନେ ଅନେକ types ମଧ୍ୟରୁ ଗୋଟିଏ। typeof, instanceof, in ରେ narrow କରନ୍ତୁ।',
        'الاتحاد يعني نوعًا من عدة أنواع. ضيّقه بـ typeof أو instanceof أو in أو المساواة أو حقل حرفي مشترك.',
        'Eine Union ist einer von mehreren Typen. Grenze sie mit typeof, instanceof, in oder einem Literalfeld ein.'),
    say('enums', 'Enums', 'An enum creates real code, so Node cannot strip it. Use a const object with as const and a union type made from its values.',
        'Enum असली code बनाता है, इसलिए Node उसे हटा नहीं सकता। as const object और उसके values से बना union type इस्तेमाल करें।',
        'Enum ನಿಜವಾದ code ಮಾಡುತ್ತದೆ. as const object ಮತ್ತು union type ಬಳಸಿ.',
        'Enum ପ୍ରକୃତ code କରେ। as const object ଓ union type ବ୍ୟବହାର କରନ୍ତୁ।',
        'ينشئ enum شيفرة حقيقية فلا يستطيع Node إزالته. استخدم كائنًا ثابتًا بـ as const ونوع اتحاد من قيمه.',
        'Ein enum erzeugt echten Code, Node kann es nicht entfernen. Nutze ein Objekt mit as const und eine Union.'),
    say('strict', 'Strict mode', 'strict turns on null checks and no implicit any. noUncheckedIndexedAccess also treats array reads as possibly undefined.',
        'strict null checks और no implicit any चालू करता है। noUncheckedIndexedAccess array reads को भी undefined मान सकता है।',
        'strict null checks ಮತ್ತು no implicit any ಆನ್ ಮಾಡುತ್ತದೆ.',
        'strict null checks ଓ no implicit any ଚାଲୁ କରେ।',
        'يشغل strict فحوص null ومنع any الضمني، ويجعل noUncheckedIndexedAccess قراءة المصفوفة قد تكون undefined.',
        'strict aktiviert Null-Prüfungen und verbietet implizites any. noUncheckedIndexedAccess macht Array-Zugriffe vorsichtig.'),
    say('scenario', 'Scenario', 'JSON is unknown until it is checked. A type predicate checks each row at run time and gives TypeScript the type, so bad rows are counted.',
        'JSON जांचने तक unknown है। Type predicate हर row को run time पर जांचता है और TypeScript को type देता है।',
        'JSON ಪರಿಶೀಲಿಸುವವರೆಗೆ unknown. Type predicate ಪ್ರತಿ row ಪರಿಶೀಲಿಸುತ್ತದೆ.',
        'JSON ଯାଞ୍ଚ ପର୍ଯ୍ୟନ୍ତ unknown। Type predicate ପ୍ରତି row ଯାଞ୍ଚ କରେ।',
        'يبقى JSON مجهولًا حتى يُفحص. يفحص مسند النوع كل صف وقت التشغيل ويخبر TypeScript بالنوع، فتُعد الصفوف السيئة.',
        'JSON ist unknown, bis es geprüft ist. Ein Typprädikat prüft jede Zeile und gibt TypeScript den Typ.'),
    say('practice', 'Hands-on', 'Practise a type guard, a function that handles a union, an as const lookup and safe reads with defaults.',
        'Type guard, union संभालने वाला function, as const lookup और defaults के साथ safe reads का अभ्यास करें।',
        'Type guard, union function, as const lookup ಮತ್ತು safe reads ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Type guard, union function, as const lookup ଓ safe reads ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على حارس نوع ودالة تعالج اتحادًا وجدول بحث بـ as const وقراءات آمنة بقيم افتراضية.',
        'Übe einen Type Guard, eine Funktion für Unions, ein as-const-Lookup und sichere Zugriffe mit Standardwerten.'),
]

QUIZ = [
    quiz('e', 'What happens to TypeScript types when the code runs?', ['They are erased, it runs as JavaScript', 'They are checked again', 'They make it faster', 'They are sent to the browser'], 0, 'Erasure.', 'Types exist only for tsc and your editor.'),
    quiz('e', 'Which type must be checked before you can use its properties?', ['unknown', 'any', 'string', 'object'], 0, 'Safe outside data.', 'any lets you do anything, which hides bugs.'),
    quiz('e', 'What does email?: string mean in an object type?', ['email may be missing', 'email is a string or a number', 'email is readonly', 'email is required'], 0, 'Optional.', 'Its type when read is string | undefined.'),
    quiz('m', 'Node.js runs a .ts file that has type errors. What happens?', ['It runs, Node.js strips types without checking them', 'It refuses to run', 'It fixes the errors', 'It prints the errors and stops'], 0, 'Strip only.', 'Run tsc in the editor and in CI to catch errors.'),
    quiz('m', 'What is the type of const browser = "chromium"?', ['The literal type "chromium"', 'string', 'any', 'unknown'], 0, 'const never changes.', 'let browser = "chromium" would be string.'),
    quiz('m', 'Which can type a union like "a" | "b"?', ['type', 'interface', 'Both', 'Neither'], 0, 'Type aliases name anything.', 'Interfaces describe object shapes only.'),
    quiz('m', 'After if (typeof id === "number") return …, what is id below it if it was string | number?', ['string', 'number', 'never', 'unknown'], 0, 'Control flow narrowing.', 'The number case has already returned.'),
    quiz('h', 'Why does erasableSyntaxOnly reject enum?', ['enum creates run time code, so stripping types would break it', 'enum is deprecated', 'enum is slow', 'enum needs classes'], 0, 'Not just a type.', 'Namespaces and parameter properties are rejected for the same reason.'),
    quiz('h', 'With noUncheckedIndexedAccess, what is the type of names[0] for names: string[]?', ['string | undefined', 'string', 'never', 'any'], 0, 'The list may be empty.', 'You must check it before calling string methods.'),
    quiz('h', 'What does a return type of x is Result do?', ['Tells TypeScript that x is a Result when the function returns true', 'Converts x to Result', 'Throws if x is not a Result', 'Nothing at run time or compile time'], 0, 'Type predicate.', 'Used with filter, it narrows the whole array.'),
    quiz('x', 'Which statement about overloads is true?', ['Callers see only the overload signatures, not the implementation signature', 'Each overload has its own body', 'Overloads run in order', 'They are erased at compile time and then fail'], 0, 'One body.', 'The implementation must handle every overload.'),
    quiz('x', 'What does the never return type say about fail(message)?', ['It never returns normally, it always throws or loops', 'It returns undefined', 'It returns nothing useful', 'It is unused'], 0, 'Unreachable end.', 'Code after a call to it is unreachable.'),
]

CALC = [
    calc('e', 'The first example has two wrong lines. How many type errors does tsc report?', '2', 'One per mistake.', ['A string passed as a number, and a number stored in a string.']),
    calc('e', 'How many values does the type "chromium" | "firefox" | "webkit" allow?', '3', 'Count the literals.', ['Three browsers.']),
    calc('m', 'A tuple [string, number, boolean] has what length?', '3', 'Fixed positions.', ['Exactly three elements.']),
    calc('m', 'In the scenario, 4 rows were read. One has the status "pased" and one has ms "45". How many rows are valid?', '2', 'Both broken rows fail.', ['<span class="eq">4 − 2 = 2</span>']),
    calc('m', 'A type has 5 properties and 2 are optional. How many must every object provide?', '3', 'Required ones.', ['<span class="eq">5 − 2 = 3</span>']),
    calc('h', 'type A = "a" | "b" and type B = "x" | "y" | "z". How many combinations does the template type `${A}-${B}` allow?', '6', 'Every pairing.', ['<span class="eq">2 × 3 = 6</span>']),
    calc('h', 'A project turns on strict and tsc reports 120 errors. A team fixes 15 a day. How many days?', '8', 'Divide.', ['<span class="eq">120 ÷ 15 = 8</span>']),
    calc('x', 'How many of string, number, boolean, null, undefined remain after if (x == null) return, starting from all five?', '3', '== null removes both.', ['null and undefined are removed by == null.', 'string, number and boolean remain.']),
]

EX = [
    ex('isorder', 'e', 'A type guard', '<p>TypeScript guards are plain functions at run time. Write <code>isOrder(x)</code> that returns true only for objects with a string <code>id</code> and a number <code>total</code>. In TypeScript its signature would be <code>(x: unknown): x is Order</code>.</p>',
       'function isOrder(x) {\n  \n}\n',
       [('isOrder({ id: "ORD-1", total: 40 })', True), ('isOrder({ id: 1, total: 40 })', False), ('isOrder({ id: "ORD-1" })', False), ('isOrder(null)', False), ('isOrder("ORD-1")', False)],
       'function isOrder(x) {\n  return typeof x === "object" && x !== null && typeof x.id === "string" && typeof x.total === "number";\n}', hint='Check for null separately, because <code>typeof null</code> is "object".', why='The same checks narrow an unknown value in TypeScript.'),
    ex('describe', 'm', 'Handle a union', '<p>Write <code>describe(r)</code> for results shaped like <code>{ ok: true, data }</code> or <code>{ ok: false, status, error }</code>. Return "N items" for success, where N is the length of data, and "STATUS: ERROR" for failure.</p>',
       'function describe(r) {\n  \n}\n',
       [('describe({ ok: true, data: [1, 2, 3] })', '3 items'), ('describe({ ok: false, status: 503, error: "down" })', '503: down'), ('describe({ ok: true, data: [] })', '0 items')],
       'function describe(r) {\n  return r.ok ? `${r.data.length} items` : `${r.status}: ${r.error}`;\n}', hint='Check <code>r.ok</code> first, the same way TypeScript narrows a discriminated union.', why='In TypeScript, reading r.data in the failure branch would be a compile error.'),
    ex('browsers', 'h', 'An as const lookup', '<p>Write <code>BROWSERS</code> as a frozen object <code>{ Chromium: "chromium", Firefox: "firefox", Webkit: "webkit" }</code> and <code>isBrowser(name)</code> that returns true only for one of its values.</p>',
       'const BROWSERS = {};\nfunction isBrowser(name) {\n  \n}\n',
       [('isBrowser("firefox")', True), ('isBrowser("edge")', False), ('isBrowser("Chromium")', False), ('Object.isFrozen(BROWSERS) && BROWSERS.Webkit', 'webkit')],
       'const BROWSERS = Object.freeze({ Chromium: "chromium", Firefox: "firefox", Webkit: "webkit" });\nfunction isBrowser(name) {\n  return Object.values(BROWSERS).includes(name);\n}', hint='<code>Object.values</code> gives the list of allowed strings.', why='In TypeScript, as const plus this check gives a value of type Browser after the if.'),
    ex('safeget', 'x', 'Safe reads with defaults', '<p>With <code>noUncheckedIndexedAccess</code>, every read may be undefined. Write <code>at(list, index, fallback)</code> that returns the element, counting from the end for negative indexes, or <code>fallback</code> when it is missing. Keep real values such as 0 and "".</p>',
       'function at(list, index, fallback) {\n  \n}\n',
       [('at([10, 20, 30], 1, -1)', 20), ('at([10, 20, 30], -1, -1)', 30), ('at([10, 20], 5, -1)', -1), ('at([0, ""], 1, "x")', ''), ('at([0], 0, 9)', 0), ('at([], -1, "none")', 'none')],
       'function at(list, index, fallback) {\n  return list.at(index) ?? fallback;\n}', hint='<code>Array.prototype.at</code> handles negative indexes, and <code>??</code> only replaces undefined and null.', why='With || instead of ??, the 0 and "" cases would wrongly return the fallback.'),
]

T = {
    'slug': 'ts-basics', 'title': 'TypeScript fundamentals', 'short': 'TypeScript basics', 'emoji': '🔷', 'module': MODULE, 'minutes': 18,
    'lead': 'Start TypeScript the modern way: tsc to check and Node.js to run, a strict tsconfig, everyday types and inference, typed functions and overloads, interface and type, unions and narrowing, enums against as const objects, the strict options, and typed results from untyped JSON.',
    'desc': 'TypeScript fundamentals: tsc, tsconfig, type stripping, types, inference, unknown, any, never, functions, overloads, interface, type alias, union, narrowing, discriminated unions, enum, as const and strict mode.',
    'summary': 'What TypeScript is and how Node.js runs it, a modern tsconfig, everyday types, inference, readonly and unknown, typed functions, callbacks and overloads, interface against type, unions and narrowing, enum against as const, what strict mode catches, and reading untyped JSON safely with a type predicate.',
    'keywords': ['TypeScript', 'tsc', 'tsconfig', 'types', 'inference', 'unknown', 'any', 'interface', 'type alias', 'union', 'narrowing', 'enum', 'as const', 'strict', 'type predicate', 'interview'],
    'qa_intro': 'Most new automation projects use TypeScript. Typed locators, fixtures and API responses catch mistakes in test code before the suite even starts.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
