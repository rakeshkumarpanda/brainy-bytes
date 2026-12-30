# Chapter 25a: how the TypeScript type system really decides: structural typing, excess property checks, literal widening,
# any, unknown and never, function compatibility and variance, index signatures, tuples, overloads and this, recursive types.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg, ts

MODULE = ('🔷', 'TypeScript', 'ts', 'TypeScript from the first type to generics, advanced types, typed projects and test automation written in TypeScript.')

CODES = {
    'structural': ts('''
interface Reporter {
  name: string;
  report(passed: number, failed: number): string;
}

// No "implements Reporter" anywhere: the shape is what counts
class ConsoleReporter {
  name = "console";
  colors = true;                                  // extra members are fine
  report(passed: number, failed: number) { return `${passed} passed, ${failed} failed`; }
}

const slackLike = { name: "slack", channel: "#qa", report: (p: number, f: number) => `:white_check_mark: ${p} :x: ${f}` };

function publish(r: Reporter) { console.log(`[${r.name}] ${r.report(41, 1)}`); }
publish(new ConsoleReporter());
publish(slackLike);                               // a variable with extra fields: allowed

publish({ name: "email", to: "qa@shop.test", report: () => "sent" });   // a fresh literal with an unknown field
try {
  publish({ name: "broken" });                                           // report is missing
} catch (e) {
  console.log("crashed:", (e as Error).message);
}
''', 'Structural typing: the shape decides, not the name', errors=2),
    'widening': ts('''
type Method = "GET" | "POST" | "PUT" | "DELETE";
function call(method: Method, path: string) { return `${method} ${path}`; }

const m1 = "GET";                 // const: the literal type "GET"
let m2 = "GET";                   // let: widened to string, because it may change later
const m3 = "POST" as Method;
const req = { method: "PUT", path: "/cart" };                 // method: string
const fixed = { method: "DELETE", path: "/cart/1" } as const; // method: "DELETE", and readonly

console.log(call(m1, "/products"));
console.log(call(m3, "/orders"));
console.log(call(fixed.method, fixed.path));

console.log(call(m2, "/products"));       // string is not assignable to Method
console.log(call(req.method, req.path));  // the same problem inside an object
fixed.path = "/other";                    // as const made it readonly
''', 'Literal types, widening and as const', errors=3),
    'unknown': ts('''
// any switches checking off. unknown means "we do not know yet, so check first".
const fromAny: any = JSON.parse('{"total": 42}');
const fromUnknown: unknown = JSON.parse('{"total": 42}');

if (typeof fromUnknown === "object" && fromUnknown !== null && "total" in fromUnknown && typeof fromUnknown.total === "number") {
  console.log("checked total:", fromUnknown.total.toFixed(2));
}

console.log(fromUnknown.total);         // not allowed before a check

// never is the empty type: a function that always throws returns never
function fail(message: string): never { throw new Error(message); }
const port: number = Number(process.env.PORT ?? "3000") || fail("PORT is not a number");
console.log(port);

console.log(fromAny.totl.toFixed(2));   // a typo that tsc cannot see through any: it crashes at run time
''', 'any, unknown and never', errors=1, expect='fail'),
    'functions': ts('''
type Listener = (event: string, at: number) => void;

const fewer: Listener = (event) => console.log("got", event);   // fewer parameters: fine
const returns: Listener = (event) => event.length;              // a value returned to a void callback: fine
fewer("click", Date.now());
returns("submit", Date.now());

class Animal { name = "any animal"; }
class Dog extends Animal { bark() { return "woof"; } }

let handleAnimal = (a: Animal) => console.log(a.name);
let handleDog = (d: Dog) => console.log(d.bark());

handleDog = handleAnimal;     // safe: something that handles any animal can handle a dog
handleDog(new Dog());

handleAnimal = handleDog;     // unsafe: it would call bark() on a cat (strictFunctionTypes)

// Variance annotations (TypeScript 4.7) document and check how T is used
interface Producer<out T> { next(): T }
interface Consumer<in T> { accept(value: T): void }
const dogs: Producer<Dog> = { next: () => new Dog() };
const animals: Producer<Animal> = dogs;              // out: Producer<Dog> is a Producer<Animal>
const anyAnimal: Consumer<Animal> = { accept: (a) => console.log("accepted", a.name) };
const forDogs: Consumer<Dog> = anyAnimal;            // in: works the other way round
console.log(animals.next().name);
forDogs.accept(new Dog());

interface Broken<in T> { get(): T }                  // T is used as output, so "in" is wrong
''', 'Function compatibility, variance and in/out', errors=2),
    'index': ts('''
// An index signature: any string key, number values
const timings: Record<string, number> = { login: 840, search: 312 };

const t1 = timings["checkout"];        // with noUncheckedIndexedAccess: number | undefined
console.log(t1 === undefined ? "no timing for checkout" : t1.toFixed(0));

const t2: number = timings["login"];   // might be undefined, so tsc refuses

const steps = ["open", "login", "pay"];
const last = steps[steps.length - 1];  // string | undefined too
console.log(last?.toUpperCase());

for (const [name, ms] of Object.entries(timings)) console.log(name, ms.toFixed(0));   // entries are safe

// exactOptionalPropertyTypes: "may be missing" is not the same as "may be undefined"
interface RunOptions { retries?: number }
const ok: RunOptions = {};
const notOk: RunOptions = { retries: undefined };
console.log(ok, notOk);
''', 'Index signatures and the two strictest options', errors=2, options={'noUncheckedIndexedAccess': True, 'exactOptionalPropertyTypes': True}),
    'tuples': ts('''
// Labeled, optional and rest elements
type Range = [start: number, end: number];
type Cell = [row: number, col: number, note?: string];
type Log = [level: "info" | "error", ...parts: string[]];

const r: Range = [10, 20];
const c: Cell = [1, 2];
const l: Log = ["error", "payment", "timeout"];
console.log(r, c, l);

// Variadic tuple types keep the exact shape when joining tuples
function concat<A extends unknown[], B extends unknown[]>(a: [...A], b: [...B]): [...A, ...B] {
  return [...a, ...b];
}
const joined = concat([1, "two"], [true]);     // [number, string, boolean]
const [n, s, b] = joined;
console.log(n.toFixed(1), s.toUpperCase(), b);

// Typing a function that forwards its arguments
function withRetry<Args extends unknown[], R>(fn: (...args: Args) => R, times: number) {
  return (...args: Args): R => { let last: unknown; for (let i = 0; i < times; i++) { try { return fn(...args); } catch (e) { last = e; } } throw last; };
}
const get = withRetry((path: string, timeout: number) => `GET ${path} in ${timeout} ms`, 3);
console.log(get("/health", 500));

get("/health");                               // the timeout argument is missing
const bad: Range = [1, 2, 3];                 // one too many
''', 'Labeled, optional, rest and variadic tuples', errors=2),
    'overloads': ts('''
// Overloads: several call signatures, one implementation
function parse(input: string): number;
function parse(input: string[]): number[];
function parse(input: string | string[]): number | number[] {
  return Array.isArray(input) ? input.map(Number) : Number(input);
}
const one = parse("42");              // number
const many = parse(["1", "2"]);       // number[]
console.log(one + 1, many.length);

// A "this" parameter says what this must be. It is erased from the JavaScript.
interface Button { label: string; clicks: number }
function onClick(this: Button) { this.clicks++; return `${this.label} clicked ${this.clicks} times`; }
const buy: Button & { click: typeof onClick } = { label: "Buy", clicks: 0, click: onClick };
console.log(buy.click());

// this as a return type gives fluent builders that keep the subclass type
class RequestBuilder {
  headers: Record<string, string> = {};
  header(k: string, v: string): this { this.headers[k] = v; return this; }
}
class AuthRequestBuilder extends RequestBuilder {
  token(t: string): this { return this.header("Authorization", `Bearer ${t}`); }
}
const built = new AuthRequestBuilder().header("Accept", "application/json").token("abc");
console.log(built.headers);

parse(42);                            // no overload takes a number
try {
  onClick();                          // called without a Button as this
} catch (e) {
  console.log("crashed:", (e as Error).message);
}
''', 'Overloads, this parameters and fluent this types', errors=2),
    'recursive': ts('''
// A type can refer to itself: this describes every value JSON.parse can return
type Json = string | number | boolean | null | Json[] | { [key: string]: Json };

const body: Json = { order: { id: 7, items: [{ sku: "PEN-1", qty: 2 }], paid: true, note: null } };

// Count every leaf value in a JSON tree, typed all the way down
function countLeaves(value: Json): number {
  if (value === null || typeof value !== "object") return 1;
  const children = Array.isArray(value) ? value : Object.values(value);
  return children.reduce<number>((sum, child) => sum + countLeaves(child), 0);
}
console.log("leaf values:", countLeaves(body));

// Recursive conditional type: all keys as dot paths, handy for typed config lookups
type Paths<T> = T extends object ? { [K in keyof T & string]: K | `${K}.${Paths<T[K]>}` }[keyof T & string] : never;
const config = { server: { port: 3000, tls: { enabled: false } }, retries: 2 };
type ConfigPath = Paths<typeof config>;
const p1: ConfigPath = "server.tls.enabled";
console.log(p1);

const date: Json = new Date();             // a Date is not JSON
const p2: ConfigPath = "server.host";      // no such path
''', 'Recursive types: JSON and dot paths', errors=2),
}

LANES = {
    'excess': {'t': 'How tsc checks one assignment',
               'code': 'interface Reporter { name: string; report(): string }\nconst slack = { name: "s", channel: "#qa", report: f };\nconst r1: Reporter = slack;\nconst r2: Reporter = { name: "e", to: "x", report: f };\nconst r3: Reporter = { name: "broken" };',
               'lanes': ['Value has', 'Reporter needs', 'Extra fields', 'tsc says'], 'tone': [1, 2, 3, 4],
               'steps': [{'l': 1, 'v': [[], ['name: string', 'report(): string'], [], []], 'm': 'The interface only lists what a Reporter must have. It says nothing about what it must not have.'},
                         {'l': 2, 'v': [['name', 'channel', 'report'], ['name: string', 'report(): string'], [], []], 'm': 'slack is an ordinary variable with three fields. Its type is inferred from the value.'},
                         {'l': 3, 'v': [['name', 'channel', 'report'], ['name: string', 'report(): string'], ['channel'], ['OK']], 'm': 'Every required member is there, so slack is a Reporter. The extra channel field is simply ignored. This is structural typing.'},
                         {'l': 4, 'v': [['name', 'to', 'report'], ['name: string', 'report(): string'], ['to'], ['error: unknown property to']], 'm': 'A fresh object literal written right where a Reporter is expected gets one extra check: unknown fields are probably typos, so tsc reports them.'},
                         {'l': 5, 'v': [['name'], ['name: string', 'report(): string'], [], ['error: report is missing']], 'm': 'A missing member is always an error, whether the value is fresh or not.'}]},
}

DG = {
    'variance': {'t': 'Which way can a type be swapped?', 'w': 900, 'h': 300, 'mw': 640,
        'n': [['dog', 40, 40, 200, 60, 'Dog', {'c': 1, 'sub': 'a special Animal'}], ['animal', 40, 190, 200, 60, 'Animal', {'c': 2, 'sub': 'the general type'}],
              ['pd', 340, 40, 220, 60, 'Producer<Dog>', {'c': 4, 'sub': 'gives dogs'}], ['pa', 340, 190, 220, 60, 'Producer<Animal>', {'c': 4, 'sub': 'gives animals'}],
              ['ca', 650, 40, 220, 60, 'Consumer<Animal>', {'c': 3, 'sub': 'takes any animal'}], ['cd', 650, 190, 220, 60, 'Consumer<Dog>', {'c': 3, 'sub': 'takes only dogs'}]],
        'e': [['dog', 'animal', {'t': 'is an', 'id': 'v1'}], ['pd', 'pa', {'t': 'usable as (out)', 'id': 'v2'}], ['ca', 'cd', {'t': 'usable as (in)', 'id': 'v3'}]],
        'st': [[['dog', 'animal', 'v1'], 'Every Dog is an Animal, so a Dog can go wherever an Animal is expected.'],
               [['pd', 'pa', 'v2'], 'Something that produces dogs can stand in for something that produces animals. The arrow points the same way. This is called covariance, marked out T.'],
               [['ca', 'cd', 'v3'], 'Something that accepts any animal can stand in for something that accepts dogs. The arrow flips. This is contravariance, marked in T.'],
               [['cd', 'ca'], 'The reverse is unsafe: a dog only handler given a cat would call bark() on it. strictFunctionTypes makes tsc catch this for function types.']]},
}

PARTS = [
    part('structural', '🧩', 'Structural typing: shapes, not names', '''
<h3>Whoever can swim may come into the deep pool</h3>
<p>At a swimming pool there are two ways of deciding who may enter the deep pool. At the first, the attendant wants to see a membership card of the swimming club. Whoever has none has to stay outside, even if they have crossed a lake. At the second, he says: &ldquo;Swim one length.&rdquo; Whoever can do it may go in, card or no card.</p>
<p>Some languages, such as Java and C#, work like the first pool. A class counts as a <code>Reporter</code> only if it says so somewhere. TypeScript works like the second. It looks at the ability. Has it got a <code>name</code> that is a text. Has it got a method <code>report</code> that takes two numbers and gives back a text. Then it may in. This is called <b>structural typing</b>: the shape decides and not the name.</p>
<p>This suits JavaScript, where people have always passed around plain objects that belong to no class at all.</p>
[[structural]]
<p><code>ConsoleReporter</code> never mentions <code>Reporter</code>, and yet it fits. That it also has <code>colors</code> does not matter. Nor does the <code>channel</code> of <code>slackLike</code>. Whoever can swim may also be able to dive.</p>
<p>Then comes something that looks like a contradiction. In the third call there is an object with an additional field <code>to</code>, and there TypeScript complains. The difference is where the object is standing. <code>slackLike</code> was a variable that had been created earlier. Perhaps somebody needs the <code>channel</code> elsewhere. But if you write an object directly into the call, nobody else can ever use the additional field. So it is almost certainly a typing mistake or a misunderstanding. This is known as the <b>excess property check</b>.</p>
<p>In the fourth call <code>report</code> is missing. That is a real gap, and the output shows what comes of it while running: a crash.</p>
<div class="viz" data-viz="lanes" data-k="excess"></div>
<p>The animation goes through three assignments. For each it shows what the value has, what the type needs and what the verdict is. Watch the second and the third in particular, as they differ only in whether the object was written on the spot.</p>
<div class="tip">The excess property check is a typo detector, not a security feature. As the advanced chapter showed with the leaked password, a value from a variable may carry extra fields. API tests must still check that secret fields are absent.</div>
<p class="key">TypeScript compares shapes and not names. If everything that is needed is there, it fits. Extra fields are criticised only in objects that are written on the spot.</p>
''', qa=True, qa_why='Mocks and test doubles work because any object with the right shape fits, without extending real classes.',
        kw=['structural typing', 'duck typing', 'assignability', 'excess property check', 'fresh object literal', 'implements', 'nominal typing']),
    part('widening', '📏', 'Literal types and widening', '''
<h3>Pencil and ink</h3>
<p>A teacher writes the seating plan. For the pupils who are certain to stay he uses ink. For those who may still change places he uses a pencil. If somebody asks him what stands on place 4, he says for the ink: &ldquo;Leila&rdquo;. For the pencil he says: &ldquo;some name or other, that can still change.&rdquo;</p>
<p>TypeScript thinks in the same way. If you write <code>const m1 = "GET"</code>, it is in ink, and the type is exactly the text &ldquo;GET&rdquo;. Such an exact type is called a <b>literal type</b>. If you write <code>let m2 = "GET"</code>, it is in pencil. Tomorrow it might say something else, and so TypeScript remembers only &ldquo;a text&rdquo;. This loosening is called <b>widening</b>.</p>
[[widening]]
<p><code>call</code> accepts four words. <code>m1</code> fits, since it is certain. <code>m2</code> does not, although at this moment it contains precisely the right word. TypeScript does not look at the value but at what could become of it.</p>
<p>In an object the same thing happens, and there it surprises most people. <code>const req = { method: "PUT" }</code>. The <code>const</code> refers only to the name <code>req</code>. The field inside may be overwritten, and so it is in pencil.</p>
<p>With <code>as const</code> you take the ink for everything. Then <code>method</code> is exactly &ldquo;DELETE&rdquo;, and at the same time nothing may be changed any more, as the third red circle shows.</p>
<div class="note">This is the most common surprise for beginners: a value that looks exactly right is "string" to TypeScript. Use <code>as const</code>, a type annotation, or <code>satisfies</code> to keep the literal.</div>
<p class="key">const is ink, let and the fields of objects are pencil. If an exact word is needed, take as const, a type annotation or satisfies.</p>
<p>The error message in this case sounds as if TypeScript were being silly: &ldquo;string is not assignable to Method&rdquo;, and there it is, the word GET. Remember the pencil, and it makes sense.</p>
''', kw=['literal types', 'widening', 'as const', 'const vs let', 'readonly', 'union of literals', 'string is not assignable']),
    part('unknown', '❓', 'any, unknown and never', '''
<h3>Three kinds of parcels at the reception</h3>
<p>At the reception of a firm parcels arrive. One has a sticker on it: &ldquo;Do not check, let through everywhere.&rdquo; One is unmarked, and there the rule is: open it first, then pass it on. And there is a shelf for parcels that cannot exist, for instance from a firm that closed ten years ago. If something is ever lying on it, the alarm is raised.</p>
<p>These are the three special types. <code>any</code> has the sticker. Nobody checks it, and not only at the reception. Wherever it is passed on, nobody looks. <code>unknown</code> is the unmarked parcel. Everything may come in, but nobody may use it before having opened it. <code>never</code> is the shelf that always stays empty.</p>
[[unknown]]
<p>With <code>fromUnknown</code> you see how a parcel is opened: is it an object, is it not <code>null</code>, is there a <code>total</code>, is that a number. After this, <code>toFixed</code> is allowed. The attempt to do without the check is circled in red.</p>
<p>With <code>fromAny</code> somebody has written <code>totl</code> in the last line. TypeScript says nothing. Everything looks clean, and the program crashes. The parcel had a sticker on it.</p>
<p><code>never</code> helps in the middle. The function <code>fail</code> always throws an error and so never returns anything. That is why the whole expression after the <code>||</code> can be a number: either there is a port, or the program does not get beyond this line.</p>
<div class="tw"><table class="jt"><tr><th>Type</th><th>Accepts</th><th>You can use it as</th></tr>
<tr><td><code>any</code></td><td>everything</td><td>anything, with no checks</td></tr>
<tr><td><code>unknown</code></td><td>everything</td><td>nothing, until you narrow it</td></tr>
<tr><td><code>never</code></td><td>nothing</td><td>anything, since it cannot happen</td></tr></table></div>
<p class="key">any lets everything through unchecked and passes this on. unknown takes everything but demands a look before use. never is what cannot happen.</p>
<p>Look out for places where an <code>any</code> comes in unnoticed. <code>JSON.parse</code> returns one, as does the <code>json()</code> of a fetch answer. Whoever writes <code>const data: unknown = …</code> in front of it takes off the sticker with one word.</p>
''', qa=True, qa_why='Response bodies and test data files are unknown until checked. Using any there hides wrong field names until a test crashes.',
        kw=['any', 'unknown', 'never', 'top type', 'bottom type', 'type narrowing', 'JSON.parse', 'noImplicitAny']),
    part('functions', '🔁', 'Function compatibility and variance', '''
<h3>The vet and the dog groomer</h3>
<p>In a small town there are two people who look after animals. The vet treats all animals. The dog groomer only does dogs. If the kennel is looking for somebody who can handle dogs, it may take either. The vet can do more than is needed. But if the zoo is looking for somebody who handles any animal that comes along, the dog groomer is the wrong choice. The first one to come is a parrot.</p>
<p>This is the whole secret behind a difficult word, <b>variance</b>. The question is: when may I put one function in the place of another. With inputs you may take somebody who can do more. With outputs it is the other way round. If the zoo wants &ldquo;some animal or other&rdquo; delivered, a dealer who supplies only dogs is fine. If the kennel wants dogs, a dealer who sometimes brings a parrot is not.</p>
<div class="viz" data-viz="flow" data-k="variance"></div>
<p>In the picture the types stand on the left and the producers and consumers beside them. Follow the arrows. With the producers they point in the same direction as with the animals, with the consumers in the opposite one. Press Play and go through it one pair at a time.</p>
[[functions]]
<p>The first two lines are simple cases that you use every day. A callback may accept fewer inputs than are offered to it. Whoever wants only the first simply ignores the rest. And it may return something although nobody is waiting for it.</p>
<p>Then come the vet and the groomer. <code>handleDog = handleAnimal</code> is safe. The reverse is circled in red: <code>handleDog</code> would call <code>bark()</code> on an animal that cannot bark.</p>
<p>With <code>out</code> and <code>in</code> you can write down on a type of your own what it is used for: <code>out T</code> for something that hands T out, <code>in T</code> for something that takes T in. TypeScript then checks whether this is true. With <code>Broken</code> it says &ldquo;in&rdquo;, but the T comes out.</p>
<div class="tip">Methods written as <code>method(x: T): void</code> in an interface are still checked loosely (bivariantly) for compatibility with old code. Writing them as properties, <code>method: (x: T) =&gt; void</code>, gets the strict check.</div>
<p class="key">Whoever accepts more may replace someone who accepts less. Whoever supplies something more exact may replace someone who supplies something more general.</p>
<p>You need these words seldom. But if there is an error with a callback and it reads &ldquo;Types of parameters are incompatible&rdquo;, think of the zoo and the groomer. Usually your function is demanding more than it will get.</p>
''', kw=['function compatibility', 'variance', 'covariance', 'contravariance', 'bivariance', 'strictFunctionTypes', 'in T', 'out T', 'variance annotations', 'callback types']),
    part('index', '🗂️', 'Index signatures and the strictest options', '''
<h3>The telephone book and the person who is not in it</h3>
<p>You open a telephone book and look for a name. You expect a number. But of course it may be that the name is not in it. A sensible person says: &ldquo;If she is in there, I will call her.&rdquo; A less sensible one lifts the receiver and dials whatever is standing in the place where the name should have been.</p>
<p>An object with any number of names is described with an <b>index signature</b>: <code>Record&lt;string, number&gt;</code> means any text at the front, a number behind it. That is the telephone book. But by default TypeScript behaves like the second person. It claims that there is a number behind every name.</p>
[[index]]
<p>With the switch <code>noUncheckedIndexedAccess</code> it becomes honest. <code>timings["checkout"]</code> is now &ldquo;number or nothing&rdquo;, and that is right, since this entry does not exist. With <code>timings["login"]</code> we as humans can see that it is there. TypeScript cannot, and so it asks here as well.</p>
<p>The same goes for lists. The last step of an empty list does not exist. With <code>last?.toUpperCase()</code> you deal with this in one character.</p>
<p>With <code>Object.entries</code> nobody has to ask. Whoever goes through the telephone book from front to back meets only people who are in it.</p>
<h3>Missing or crossed out</h3>
<p>On a form there is a field &ldquo;telephone&rdquo;. In one form it was left empty. In another somebody has written into it: &ldquo;none&rdquo;. For the clerk that is something different. The second person has read the question and has answered it.</p>
<p><code>retries?: number</code> means that the field may be missing. By default you may also write <code>undefined</code> into it. With <code>exactOptionalPropertyTypes</code> you may not. This matters if somebody checks with <code>in</code> whether the field exists, or if a default would be overwritten with &ldquo;nothing&rdquo; when objects are merged.</p>
<div class="tw"><table class="jt"><tr><th>Option</th><th>Effect</th></tr>
<tr><td><code>noUncheckedIndexedAccess</code></td><td><code>obj[key]</code> and <code>arr[i]</code> may be undefined</td></tr>
<tr><td><code>exactOptionalPropertyTypes</code></td><td><code>retries?: number</code> may be missing, but not set to undefined</td></tr></table></div>
<div class="note">Many teams turn on noUncheckedIndexedAccess in test code, where lookups by name ("the row for asha") are common and a missing row should be handled, not crash.</div>
<p class="key">Behind a name or a number in square brackets there may be nothing. Two switches that strict does not contain make TypeScript say so honestly.</p>
''', qa=True, qa_why='Lookups in test data maps and table rows by index are exactly where undefined sneaks in.',
        kw=['index signature', 'Record<string, T>', 'noUncheckedIndexedAccess', 'exactOptionalPropertyTypes', 'dictionary', 'undefined', 'optional property']),
    part('tuples', '📦', 'Tuples: fixed length arrays with names', '''
<h3>Seats in a rowing boat</h3>
<p>In a rowing boat with four seats it is not enough to say &ldquo;four people&rdquo;. At the front sits the one who sets the stroke, at the back the one who steers. If two change places, the boat is still full and goes in circles.</p>
<p>A <b>tuple</b> is a list with fixed seats. <code>[start: number, end: number]</code> says: exactly two, first the beginning and then the end. The names in front of it are there for people. They appear in the editor when you are filling it in.</p>
[[tuples]]
<p><code>Range</code> has two fixed seats. <code>Cell</code> has a third that may stay free. <code>Log</code> begins with one of two words, and after that may come as many texts as you like, like a boat with a trailer.</p>
<p><code>concat</code> joins two tuples and still knows afterwards who is sitting where: first a number, then a text, then yes or no. That is why <code>n.toFixed</code> and <code>s.toUpperCase</code> are allowed in the next line. The three dots in the type do the same as the three dots in the code.</p>
<p><code>withRetry</code> is the reason why this is useful in everyday life. It wraps any function and tries several times. With <code>Args</code> it remembers which seats the original has. So the wrapped function also demands a path and a time limit, and if one is missing, it is noticed. Without this, the wrapping would have turned it into &ldquo;takes anything, returns anything&rdquo;.</p>
<p class="key">A tuple is a list with fixed places and a type for each. With the three dots a wrapper keeps the exact inputs of the function it wraps.</p>
<p>The most important tuple in everyday life is the one that functions return, for example a value and a function to change it. The order is part of the agreement.</p>
''', kw=['tuple', 'labeled tuple', 'optional element', 'rest element', 'variadic tuple types', '...args', 'Parameters', 'higher order function']),
    part('overloads', '🔀', 'Overloads and this', '''
<h3>The bakery with two counters</h3>
<p>In a bakery you can order one roll or a whole list. For one you get a roll in your hand. For a list you get a bag. Nobody would be happy if the answer to every order were: &ldquo;You will get a roll or a bag, look for yourself.&rdquo;</p>
<p><b>Overloads</b> describe several counters at the same function. Above stand the lines for the outside, below the one that does the work.</p>
[[overloads]]
<p><code>parse("42")</code> gives a number, <code>parse(["1", "2"])</code> a list of numbers. TypeScript knows this from the kind of input, and so you may calculate with <code>one + 1</code> straight away. If only <code>number | number[]</code> stood there, you would have to check first. The number 42 fits no counter and is sent away.</p>
<h3>Who is meant by &ldquo;I&rdquo;</h3>
<p>In a play it says: &ldquo;I am tired.&rdquo; Who is tired depends on who is speaking the line. In JavaScript <code>this</code> is such an &ldquo;I&rdquo;. Its meaning depends on who calls the function, and that is why there are so many mix-ups.</p>
<p>You can write down in the first place who it has to be: <code>function onClick(this: Button)</code>. This is not a real input and disappears afterwards. Called through <code>buy.click()</code>, it works. Called alone, nobody is there who could be &ldquo;I&rdquo;, and TypeScript warns before it crashes.</p>
<p>At the end <code>this</code> stands as the type of a return value: &ldquo;I give back myself, whatever I am.&rdquo; The <code>RequestBuilder</code> gives itself back after each step so that you can go on writing. If it said <code>RequestBuilder</code> there, then after <code>header()</code> the method <code>token()</code> would be gone, although we have an <code>AuthRequestBuilder</code>. With <code>this</code> nothing gets lost.</p>
<div class="tip">Prefer a union parameter or a generic when they are enough. Overloads are best when different inputs give clearly different outputs, as in <code>parse</code> above or <code>document.createElement</code>.</div>
<p class="key">Overloads give a function several counters, each with its own result. With this as an input or result you say who is speaking and that the chain keeps its type.</p>
''', qa=['Playwright'], qa_why='Page object and request builder chains keep their subclass methods thanks to this return types.',
        kw=['overloads', 'call signatures', 'this parameter', 'this type', 'fluent interface', 'builder pattern', 'method chaining']),
    part('recursive', '🌳', 'Recursive types', '''
<h3>The doll inside the doll</h3>
<p>Russian dolls have a simple description: a doll is either solid, or there is another doll in it. The description uses its own word and is complete all the same, because at some point there is a solid one.</p>
<p>A <b>recursive type</b> describes itself in this way. What is JSON. A text, a number, yes or no, nothing, a list of JSON, or an object with JSON in it. In one line everything is said that can come out of <code>JSON.parse</code>, no matter how deeply nested.</p>
[[recursive]]
<p><code>countLeaves</code> goes through such a tree and counts the solid dolls: 7, &ldquo;PEN-1&rdquo;, 2, true and null, which makes five. The function follows the type. If it is a leaf, that is one. Otherwise add up everything that is inside it.</p>
<p>A <code>Date</code> does not fit. In JSON there are no dates, only texts. TypeScript notices this here, and it is a mistake that is otherwise noticed only when somebody wants to calculate with the date on the other side.</p>
<p><code>Paths</code> goes even further and calculates with types. From a configuration it creates the list of all paths: &ldquo;server&rdquo;, &ldquo;server.port&rdquo;, &ldquo;server.tls.enabled&rdquo;. &ldquo;server.host&rdquo; does not exist, and the message suggests a similar one.</p>
<div class="note">Very deep recursive types make tsc slow and give long error messages. Keep them for shared building blocks, such as a typed config reader, not for every object.</div>
<h3>A second example: the instruments of Castelfidardo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Donatella and Fabio have a workshop for accordions in Castelfidardo in the Italian region of Marche. Every instrument consists of several thousand parts, and for repairs they have a program that describes them: an instrument has groups, a group has parts, and some parts consist of further parts. Donatella&rsquo;s nephew has written it in TypeScript.</p>
<p>One day the parts list for a repair contains a spring made of brass that has never existed. The customer has already paid for it. Fabio looks at the program with the nephew.</p>
<p>The type for a part reads <code>{ name: string; [key: string]: any }</code>. &ldquo;Name is fixed, everything else is allowed,&rdquo; the nephew explains, &ldquo;because the parts are so different.&rdquo; A reed has a pitch, a spring has a strength, a key has a colour. Somewhere it said <code>materiel</code> instead of <code>material</code>, and as everything was allowed, nobody complained. The program found no material and took the default for springs, brass.</p>
<p>They sit down and describe it anew. A part is a reed, a spring, a key or a group, and which it is stands in the field <code>kind</code>. A group contains a list of parts, and here the type names itself. That is the doll. In place of <code>any</code> there is nothing more. In the first run 38 red circles appear, and Donatella reads each of them aloud. 33 are typing mistakes from four years. In three a spring has a pitch.</p>
<p>Then Fabio finds something in the function that adds up the prices. It expected a function that can handle any part, but was given one that knew only reeds. For springs it had silently calculated zero. &ldquo;The groomer,&rdquo; says the nephew, and has to explain it to them.</p>
<p>They refund the customer for the brass spring. The repaired accordion now has a label inside with a number, and under this number you find the full list, correct down to the last screw.</p>
<h3>A wrong belief: TypeScript is being fussy</h3>
<p>Sometimes it seems as if the proofreader were being petty. The value is right, everybody can see that. But TypeScript does not judge the value of today. It judges what the line permits, on every future day and with every input. If you read its objections with the question &ldquo;in which case would that go wrong&rdquo;, there is nearly always an answer.</p>
<p class="key">A type may contain itself, and so it describes trees of any depth. Replace any in such trees by a field that says which kind of part it is.</p>
<h3>What you should take with you</h3>
<p>Whoever can swim may come into the deep pool, no matter which club they belong to. Ink is exact, pencil can still be changed. A parcel without a mark is opened first, and one with the sticker &ldquo;do not check&rdquo; does not belong in your house. The vet may stand in for the groomer, but not the other way round. Not everybody is in the telephone book. In a boat the seats matter. A doll contains dolls until one is solid.</p>
<p>Something for today: search a TypeScript project for the word <code>any</code>, count the places and replace one of them by <code>unknown</code>. Look at which checks TypeScript then demands. Each of them is a case that nobody had thought about until now.</p>
''', kw=['recursive types', 'Json type', 'tree', 'recursive conditional types', 'dot paths', 'template literal types', 'typed config']),
]

INFO = {'title': 'How the checker thinks', 'panels': [
    panel([['e', '🧩'], ['t', 'shape, not name', {'b': 1}]], 'Structural', 'Right members, right type.', 'Fresh literals also get a typo check.'),
    panel([['e', '📏'], ['t', 'let m = "GET"  // string', {'b': 1, 'size': 11}]], 'Widening', 'let and objects widen.', 'as const keeps the literal.'),
    panel([['e', '❓'], ['t', 'unknown, not any', {'b': 1}]], 'Unknown', 'Check before you use.', 'any hides mistakes.'),
    panel([['e', '🔁'], ['t', 'Producer<out T>', {'b': 1}]], 'Variance', 'Producers follow, consumers flip.', 'strictFunctionTypes keeps callbacks safe.')],
    'remember': 'TypeScript compares shapes, widens let and object values, wants unknown checked before use, and compares function parameters in the opposite direction to return values.'}

REAL = [
    ['🧪', 'A test team', 'Replaced a heavy mocking library with plain objects that match the interface. Structural typing made them valid test doubles with no casts.'],
    ['🐛', 'An API client', 'Typed every response as unknown and checked it once. A renamed field in the backend became a clear error instead of an undefined value deep in a report.'],
    ['🔁', 'A retry helper', 'Used variadic tuple types, so wrapping any function with retries kept its exact arguments and return type.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter explains how the TypeScript checker decides: structural typing, widening, unknown, variance, index signatures, tuples, overloads and recursive types.',
        'यह अध्याय बताता है कि TypeScript checker कैसे तय करता है: structural typing, widening, unknown, variance, index signatures, tuples, overloads और recursive types।',
        'TypeScript checker ಹೇಗೆ ನಿರ್ಧರಿಸುತ್ತದೆ ಎಂದು ಈ ಅಧ್ಯಾಯ ವಿವರಿಸುತ್ತದೆ.',
        'TypeScript checker କିପରି ନିଷ୍ପତ୍ତି ନିଏ ଏହି ଅଧ୍ୟାୟ ବୁଝାଏ।',
        'يشرح هذا الفصل كيف يقرر مدقق TypeScript: الأنواع البنيوية والتوسيع وunknown والتباين والفهارس والصفوف والتحميل الزائد والأنواع العودية.',
        'Dieses Kapitel erklärt, wie der TypeScript-Checker entscheidet: strukturelle Typen, Widening, unknown, Varianz, Index-Signaturen, Tupel, Überladungen und rekursive Typen.'),
    say('structural', 'Structural typing', 'Any value with the right members fits a type, whatever its name. Only fresh object literals are checked for unknown extra fields.',
        'सही members वाली कोई भी value type में फिट होती है, नाम कुछ भी हो। केवल नए object literals में अनजान extra fields जांचे जाते हैं।',
        'ಸರಿಯಾದ members ಇರುವ ಯಾವುದೇ value type ಗೆ ಹೊಂದುತ್ತದೆ.',
        'ଠିକ୍ members ଥିବା ଯେକୌଣସି value type ରେ ଫିଟ୍ ହୁଏ।',
        'أي قيمة تملك الأعضاء الصحيحة تناسب النوع مهما كان اسمها، ولا تُفحص الحقول الزائدة إلا في الكائنات الحرفية الجديدة.',
        'Jeder Wert mit den richtigen Mitgliedern passt zu einem Typ, egal wie er heißt. Nur frische Objektliterale werden auf unbekannte Felder geprüft.'),
    say('widening', 'Widening', 'const keeps a literal type, but let and object properties widen to string. as const keeps the exact values and makes them readonly.',
        'const literal type रखता है, लेकिन let और object properties string बन जाते हैं। as const सटीक values रखता है और readonly बनाता है।',
        'const literal type ಉಳಿಸುತ್ತದೆ, let string ಆಗುತ್ತದೆ. as const readonly.',
        'const literal type ରଖେ, let string ହୁଏ। as const readonly।',
        'يحتفظ const بالنوع الحرفي، أما let وخصائص الكائنات فتتوسع إلى string، ويحفظ as const القيم الدقيقة ويجعلها للقراءة فقط.',
        'const behält den Literaltyp, let und Objekteigenschaften werden zu string. as const behält die genauen Werte und macht sie readonly.'),
    say('unknown', 'Unknown', 'any turns checking off. unknown accepts everything but must be checked before use. never has no values at all.',
        'any checking बंद कर देता है। unknown सब स्वीकार करता है पर इस्तेमाल से पहले जांचना पड़ता है। never की कोई value नहीं होती।',
        'any checking ನಿಲ್ಲಿಸುತ್ತದೆ. unknown ಬಳಸುವ ಮೊದಲು ಪರಿಶೀಲಿಸಬೇಕು.',
        'any checking ବନ୍ଦ କରେ। unknown ବ୍ୟବହାର ପୂର୍ବରୁ ଯାଞ୍ଚ କରିବାକୁ ପଡ଼େ।',
        'يوقف any الفحص، ويقبل unknown كل شيء لكن يجب فحصه قبل الاستخدام، وليس لـ never أي قيم.',
        'any schaltet die Prüfung ab. unknown nimmt alles an, muss aber vor Gebrauch geprüft werden. never hat gar keine Werte.'),
    say('functions', 'Variance', 'A function with fewer parameters fits. A handler for any animal can replace a handler for dogs, but not the other way round.',
        'कम parameters वाला function फिट होता है। हर animal का handler dog handler की जगह ले सकता है, उल्टा नहीं।',
        'ಕಡಿಮೆ parameters ಇರುವ function ಹೊಂದುತ್ತದೆ. Animal handler dog handler ಬದಲು ಬರಬಹುದು.',
        'କମ୍ parameters ଥିବା function ଫିଟ୍ ହୁଏ। Animal handler dog handler ବଦଳରେ ଆସିପାରେ।',
        'الدالة ذات المعاملات الأقل تناسب، ومعالج أي حيوان يمكن أن يحل محل معالج الكلاب، لا العكس.',
        'Eine Funktion mit weniger Parametern passt. Ein Handler für jedes Tier kann einen Hunde-Handler ersetzen, aber nicht umgekehrt.'),
    say('index', 'Index signatures', 'With noUncheckedIndexedAccess, reading a dictionary key or an array index may give undefined, so you must handle the missing case.',
        'noUncheckedIndexedAccess के साथ dictionary key या array index पढ़ने पर undefined मिल सकता है, इसलिए missing case संभालना पड़ता है।',
        'noUncheckedIndexedAccess ಜೊತೆ undefined ಸಿಗಬಹುದು.',
        'noUncheckedIndexedAccess ସହ undefined ମିଳିପାରେ।',
        'مع noUncheckedIndexedAccess قد تعطي قراءة مفتاح أو فهرس القيمة undefined، فيجب التعامل مع الحالة المفقودة.',
        'Mit noUncheckedIndexedAccess kann ein Schlüssel oder Index undefined liefern, also muss der fehlende Fall behandelt werden.'),
    say('tuples', 'Tuples', 'A tuple has a fixed length and a type per position. Variadic tuples keep exact argument lists when wrapping functions.',
        'Tuple की लंबाई तय होती है और हर position का type। Variadic tuples functions लपेटते समय सटीक arguments रखते हैं।',
        'Tuple ನಿಗದಿತ ಉದ್ದ, ಪ್ರತಿ ಸ್ಥಾನಕ್ಕೆ type.',
        'Tuple ନିର୍ଦ୍ଦିଷ୍ଟ ଲମ୍ବ, ପ୍ରତି ସ୍ଥାନ ପାଇଁ type।',
        'للصف طول ثابت ونوع لكل موضع، وتحفظ الصفوف المتغيرة قوائم الوسائط الدقيقة عند تغليف الدوال.',
        'Ein Tupel hat feste Länge und einen Typ je Position. Variadische Tupel behalten genaue Argumentlisten beim Umhüllen von Funktionen.'),
    say('overloads', 'Overloads', 'Overloads give one function several call signatures. A this return type keeps builder chains typed.',
        'Overloads एक function को कई call signatures देते हैं। this return type builder chains को typed रखता है।',
        'Overloads ಒಂದು function ಗೆ ಹಲವು signatures. this return type chains ಉಳಿಸುತ್ತದೆ.',
        'Overloads ଗୋଟିଏ function କୁ ଅନେକ signatures। this return type chains ରଖେ।',
        'يعطي التحميل الزائد الدالة عدة تواقيع، ويحفظ نوع الإرجاع this سلاسل البناء مكتوبة الأنواع.',
        'Überladungen geben einer Funktion mehrere Signaturen. Ein this-Rückgabetyp hält Builder-Ketten typisiert.'),
    say('recursive', 'Recursive types', 'A type can refer to itself, which describes trees such as JSON. Recursive conditional types can list every dot path of an object.',
        'Type खुद को refer कर सकता है, जिससे JSON जैसे trees बनते हैं। Recursive conditional types object के सभी dot paths बता सकते हैं।',
        'Type ತನ್ನನ್ನೇ ಸೂಚಿಸಬಹುದು, JSON ನಂತಹ trees.',
        'Type ନିଜକୁ refer କରିପାରେ, JSON ପରି trees।',
        'يمكن للنوع أن يشير إلى نفسه فيصف أشجارًا مثل JSON، ويمكن للأنواع الشرطية العودية سرد كل مسارات الكائن.',
        'Ein Typ kann sich selbst referenzieren und so Bäume wie JSON beschreiben. Rekursive bedingte Typen listen alle Punkt-Pfade eines Objekts.'),
    say('practice', 'Hands-on', 'Practise a structural check, a JSON leaf counter, a dot path reader and a safe dictionary lookup.',
        'Structural check, JSON leaf counter, dot path reader और सुरक्षित dictionary lookup का अभ्यास करें।',
        'Structural check, JSON leaf counter, dot path reader ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Structural check, JSON leaf counter, dot path reader ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرّب على فحص بنيوي وعداد أوراق JSON وقارئ مسارات وبحث آمن في القاموس.',
        'Übe eine Strukturprüfung, einen JSON-Blattzähler, einen Pfadleser und einen sicheren Wörterbuchzugriff.'),
]

QUIZ = [
    quiz('e', 'A class has every member of an interface but does not say implements. Can it be used as that interface?', ['Yes, TypeScript compares shapes', 'No, implements is required', 'Only with a cast', 'Only at run time'], 0, 'Structural typing.', 'The name and the implements clause do not matter, the members do.'),
    quiz('e', 'What is the type of <code>let m = "GET"</code>?', ['string', '"GET"', 'any', 'unknown'], 0, 'let may change.', 'let widens literals. const m = "GET" would keep "GET".'),
    quiz('e', 'Which type must be checked before you can use the value?', ['unknown', 'any', 'never', 'object'], 0, 'The safe top type.', 'any allows everything without checks, which hides mistakes.'),
    quiz('m', 'Why does <code>{ name: "x", to: "y", report }</code> passed directly to a Reporter parameter fail, when the same object in a variable passes?', ['Fresh object literals get an excess property check for typos', 'Variables are not type checked', 'Literals are always any', 'to is a reserved word'], 0, 'Freshness.', 'Only a literal written in place is checked for unknown fields.'),
    quiz('m', 'What does <code>as const</code> do to <code>{ method: "GET" }</code>?', ['Keeps method as the literal "GET" and makes it readonly', 'Converts it to a string', 'Freezes it at run time', 'Removes the property'], 0, 'No widening.', 'It is compile time only, Object.freeze would be needed at run time.'),
    quiz('m', 'With noUncheckedIndexedAccess, what is the type of <code>arr[0]</code> for <code>arr: string[]</code>?', ['string | undefined', 'string', 'never', 'unknown'], 0, 'The index may not exist.', 'You must check it or use optional chaining.'),
    quiz('m', 'Can <code>(a: Animal) =&gt; void</code> be assigned to a variable of type <code>(d: Dog) =&gt; void</code>?', ['Yes, a handler for any animal can handle a dog', 'No, never', 'Only with any', 'Only for classes'], 0, 'Parameters flip.', 'That is contravariance of parameter types.'),
    quiz('h', 'What does <code>out T</code> in <code>interface Producer&lt;out T&gt;</code> declare?', ['T is only produced, so Producer<Dog> is assignable to Producer<Animal>', 'T is optional', 'T is exported', 'T is a return type of void'], 0, 'Covariance.', 'tsc reports an error if T is used as an input inside the interface.'),
    quiz('h', 'What does a return type of <code>this</code> in a builder method give?', ['Chained calls keep the subclass type and its extra methods', 'The method becomes static', 'It returns a copy', 'It prevents subclassing'], 0, 'Fluent subclasses.', 'header() on AuthRequestBuilder still returns AuthRequestBuilder.'),
    quiz('h', 'With exactOptionalPropertyTypes, is <code>{ retries: undefined }</code> a valid <code>{ retries?: number }</code>?', ['No, the property may be missing but not undefined', 'Yes, always', 'Only in strict mode', 'Only for numbers'], 0, 'Missing is not undefined.', 'This matters for APIs where sending a field as undefined differs from leaving it out.'),
    quiz('x', 'What is the type of <code>concat([1], ["a", true])</code> with <code>[...A, ...B]</code> as the return type?', ['[number, string, boolean]', '(string | number | boolean)[]', 'unknown[]', 'never'], 0, 'Variadic tuples keep positions.', 'Each position keeps its own type.'),
    quiz('x', 'Which value is not a valid Json in the recursive Json type?', ['new Date()', 'null', '[1, "a"]', '{ "a": { "b": [] } }'], 0, 'Only JSON values.', 'A Date is an object with methods, not a plain JSON object of Json values.'),
]

CALC = [
    calc('e', 'An interface needs 2 members and an object has those plus 3 extra. How many extra members does tsc ignore when the object comes from a variable?', '3', 'Extra members are ignored for variables.', ['Only fresh literals are checked for extras.']),
    calc('e', 'How many values does <code>"GET" | "POST" | "PUT" | "DELETE"</code> allow?', '4', 'Count the literals.', ['One per member.']),
    calc('m', 'A tuple type <code>[row: number, col: number, note?: string]</code>. What is the largest allowed length?', '3', 'The optional element counts when present.', ['Allowed lengths are 2 and 3.']),
    calc('m', 'A Log tuple is <code>[level, ...parts: string[]]</code>. How many parts does <code>["error", "payment", "timeout"]</code> have?', '2', 'Everything after the level.', ['<span class="eq">3 − 1 = 2</span>']),
    calc('h', 'How many leaf values does <code>{ a: 1, b: [true, null], c: { d: "x" } }</code> have?', '4', 'Count values that are not arrays or objects.', ['1, true, null and "x".']),
    calc('h', 'How many dot paths does Paths give for <code>{ server: { port: 3000 }, retries: 2 }</code>?', '3', 'Each key, plus nested paths.', ['"server", "server.port" and "retries".']),
    calc('x', 'A function has 2 overload signatures and 1 implementation signature. How many signatures can callers see?', '2', 'The implementation signature is hidden.', ['Only the overloads are visible from outside.']),
]

EX = [
    ex('fits', 'e', 'Does it fit the shape?', '<p>Write <code>fits(obj, keys)</code> that returns true when <code>obj</code> is a non null object that has every key in <code>keys</code>, like a structural type check at run time. Extra keys are fine.</p>',
       'function fits(obj, keys) {\n  \n}\n',
       [('fits({ name: "x", report() {}, channel: "#qa" }, ["name", "report"])', True), ('fits({ name: "x" }, ["name", "report"])', False), ('fits(null, ["name"])', False), ('fits({}, [])', True)],
       'function fits(obj, keys) {\n  return typeof obj === "object" && obj !== null && keys.every(k => k in obj);\n}', hint='Check for an object first, then use <code>every</code> with <code>in</code>.', why='This is what structural typing means: required members must be present, extras are allowed.'),
    ex('leaves', 'm', 'Count JSON leaves', '<p>Write <code>countLeaves(value)</code> that counts every value in a JSON tree that is not an array or an object. null counts as a leaf.</p>',
       'function countLeaves(value) {\n  \n}\n',
       [('countLeaves({ a: 1, b: [true, null], c: { d: "x" } })', 4), ('countLeaves([])', 0), ('countLeaves(5)', 1), ('countLeaves({ order: { items: [{ qty: 2 }, { qty: 3 }] } })', 2)],
       'function countLeaves(value) {\n  if (value === null || typeof value !== "object") return 1;\n  const children = Array.isArray(value) ? value : Object.values(value);\n  return children.reduce((sum, child) => sum + countLeaves(child), 0);\n}', hint='Recursion: a leaf is 1, a container is the sum of its children.', why='The recursive Json type and the recursive function have the same shape.'),
    ex('getpath', 'h', 'Read a dot path', '<p>Write <code>getPath(obj, path)</code> that follows a dot path such as <code>"server.tls.enabled"</code> and returns the value, or <code>undefined</code> if any step is missing.</p>',
       'function getPath(obj, path) {\n  \n}\n',
       [('getPath({ server: { tls: { enabled: false } } }, "server.tls.enabled")', False), ('getPath({ server: { port: 3000 } }, "server.host") === undefined', True), ('getPath({ a: { b: 0 } }, "a.b")', 0), ('getPath({}, "x.y.z") === undefined', True)],
       'function getPath(obj, path) {\n  return path.split(".").reduce((cur, key) => (cur == null ? undefined : cur[key]), obj);\n}', hint='Split on dots and walk with <code>reduce</code>, stopping at null or undefined.', why='With the Paths type, a wrong path is a compile error. At run time the function still handles missing steps safely.'),
    ex('lookup', 'x', 'A safe dictionary lookup', '<p>Write <code>lookup(map, key, fallback)</code> that returns <code>map[key]</code> only if the key is the object\'s own property, otherwise the fallback. Keys such as <code>"toString"</code> that come from the prototype must give the fallback.</p>',
       'function lookup(map, key, fallback) {\n  \n}\n',
       [('lookup({ login: 840 }, "login", 0)', 840), ('lookup({ login: 840 }, "pay", -1)', -1), ('lookup({}, "toString", "none")', 'none'), ('lookup({ zero: 0 }, "zero", 5)', 0)],
       'function lookup(map, key, fallback) {\n  return Object.hasOwn(map, key) ? map[key] : fallback;\n}', hint='<code>Object.hasOwn</code> checks only the object\'s own keys.', why='This is the run time version of what noUncheckedIndexedAccess forces you to think about: a key may be missing.'),
]

T = {
    'slug': 'ts-type-system', 'title': 'How the TypeScript type system decides', 'short': 'The type system', 'emoji': '🧠', 'module': MODULE, 'minutes': 22,
    'lead': 'Why does one object fit and an almost identical one fail? This chapter explains the rules the checker follows: structural typing and the excess property check, literal types and widening, any, unknown and never, function compatibility and variance, index signatures with the strictest options, tuples, overloads and this, and recursive types.',
    'desc': 'The TypeScript type system in depth: structural typing, excess property checks, literal types, widening, as const, any vs unknown vs never, function compatibility, covariance and contravariance, in and out variance annotations, index signatures, noUncheckedIndexedAccess, exactOptionalPropertyTypes, variadic tuples, overloads, this types and recursive types.',
    'summary': 'Structural typing with an animated assignment check, literal widening and as const, any versus unknown versus never, function compatibility and variance with in and out, safe dictionary lookups, labeled and variadic tuples, overloads and fluent this types, and recursive Json and dot path types.',
    'keywords': ['structural typing', 'excess property check', 'widening', 'as const', 'unknown', 'never', 'variance', 'strictFunctionTypes', 'noUncheckedIndexedAccess', 'exactOptionalPropertyTypes', 'tuples', 'overloads', 'this type', 'recursive types', 'interview'],
    'qa_intro': 'Most confusing type errors in test code come from three rules in this chapter: excess property checks, widening of literals, and values that are any instead of unknown.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
