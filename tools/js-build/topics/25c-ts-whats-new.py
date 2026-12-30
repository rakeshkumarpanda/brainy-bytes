# Chapter 25c: what is new in TypeScript from 5.0 to 7.0, each feature type checked by the real compiler and run on Node.js,
# with what it is good for at work: const type parameters, using, import attributes, NoInfer, inferred type predicates,
# regex checks, truthiness checks, iterator helpers, the ES2025 and esnext libraries in 6.0, and the native TypeScript 7.
import json
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg, ts

MODULE = ('🔷', 'TypeScript', 'ts', 'TypeScript from the first type to generics, advanced types, typed projects and test automation written in TypeScript.')

CODES = {
    'constparams': ts('''
// TypeScript 5.0: a const type parameter infers literal types without "as const" at every call
function roles<const T extends readonly string[]>(list: T): T { return list; }
function rolesOld<T extends readonly string[]>(list: T): T { return list; }

const exact = roles(["admin", "qa", "viewer"]);     // readonly ["admin", "qa", "viewer"]
const loose = rolesOld(["admin", "qa", "viewer"]);  // string[]

type Role = (typeof exact)[number];                 // "admin" | "qa" | "viewer"
const me: Role = "qa";
console.log(exact, loose, me);

const typo: Role = "qaa";                           // caught, because the literals were kept
''', 'const type parameters (5.0)', errors=1),
    'using': ts('''
// TypeScript 5.2 and Node.js: using calls [Symbol.dispose]() when the block ends, even after an error
function openDb(name: string) {
  console.log(`open ${name}`);
  return { name, query: (sql: string) => `${name}: ${sql}`, [Symbol.dispose]() { console.log(`close ${name}`); } };
}

async function startBrowser() {
  console.log("browser started");
  return { title: async () => "Shop", async [Symbol.asyncDispose]() { console.log("browser closed"); } };
}

function report() {
  using main = openDb("orders");
  using audit = openDb("audit");
  console.log(main.query("SELECT 1"));
  throw new Error("assertion failed");               // both connections still close, newest first
}

try { report(); } catch (e) { console.log("test failed:", (e as Error).message); }

{
  await using browser = await startBrowser();       // await using waits for an async cleanup
  console.log("title:", await browser.title());
}
console.log("done");
''', 'using and await using: cleanup that cannot be forgotten (5.2)'),
    'attributes': ts('''
// TypeScript 5.3: import attributes tell the runtime what kind of file it is loading
import users from "./users.json" with { type: "json" };

const admins = users.filter((u) => u.role === "admin");   // the JSON's shape is inferred
console.log(admins.map((u) => u.name));
console.log(users[0]?.email.toUpperCase());

console.log(users[0]?.phone);                             // no such field in the file
''', 'Import attributes for JSON test data (5.3)', errors=1, run=False,
        more={'src/users.json': json.dumps([{'name': 'Asha', 'email': 'asha@shop.test', 'role': 'admin'}, {'name': 'Ravi', 'email': 'ravi@shop.test', 'role': 'customer'}], indent=2)},
        options={'resolveJsonModule': True}),
    'noinfer': ts('''
// TypeScript 5.4: NoInfer<T> stops one argument from deciding what T is
function pickBrowser<T extends string>(supported: T[], fallback: NoInfer<T>): T {
  const wanted = process.env.BROWSER as T | undefined;
  return wanted && supported.includes(wanted) ? wanted : fallback;
}
console.log(pickBrowser(["chromium", "firefox", "webkit"], "chromium"));

// Narrowing now survives inside callbacks created after the last assignment
function label(id: string | number) {
  if (typeof id === "number") id = `#${id}`;
  return ["a", "b"].map((s) => `${s}-${id.toUpperCase()}`);   // id is known to be a string here
}
console.log(label(7));

pickBrowser(["chromium", "firefox"], "safari");     // without NoInfer, T would quietly widen to include "safari"
''', 'NoInfer and narrowing in closures (5.4)', errors=1),
    'predicates': ts('''
// TypeScript 5.5: filter with a simple check now narrows the array type by itself
const rows = [{ id: 1, total: 450 }, null, { id: 2, total: 99 }, undefined];

const present = rows.filter((r) => r != null);      // { id: number; total: number }[]
console.log(present.map((r) => r.total));           // no "possibly null" error any more

// The inferred function is a real type predicate you can reuse
const isBig = (r: { total: number } | null) => r !== null && r.total > 100;
const isRow = (r: { id: number; total: number } | null | undefined) => r != null;
const checked = rows.filter(isRow);
console.log(checked.length, isBig(rows[0] ?? null));
''', 'Inferred type predicates (5.5)'),
    'regex': ts('''
// TypeScript 5.5 checks the syntax of regular expression literals
const orderId = /^ORD-(?<num>\\d{6})$/;
const match = "ORD-104233".match(orderId);
console.log(match?.groups?.num);

const broken = /^ORD-(?<num>\\d{6})\\k<numb>$/;     // a back reference to a group that does not exist
const flags = /cart/gg;                              // a flag written twice
''', 'Regular expressions are checked too (5.5)', errors=2, run=False),
    'truthy': ts('''
// TypeScript 5.6: conditions that are always true or always false are errors
function isLoggedIn(): boolean { return true; }

if (isLoggedIn()) console.log("called: fine");
if (isLoggedIn) console.log("forgot the ()");        // a function is always truthy

const role = "customer";
if (/admin/) console.log("forgot .test(role), so this always runs for " + role);   // a regex literal is always truthy

// TypeScript 5.6 also types the iterator helper methods that Node.js supports
const fast = [120, 455, 80, 999, 300].values().filter((ms) => ms < 400).map((ms) => `${ms} ms`).toArray();
console.log(fast);
''', 'Always truthy checks and iterator helpers (5.6)', errors=2),
    'uninit': ts('''
// TypeScript 5.7: a variable that is never assigned anywhere is now reported inside functions too
let total: number;
function report() { return total.toFixed(2); }       // before 5.7 this compiled, because it is inside a function

let baseURL: string;
function url(path: string) { return baseURL + path; }   // fine: baseURL is assigned below before use
baseURL = "http://localhost:3000";
console.log(url("/health"));

try { console.log(report()); } catch (e) { console.log("crashed:", (e as Error).message); }
''', 'Variables that are never initialised (5.7)', errors=1),
    'defer': show('''
// TypeScript 5.9: import defer loads the module but runs it only on first use
import defer * as reports from "./heavy-reports.ts";

export function onExportClick() {
  return reports.buildPdf();        // heavy-reports.ts runs here, the first time, not at startup
}
''', 'import defer (5.9)', lang='ts', note='Needs a runtime that supports the import defer proposal, so it is not run here'),
    'ts60': ts('''
// TypeScript 6.0: types for ES2025 and newer runtime features that Node.js already has
const hits = new Map<string, number>();
for (const word of ["pass", "fail", "pass", "pass"]) {
  hits.set(word, hits.getOrInsert(word, 0) + 1);    // Map.getOrInsert (the "upsert" proposal)
}
console.log(hits);

const userInput = "price (in $)?";
const safe = new RegExp(RegExp.escape(userInput));  // escape text before putting it in a regex
console.log(safe.test("What is the price (in $)?"));

// The Temporal date and time API (esnext.temporal types)
const release = Temporal.PlainDate.from("2026-03-23");
const nextCheck = release.add({ months: 6 });
console.log(release.toString(), "->", nextCheck.toString(), release.until(nextCheck).total({ unit: "days" }), "days");
''', 'Map.getOrInsert, RegExp.escape and Temporal (6.0)'),
    'ts70': test({'package.json': pkg('ts7', 'module'),
                  'tsconfig.json': json.dumps({'compilerOptions': {'target': 'esnext', 'module': 'nodenext', 'strict': True, 'noEmit': True, 'allowImportingTsExtensions': True, 'types': ['node']}, 'include': ['src']}, indent=2),
                  'src/a.ts': 'export const a: number = 1;\n', 'src/b.ts': 'import { a } from "./a.ts";\nexport const b: string = a;\n'},
                 'npx tsc --version && echo "--- check with 2 parallel checkers ---" && npx tsc -p . --checkers 2 --pretty false; echo "--- target es5 is gone ---" && npx tsc -p . --target es5 --pretty false 2>&1 | head -1',
                 'TypeScript 7.0, the native compiler', show=['src/b.ts'],
                 shown_cmd='npx tsc --version\nnpx tsc -p . --checkers 2\nnpx tsc -p . --target es5'),
}

LANES = {
    'dispose': {'t': 'What using does when a test fails',
                'code': 'function report() {\n  using main = openDb("orders");\n  using audit = openDb("audit");\n  console.log(main.query("SELECT 1"));\n  throw new Error("assertion failed");\n}',
                'lanes': ['Running', 'Open resources', 'Cleanup queue', 'Console'], 'tone': [2, 4, 3, 1],
                'steps': [{'l': 1, 'v': [['report()'], [], [], []], 'm': 'The function starts. Nothing is open yet.'},
                          {'l': 2, 'v': [['report()'], ['orders'], ['close orders'], ['open orders']], 'm': 'using opens the first connection and remembers to dispose of it when the block ends.'},
                          {'l': 3, 'v': [['report()'], ['orders', 'audit'], ['close audit', 'close orders'], ['open orders', 'open audit']], 'm': 'The second one goes on top of the cleanup queue. Cleanup runs newest first, like a stack.'},
                          {'l': 4, 'v': [['report()'], ['orders', 'audit'], ['close audit', 'close orders'], ['open orders', 'open audit', 'orders: SELECT 1']], 'm': 'The work runs normally.'},
                          {'l': 5, 'v': [['throwing'], [], [], ['open orders', 'open audit', 'orders: SELECT 1', 'close audit', 'close orders']], 'm': 'An error is thrown. Before it leaves the function, both resources are disposed, audit first. No try and finally was written, and none can be forgotten.'}]},
}

DG = {
    'path': {'t': 'From TypeScript 5 to the native TypeScript 7', 'w': 900, 'h': 300, 'mw': 640,
        'n': [['t5', 30, 110, 200, 70, 'TypeScript 5.x', {'c': 1, 'sub': '2023 to 2025'}],
              ['t6', 340, 110, 220, 70, 'TypeScript 6.0', {'c': 3, 'sub': 'March 2026, last JavaScript based'}],
              ['t7', 670, 110, 200, 70, 'TypeScript 7.0', {'c': 4, 'sub': 'native, written in Go'}],
              ['dep', 340, 220, 220, 56, 'Deprecation warnings', {'c': 5, 'sub': 'ignoreDeprecations: "6.0"'}],
              ['api', 670, 220, 200, 56, '@typescript/typescript6', {'c': 2, 'sub': 'old API until 7.1'}],
              ['speed', 670, 20, 200, 56, '8 to 12 times faster', {'c': 4, 'sub': 'VS Code: 125.7 s to 10.6 s'}]],
        'e': [['t5', 't6', {'t': 'upgrade', 'id': 'p1'}], ['t6', 't7', {'t': 'then', 'id': 'p2'}], ['t6', 'dep', {'id': 'p3'}], ['t7', 'api', {'id': 'p4', 'd': 1}], ['t7', 'speed', {'id': 'p5'}]],
        'st': [[['t5'], 'TypeScript 5 added most of the features in this chapter, one release every few months.'],
               [['t6', 'p1'], 'TypeScript 6.0 is the bridge. It changes the defaults to strict, esnext modules and target es2025, and it is the last version written in JavaScript.'],
               [['dep', 'p3'], 'It deprecates old options such as target es5, baseUrl, moduleResolution node10 and outFile. They can be silenced for a while with ignoreDeprecations set to "6.0".'],
               [['t7', 'p2'], 'TypeScript 7.0 is the same language, rewritten in Go. Everything deprecated in 6.0 is now a hard error.'],
               [['speed', 'p5'], 'Native code and parallel checking make builds typically 8 to 12 times faster. New flags --checkers, --builders and --singleThreaded control the parallelism.'],
               [['api', 'p4'], 'Tools that call the compiler from JavaScript can keep using the 6.0 compiler through the @typescript/typescript6 package until a stable API arrives in 7.1.']]},
}

PARTS = [
    part('overview', '🗓️', 'Three years of TypeScript in one page', '''
<h3>The village that gets a new street lamp every year</h3>
<p>In a small village something is improved every year. One year a lamp at the dark corner. The next year a kerb that has been lowered. Then a bench at the bus stop. No single thing is a sensation. But whoever comes back after ten years notices that they no longer stumble anywhere.</p>
<p>TypeScript grows in the same way. A new version comes every few months, and each one clears away a few stumbling blocks. This chapter goes along the road from 5.0, from the year 2023, to 7.0 from 2026. You do not have to know everything. But if you know that the dark corner has a lamp now, you no longer need to carry a torch.</p>
<div class="viz" data-viz="flow" data-k="path"></div>
<p>The picture shows the three stages. In the 5 series many small improvements were added. Version 6.0 is a bridge: it is the last one written in JavaScript and prepares for what is coming. Version 7.0 is the same language with a new engine. Press Play to go along the road from one stage to the next.</p>
<div class="tw"><table class="jt"><tr><th>Version</th><th>Headline features</th></tr>
<tr><td>5.0</td><td>standard decorators, const type parameters, extends with several configs, moduleResolution bundler, verbatimModuleSyntax</td></tr>
<tr><td>5.1 to 5.3</td><td>unrelated getter and setter types, <code>using</code> declarations, decorator metadata, import attributes</td></tr>
<tr><td>5.4 and 5.5</td><td>NoInfer, narrowing in closures, inferred type predicates, regex checking, isolatedDeclarations</td></tr>
<tr><td>5.6 and 5.7</td><td>always truthy checks, iterator helper types, never initialised variables, rewriteRelativeImportExtensions</td></tr>
<tr><td>5.8 and 5.9</td><td>erasableSyntaxOnly, require of ES modules under nodenext, import defer, module node20, a short tsc --init</td></tr>
<tr><td>6.0</td><td>new defaults, target es2025, Temporal and upsert types, #/ subpath imports, many deprecations</td></tr>
<tr><td>7.0</td><td>native compiler in Go, parallel checking, deprecated options removed</td></tr></table></div>
<p>Use the table for looking things up. If you find something in a project that you do not know, look in which version it was added. This also answers a common question: &ldquo;Why does this not work for me?&rdquo; Usually there is an older version in the project.</p>
<p class="key">Each version removes a few stumbling blocks. Read the overview once, so that you know what exists, and look up the details when you need them.</p>
<p>All the examples in this chapter were checked with version 7 and run on Node.js 26. If you use an older version, compare the number at the heading.</p>
''', kw=['TypeScript releases', 'TypeScript 5', 'TypeScript 6', 'TypeScript 7', 'release history', 'what is new', 'upgrade']),
    part('ts50', '🔒', 'TypeScript 5.0: const type parameters', '''
<h3>The cloakroom attendant who remembers exactly</h3>
<p>You hand in three things: a red scarf, a black umbrella and a grey hat. One attendant writes down &ldquo;three items of clothing&rdquo;. The other writes &ldquo;red scarf, black umbrella, grey hat&rdquo;. If you ask later whether a green coat was among them, only the second can say no.</p>
<p>Suppose you write a function that takes a list of roles. If you hand in &ldquo;admin&rdquo;, &ldquo;qa&rdquo; and &ldquo;viewer&rdquo;, an ordinary generic remembers only &ldquo;a list of texts&rdquo;. Up to now each caller had to write <code>as const</code> behind the list so that the exact words were kept. Everybody forgets that at some point.</p>
<p>Since 5.0 you write it once, on the function: <code>&lt;const T …&gt;</code>.</p>
[[constparams]]
<p><code>exact</code> and <code>loose</code> contain the same thing. In the output they look alike. Only the notes in the margin differ. From <code>exact</code> a type can be derived, <code>Role</code>, with exactly three words. &ldquo;qaa&rdquo; is not one of them, and that is noticed. From <code>loose</code> only &ldquo;some text&rdquo; would have come, and the mistake would have gone through.</p>
<p>It is a typical improvement of this kind. The work moves from the many who call to the one who writes the function.</p>
<p class="key">A const in front of the type parameter keeps the exact words of the caller. Whoever writes the function takes care of it once, and nobody has to think of as const any more.</p>
''', kw=['const type parameters', 'TypeScript 5.0', 'literal inference', 'as const', 'standard decorators']),
    part('ts52', '🧹', 'TypeScript 5.2 and 5.3: using and import attributes', '''
<h3>The door that closes itself</h3>
<p>In an old block of flats a sign hangs on the front door: &ldquo;Please close!&rdquo; There are people who do it and people who have their hands full. Eventually the management has a door closer fitted. Now the door closes behind everybody, also if somebody runs out in a hurry.</p>
<p>In programs there are many such doors. You open a connection to a database, start a browser, create a folder. At the end you have to clean up. The sign is called <code>try … finally</code>, and it works as long as everybody thinks of it. The door closer is called <b>using</b>.</p>
[[using]]
<p>An object that can be closed gets a method with the special name <code>Symbol.dispose</code>. If you create it with <code>using</code> instead of <code>const</code>, this method is called as soon as the block ends, no matter how.</p>
<p>In <code>report</code> two connections are opened, then an error occurs. Look at the output. First &ldquo;close audit&rdquo; appears, then &ldquo;close orders&rdquo;, and only then the message about the error. The one opened last is closed first, as when you leave a house: first the door of the flat, then the front door.</p>
<p>For things for which closing takes time there is <code>await using</code> with <code>Symbol.asyncDispose</code>. With the browser you see it at the end.</p>
<div class="viz" data-viz="lanes" data-k="dispose"></div>
<p>Go through the animation slowly and watch the lane with the open resources. In the moment of the error both are still open. The cleaning up happens between the error and the place where it is caught.</p>
<h3>A label on the tin</h3>
<p>The second new feature is small. If you want to read a JSON file like a module, you write beside it what it is: <code>with { type: "json" }</code>. It is a label on a tin that otherwise looks like all the others.</p>
[[attributes]]
<p>TypeScript looks into the file and knows its shape. <code>users[0]?.phone</code> does not exist in it, and that is circled in red. So your test data are checked too without your having described them.</p>
<p>The reason for the label is safety. Without it, somebody could swap a harmless file for a program under the same name, and it would simply be run.</p>
<p class="key">With using things are closed by themselves when the block ends, in reverse order and also after an error. JSON files are imported with a label.</p>
''', qa=True, qa_why='Browsers, pages and connections that are always closed, even when an assertion fails, stop leaks that slow down whole test runs.',
        kw=['using', 'await using', 'Symbol.dispose', 'Symbol.asyncDispose', 'explicit resource management', 'TypeScript 5.2', 'import attributes', 'with type json', 'TypeScript 5.3']),
    part('ts54', '🎯', 'TypeScript 5.4 and 5.5: smarter inference', '''
<h3>The rule must not come from the exception</h3>
<p>A club has a list of accepted sports: football, handball, tennis. On a form it says: &ldquo;If nothing is ticked, enter this one,&rdquo; and somebody has written &ldquo;chess&rdquo;. A badly thought-out program concludes from this that chess is now also on the list. After all, it appears on the form.</p>
<p>That is what happened to TypeScript. From all the inputs of a function it worked out together what T could be. If the fallback was &ldquo;safari&rdquo;, then &ldquo;safari&rdquo; was simply added. With <b>NoInfer</b> you say: this input has to follow the rule but must not help to make it.</p>
[[noinfer]]
<p>The list has three browsers, the fallback &ldquo;chromium&rdquo; fits. In the last line &ldquo;safari&rdquo; is not on the list, and now it is noticed.</p>
<p>The second part concerns narrowing. You check that something is a text, and in a small function inside <code>map</code> TypeScript had already forgotten it. Now it remembers, provided that nothing is changed afterwards.</p>
<h3>Sorting out what is empty</h3>
<p>You have a list with gaps and throw the gaps out. Every person now sees that there are no gaps left. TypeScript did not see it for years. You had to add a type predicate or silence it.</p>
[[predicates]]
<p>Since 5.5 it draws the conclusion by itself. <code>rows.filter((r) =&gt; r != null)</code> is a list without gaps. It is probably the improvement for which most people simply deleted a line. Write the check as clearly as here, though. With a shorter <code>filter(Boolean)</code> it does not work.</p>
[[regex]]
<p>And the third: regular expressions are read along too. In <code>broken</code> there is a reference to a group that is called differently, in <code>flags</code> a letter stands twice. In the past you noticed this only when running, and in the first case perhaps not at all, as the pattern simply never matched.</p>
<p class="key">NoInfer keeps an input from making the rule. A filter for null and undefined now narrows by itself, and regular expressions are checked for mistakes.</p>
''', qa=True, qa_why='Filtering test data and writing locator or log patterns are daily work. These checks catch the mistakes early.',
        kw=['NoInfer', 'TypeScript 5.4', 'closure narrowing', 'inferred type predicates', 'filter', 'TypeScript 5.5', 'regular expression checking', 'named groups']),
    part('ts56', '🚨', 'TypeScript 5.6 to 5.9: fewer silent mistakes', '''
<h3>The question that is always answered with yes</h3>
<p>At the entrance to a museum there is a sensor to count visitors. It is mounted so badly that it always sees the pillar opposite. It reports &ldquo;visitor&rdquo; at every glance. Nobody notices for a long time, since there really are visitors.</p>
<p>In programs this mistake looks like this: <code>if (isLoggedIn)</code>. It is meant to ask whether somebody is logged in. But the brackets are missing. The question is whether the function exists, and it always does. So everybody is logged in.</p>
[[truthy]]
<p>In the output you see that &ldquo;forgot the ()&rdquo; was printed. The condition was true, as always. The second line has a pattern without a text it is supposed to be compared with, and that too is always true.</p>
<p>For testers this is particularly nasty. A helper with this mistake makes a check that can never fail. It is green for months.</p>
<p>In addition, the helpers of iterators have types now, and in the last lines you see them in a chain.</p>
[[uninit]]
<p>The next improvement finds variables to which nobody has ever assigned anything. <code>total</code> is declared and used in a function, but nowhere is there an equals sign. In the past TypeScript trusted that this would happen somewhere. With <code>baseURL</code> it really does, and there it stays quiet.</p>
[[defer]]
<p><code>import defer</code> finally is for heavy modules. The module is prepared but runs only when you use something of it for the first time. It is like a deck chair that you bring along and unfold only when the sun comes out. The start becomes quicker, above all with tools that offer a lot and of which only a little is used each time.</p>
<p class="key">TypeScript now reports conditions that are always true, such as a function without brackets, and variables that nobody ever fills. Both used to make tests green that check nothing.</p>
''', kw=['always truthy', 'TypeScript 5.6', 'iterator helpers', 'never initialized', 'TypeScript 5.7', 'erasableSyntaxOnly', 'TypeScript 5.8', 'import defer', 'TypeScript 5.9']),
    part('ts60', '🌉', 'TypeScript 6.0: the bridge release', '''
<h3>The last house before the bridge</h3>
<p>Before a long bridge there is an inn. Whoever wants to cross stops there, checks the luggage and leaves behind what is not allowed on the other side. On the bridge there is no turning back with a wide cart.</p>
<p>Version 6.0 is this inn. It is the last one written in JavaScript. It still understands everything old but says: &ldquo;This will no longer be possible on the other side.&rdquo; Whoever tidies up here crosses over without any trouble.</p>
[[ts60]]
<p>There is something new as well: types for things that Node.js and browsers can already do. <code>getOrInsert</code> replaces the little dance &ldquo;if it is not in there yet, put in zero, then count up&rdquo;. <code>RegExp.escape</code> makes a harmless pattern out of any text, even one with brackets and dollar signs. And <b>Temporal</b> is the new way of calculating with dates. 23 March plus six months is 23 September, and there are 184 days in between.</p>
<p>For a new project, three defaults have changed: strict from the start, modern modules, modern JavaScript. In the past you had to switch on all of this yourself.</p>
<p>What is no longer possible on the other side are above all old targets: JavaScript from before 2015, module formats from the time before modules, and <code>baseUrl</code>. With one setting you can postpone the warnings for a while. That is a bed at the inn and not a flat.</p>
<p class="key">Version 6.0 is the bridge. Update to it first, clear away all the warnings, and then the step to 7.0 is small.</p>
''', qa=True, qa_why='Temporal ends date bugs in test data, and RegExp.escape makes locators built from user text safe.',
        kw=['TypeScript 6.0', 'es2025', 'Temporal', 'Map.getOrInsert', 'upsert', 'RegExp.escape', 'deprecations', 'ignoreDeprecations', 'new defaults']),
    part('ts70', '🚀', 'TypeScript 7.0: the native compiler', '''
<h3>The same mill with a new wheel</h3>
<p>A mill has ground flour for a hundred years with a wooden wheel. The flour is good. Then the miller has a steel turbine fitted. The grain is the same, the flour is the same, the sacks are the same. Only that what took all day is now finished before lunch.</p>
<p>Version 7.0 is the turbine. The compiler was written in JavaScript and has been transferred to the language Go. Nothing has changed in TypeScript itself. Your code stays as it is. But the check is typically eight to twelve times as fast. With the source code of VS Code it was 125.7 seconds and is now 10.6.</p>
<p>This is more than convenience. If a check takes two minutes, you run it before going home. If it takes ten seconds, you run it all the time.</p>
[[ts70]]
<p>First the version is asked for, 7.0.2. Then two helpers check at the same time and find a mistake. In the third attempt somebody wants to produce JavaScript for very old browsers and is told that this no longer exists. The wide cart is standing in front of the bridge.</p>
<div class="tw"><table class="jt"><tr><th>New in 7.0</th><th>Use</th></tr>
<tr><td><code>--checkers N</code></td><td>split type checking across N workers</td></tr>
<tr><td><code>--builders N</code></td><td>build N referenced projects at the same time</td></tr>
<tr><td><code>--singleThreaded</code></td><td>turn parallelism off, for debugging or small CI machines</td></tr></table></div>
<p>The three settings are about how many mill wheels turn at once. Leave the defaults as they are to begin with. Only on a small build machine is it worthwhile to reduce the number.</p>
<div class="note">Tools that call the compiler from JavaScript, such as some lint rules and code generators, have no stable API in 7.0 yet. The <code>@typescript/typescript6</code> package keeps the 6.0 compiler available as <code>tsc6</code> until 7.1.</div>
<p>The note names the one real catch. Some tools do not just call TypeScript but reach inside it, certain rules of linters for example. Until they have been adapted, they need the old version beside the new one. So have a look before changing over at which of your tools do that.</p>
<h3>A second example: the seed catalogue of Ærø</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Lisbeth and Anders send out seeds from the Danish island of Ærø, 1,400 kinds of vegetables and flowers. The program for the catalogue has 900 files of TypeScript, and it was set up with version 5.1. A check takes 70 seconds. Anders usually skips it. &ldquo;I will see it in the build anyway,&rdquo; he says.</p>
<p>In November there is an incident. In the catalogue all the seeds are marked as &ldquo;available&rdquo;, even those that have been sold out for weeks. 160 orders have to be cancelled by email. The cause is a single line: <code>if (inStock)</code>. <code>inStock</code> was once a value and has been a function for three weeks. The brackets are missing.</p>
<p>Lisbeth reads the overview of the versions that evening. She finds the sentence about conditions that are always true, version 5.6. Their own is 5.1. &ldquo;The dark corner has had a lamp for two years,&rdquo; she says.</p>
<p>They go step by step. First to 5.9. There are 14 new red circles. The line with <code>inStock</code> is among them, and two more like it that nobody had noticed yet. Then to 6.0. It lists five settings that will disappear. Four they simply delete, for the fifth, <code>baseUrl</code>, they change the imports. It takes a day. The last step, to 7.0, takes ten minutes. One tool complains, a generator for the price list. For it they keep the old version until spring.</p>
<p>The check now takes seven seconds. Anders has it run with every save. He does not mention it, but he no longer skips it.</p>
<h3>A wrong belief: we stay with what works</h3>
<p>It sounds sensible never to change a running system. But with each version that you leave out, the next step gets bigger, and in the meantime you carry on stumbling at corners that have long had a lamp. Update in small steps, one version at a time, and look at the new red circles as a present. Each of them is something that had been wrong already.</p>
<p class="key">Version 7.0 is the same language with a much faster compiler. Go through 6.0, clear away the old settings, and check beforehand which tools reach inside the compiler.</p>
<h3>What you should take with you</h3>
<p>Many small lamps make a safe road. An exact attendant remembers the red scarf. Doors that close themselves are better than signs. The exception does not make the rule. A question that is always answered with yes is not a question. Before the bridge there is an inn, and behind it the mill grinds the same flour ten times as fast.</p>
<p>Something for today: look with <code>npx tsc --version</code> at which version you are using in a project. Find it in the table and read what has been added since then. Choose the one thing that would have saved you a mistake in the last few months, and take it as your reason for the update.</p>
''', kw=['TypeScript 7', 'native compiler', 'Go port', 'Project Corsa', '--checkers', '--builders', '--singleThreaded', 'faster builds', '@typescript/typescript6']),
]

INFO = {'title': 'Small releases, big savings', 'panels': [
    panel([['e', '🧹'], ['t', 'using db = openDb()', {'b': 1, 'size': 11}]], '5.2', 'Cleanup that runs by itself.', 'Even when a test throws.'),
    panel([['e', '🎯'], ['t', 'filter(r => r != null)', {'b': 1, 'size': 11}]], '5.5', 'Filters narrow types.', 'Regexes are checked too.'),
    panel([['e', '🌉'], ['t', 'Temporal.PlainDate', {'b': 1, 'size': 11}]], '6.0', 'New defaults and new APIs.', 'Old options deprecated.'),
    panel([['e', '🚀'], ['t', 'tsc --checkers 4', {'b': 1}]], '7.0', 'Native and parallel.', 'Up to 10 times faster.')],
    'remember': 'Use using for cleanup, const type parameters and NoInfer for precise generics, let filters narrow by themselves, fix 6.0 deprecation warnings, then enjoy the speed of TypeScript 7.'}

REAL = [
    ['🎭', 'A Playwright team', 'Wraps every extra browser context in await using, so contexts close even when an expect fails, and the suite stopped running out of memory.'],
    ['📅', 'A booking test suite', 'Replaced hand written date maths with Temporal, and the tests stopped failing on the last day of each month.'],
    ['⚡', 'A large monorepo', 'Moved to TypeScript 7 after fixing 6.0 deprecations, and its CI type check dropped from minutes to seconds.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers what is new in TypeScript from 5.0 to 7.0, each feature checked by the real compiler and run on Node.',
        'यह अध्याय TypeScript 5.0 से 7.0 तक क्या नया है बताता है, हर feature असली compiler से जांचा और Node पर चलाया गया।',
        'TypeScript 5.0 ರಿಂದ 7.0 ವರೆಗೆ ಹೊಸದು ಈ ಅಧ್ಯಾಯದಲ್ಲಿ.',
        'TypeScript 5.0 ରୁ 7.0 ପର୍ଯ୍ୟନ୍ତ ନୂଆ ଏହି ଅଧ୍ୟାୟରେ।',
        'يغطي هذا الفصل الجديد في TypeScript من 5.0 إلى 7.0، وكل ميزة يفحصها المترجم الحقيقي وتعمل على Node.',
        'Dieses Kapitel zeigt die Neuerungen von TypeScript 5.0 bis 7.0, jede vom echten Compiler geprüft und auf Node ausgeführt.'),
    say('overview', 'Overview', 'TypeScript 5 added many small features, 6.0 is the bridge with new defaults and deprecations, and 7.0 is the fast native compiler.',
        'TypeScript 5 ने कई छोटे features जोड़े, 6.0 नए defaults और deprecations वाला पुल है, और 7.0 तेज़ native compiler है।',
        'TypeScript 5 ಸಣ್ಣ features, 6.0 ಸೇತುವೆ, 7.0 ವೇಗದ native compiler.',
        'TypeScript 5 ଛୋଟ features, 6.0 ସେତୁ, 7.0 ଦ୍ରୁତ native compiler।',
        'أضاف TypeScript 5 ميزات صغيرة كثيرة، و6.0 جسر بقيم افتراضية جديدة وإهمالات، و7.0 هو المترجم الأصلي السريع.',
        'TypeScript 5 brachte viele kleine Features, 6.0 ist die Brücke mit neuen Standards, 7.0 der schnelle native Compiler.'),
    say('ts50', 'TypeScript 5.0', 'A const type parameter keeps exact literal types for every caller, without as const.',
        'const type parameter हर caller के लिए सटीक literal types रखता है, बिना as const के।',
        'const type parameter literal types ಉಳಿಸುತ್ತದೆ.',
        'const type parameter literal types ରଖେ।',
        'يحفظ معامل النوع الثابت الأنواع الحرفية الدقيقة لكل مستدعٍ دون as const.',
        'Ein const-Typparameter behält für jeden Aufrufer genaue Literaltypen, ohne as const.'),
    say('ts52', 'using', 'using disposes of a resource when the block ends, even after an error, newest first. Import attributes load JSON with its type.',
        'using block खत्म होने पर resource बंद करता है, error के बाद भी, नया पहले। Import attributes JSON को उसके type के साथ लाते हैं।',
        'using block ಮುಗಿದಾಗ resource ಮುಚ್ಚುತ್ತದೆ.',
        'using block ଶେଷ ହେଲେ resource ବନ୍ଦ କରେ।',
        'يتخلص using من المورد عند انتهاء الكتلة حتى بعد خطأ، الأحدث أولًا، وتحمّل سمات الاستيراد ملفات JSON بنوعها.',
        'using gibt eine Ressource am Blockende frei, auch nach einem Fehler, die neueste zuerst. Import-Attribute laden JSON mit Typ.'),
    say('ts54', 'Inference', 'NoInfer stops an argument from widening a type parameter. Filters with a null check now narrow the array type by themselves.',
        'NoInfer किसी argument को type parameter चौड़ा करने से रोकता है। Null check वाले filters अब खुद array type narrow करते हैं।',
        'NoInfer type widening ತಡೆಯುತ್ತದೆ. filter ಈಗ narrow ಮಾಡುತ್ತದೆ.',
        'NoInfer type widening ରୋକେ। filter ବର୍ତ୍ତମାନ narrow କରେ।',
        'يمنع NoInfer وسيطًا من توسيع معامل النوع، وتضيّق المرشحات ذات فحص null نوع المصفوفة بنفسها الآن.',
        'NoInfer verhindert, dass ein Argument den Typparameter erweitert. Filter mit Null-Prüfung engen den Array-Typ jetzt selbst ein.'),
    say('ts56', 'Fewer mistakes', 'Conditions that are always true, such as a function used without calling it, and variables never assigned are now errors.',
        'हमेशा true रहने वाली conditions, जैसे बिना call किया function, और कभी assign न हुए variables अब errors हैं।',
        'ಯಾವಾಗಲೂ true condition ಈಗ error.',
        'ସର୍ବଦା true condition ବର୍ତ୍ତମାନ error।',
        'أصبحت الشروط الصحيحة دائمًا، مثل دالة بلا استدعاء، والمتغيرات التي لا تُسند أبدًا أخطاء الآن.',
        'Immer wahre Bedingungen, etwa eine nicht aufgerufene Funktion, und nie zugewiesene Variablen sind jetzt Fehler.'),
    say('ts60', 'TypeScript 6.0', 'TypeScript 6 sets strict and modern defaults, adds types for Temporal, getOrInsert and RegExp escape, and deprecates old options.',
        'TypeScript 6 strict और आधुनिक defaults रखता है, Temporal, getOrInsert और RegExp escape के types जोड़ता है, और पुराने options deprecate करता है।',
        'TypeScript 6 ಹೊಸ defaults, Temporal types, ಹಳೆಯ options deprecate.',
        'TypeScript 6 ନୂଆ defaults, Temporal types, ପୁରୁଣା options deprecate।',
        'يضبط TypeScript 6 قيمًا افتراضية صارمة وحديثة، ويضيف أنواع Temporal وgetOrInsert وRegExp.escape، ويهمل الخيارات القديمة.',
        'TypeScript 6 setzt strenge, moderne Standards, bringt Typen für Temporal, getOrInsert und RegExp.escape und markiert alte Optionen als veraltet.'),
    say('ts70', 'TypeScript 7.0', 'TypeScript 7 is the native compiler. Builds are about ten times faster, checking can run in parallel, and deprecated options are now errors.',
        'TypeScript 7 native compiler है। Builds लगभग दस गुना तेज़, checking parallel, और deprecated options अब errors हैं।',
        'TypeScript 7 native, ಹತ್ತು ಪಟ್ಟು ವೇಗ.',
        'TypeScript 7 native, ଦଶ ଗୁଣ ଦ୍ରୁତ।',
        'TypeScript 7 هو المترجم الأصلي، والبناء أسرع بنحو عشر مرات، والفحص متوازٍ، والخيارات المهملة أخطاء الآن.',
        'TypeScript 7 ist der native Compiler. Builds sind etwa zehnmal schneller, Prüfung läuft parallel, veraltete Optionen sind jetzt Fehler.'),
    say('practice', 'Hands-on', 'Practise a disposable stack, an upsert counter, safe regex escaping and finding deprecated options in a config.',
        'Disposable stack, upsert counter, सुरक्षित regex escaping और config में deprecated options खोजने का अभ्यास करें।',
        'Disposable stack, upsert counter, regex escape ಅಭ್ಯಾಸ.',
        'Disposable stack, upsert counter, regex escape ଅଭ୍ୟାସ।',
        'تدرّب على مكدس قابل للتخلص وعداد upsert وتهريب التعابير النمطية وإيجاد الخيارات المهملة.',
        'Übe einen Disposable-Stack, einen Upsert-Zähler, sicheres Regex-Escaping und das Finden veralteter Optionen.'),
]

QUIZ = [
    quiz('e', 'What does <code>using conn = openDb()</code> guarantee?', ['conn is disposed when the block ends, even after an error', 'conn is cached', 'conn is opened lazily', 'conn is shared between files'], 0, 'Explicit resource management.', 'It calls conn[Symbol.dispose]().'),
    quiz('e', 'Which TypeScript version is the native compiler written in Go?', ['7.0', '6.0', '5.9', '5.0'], 0, 'The newest.', '6.0 is the last JavaScript based compiler.'),
    quiz('e', 'What does <code>with { type: "json" }</code> on an import do?', ['Tells the runtime the file is JSON', 'Validates the JSON against a schema', 'Converts JSON to YAML', 'Makes the import lazy'], 0, 'Import attributes.', 'Node requires it for JSON imports in ES modules.'),
    quiz('m', 'What is the type of <code>[1, null, 2].filter(x =&gt; x !== null)</code> since TypeScript 5.5?', ['number[]', '(number | null)[]', 'unknown[]', 'never[]'], 0, 'Inferred type predicate.', 'The arrow function is inferred as x is number.'),
    quiz('m', 'Why is <code>if (isLoggedIn)</code> an error in TypeScript 5.6?', ['A function is always truthy, so the call was probably forgotten', 'Functions cannot be in if', 'isLoggedIn is undefined', 'if needs a boolean variable'], 0, 'Always true.', 'The fix is isLoggedIn().'),
    quiz('m', 'What does <code>NoInfer&lt;T&gt;</code> on the fallback parameter prevent?', ['The fallback widening T to accept a wrong value', 'T from being used', 'The function from being generic', 'Default values'], 0, 'Inference source.', 'T is decided only by the supported list.'),
    quiz('m', 'In what order are two <code>using</code> resources disposed?', ['Newest first, like a stack', 'Oldest first', 'In parallel', 'In random order'], 0, 'Last in, first out.', 'audit closed before orders in the example.'),
    quiz('h', 'What does <code>"ignoreDeprecations": "6.0"</code> do?', ['Silences 6.0 deprecation warnings during a migration', 'Turns on TypeScript 6 features', 'Downgrades to 6.0', 'Removes deprecated code'], 0, 'Temporary.', 'In 7.0 the deprecated options are errors and cannot be silenced.'),
    quiz('h', 'What does <code>--checkers 4</code> do in TypeScript 7?', ['Runs type checking in 4 parallel workers', 'Checks 4 files only', 'Runs 4 linters', 'Retries 4 times'], 0, 'Parallel checking.', '--builders does the same for referenced projects.'),
    quiz('h', 'What does <code>RegExp.escape(text)</code> return?', ['The text with regex special characters escaped', 'A RegExp object', 'The text in upper case', 'The number of matches'], 0, 'Safe patterns.', 'Use it before putting user text into new RegExp().'),
    quiz('x', 'Which option was deprecated in 6.0 and removed in 7.0?', ['target es5', 'strict', 'noEmit', 'lib'], 0, 'Old output targets.', 'Also baseUrl, outFile and moduleResolution node10.'),
    quiz('x', 'Why might a tool still need <code>@typescript/typescript6</code>?', ['TypeScript 7.0 has no stable JavaScript API until 7.1', 'TypeScript 7 cannot check files', 'It is faster', 'It supports Go'], 0, 'Programmatic API.', 'Language services and code generators may call the compiler from JavaScript.'),
]

CALC = [
    calc('e', 'Three resources are opened with using in one block. How many dispose calls run when the block ends?', '3', 'One per resource.', ['Each using declaration registers one cleanup.']),
    calc('e', 'Map.getOrInsert counts ["pass", "fail", "pass", "pass"]. What is the count for pass?', '3', 'Count the passes.', ['pass appears 3 times.']),
    calc('m', 'A build took 125.7 s and now takes 10.6 s. How many seconds are saved per build?', '115.1', 'Subtract.', ['<span class="eq">125.7 − 10.6 = 115.1 s</span>']),
    calc('m', 'CI runs 40 type checks a day, each saving 115.1 s. About how many minutes a day is that, to the nearest whole number?', '77', 'Multiply, then divide by 60.', ['<span class="eq">40 × 115.1 = 4604 s</span>', '<span class="eq"><span class="fr"><i>4604</i><i>60</i></span> ≈ 77 min</span>']),
    calc('h', 'How many days are there from 2026-03-23 to 2026-09-23?', '184', 'Count month by month: 31 + 30 + 31 + 30 + 31 + 31.', ['<span class="eq">8 + 30 + 31 + 30 + 31 + 31 + 23 = 184</span>', 'Days left in March, then April to August, then 23 days of September.']),
    calc('h', 'A const type parameter keeps ["admin", "qa", "viewer"]. How many members does the Role union have?', '3', 'One per literal.', ['"admin" | "qa" | "viewer".']),
    calc('x', 'A 4 core CI machine checks a project in 24 s single threaded. With --checkers 4 and 75 percent efficiency, about how many seconds does it take?', '8', 'Ideal time divided by efficiency.', ['<span class="eq"><span class="fr"><i>24</i><i>4</i></span> = 6 s ideal</span>', '<span class="eq"><span class="fr"><i>6</i><i>0.75</i></span> = 8 s</span>']),
]

EX = [
    ex('stack', 'e', 'A disposable stack', '<p>Write <code>runWith(names)</code> that "opens" each name in order by pushing <code>"open NAME"</code> to a log, then closes them in reverse order by pushing <code>"close NAME"</code>, and returns the log. This is what several <code>using</code> lines do.</p>',
       'function runWith(names) {\n  \n}\n',
       [('runWith(["orders", "audit"])', ['open orders', 'open audit', 'close audit', 'close orders']), ('runWith([])', []), ('runWith(["a"])', ['open a', 'close a'])],
       'function runWith(names) {\n  const log = names.map(n => `open ${n}`);\n  for (const n of [...names].reverse()) log.push(`close ${n}`);\n  return log;\n}', hint='Map to open lines, then loop over a reversed copy.', why='Cleanup in reverse order means later resources, which may depend on earlier ones, close first.'),
    ex('upsert', 'm', 'Count with getOrInsert', '<p>Write <code>countAll(words)</code> that returns a plain object of counts. Use a Map with <code>getOrInsert</code> if you like, then convert it with <code>Object.fromEntries</code>.</p>',
       'function countAll(words) {\n  \n}\n',
       [('countAll(["pass", "fail", "pass"])', {'pass': 2, 'fail': 1}), ('countAll([])', {}), ('countAll(["skip"])', {'skip': 1})],
       'function countAll(words) {\n  const m = new Map();\n  for (const w of words) m.set(w, m.getOrInsert(w, 0) + 1);\n  return Object.fromEntries(m);\n}', hint='<code>m.getOrInsert(w, 0)</code> returns the old count or inserts 0.', why='Upsert removes the "check, then set a default" dance that often hides off by one bugs.'),
    ex('escape', 'h', 'Find text safely', '<p>Write <code>countMatches(haystack, needle)</code> that counts how many times <code>needle</code> appears in <code>haystack</code>, treating it as plain text even if it contains characters such as <code>(</code>, <code>$</code> or <code>.</code>. Use <code>RegExp.escape</code>.</p>',
       'function countMatches(haystack, needle) {\n  \n}\n',
       [('countMatches("price (in $) and price (in $)", "price (in $)")', 2), ('countMatches("a.b.c", ".")', 2), ('countMatches("none here", "x+")', 0)],
       'function countMatches(haystack, needle) {\n  return (haystack.match(new RegExp(RegExp.escape(needle), "g")) || []).length;\n}', hint='Build the regex from the escaped needle with the g flag.', why='Without escaping, "." matches every character and "(in $)" is not even valid.'),
    ex('deprecated', 'x', 'Find options TypeScript 7 removed', '<p>Write <code>removedOptions(compilerOptions)</code> that returns the names of problems, in this order of checks: <code>"baseUrl"</code> if set, <code>"outFile"</code> if set, <code>"target es5"</code> if target is <code>"es5"</code> (any case), <code>"moduleResolution node10"</code> if it is <code>"node10"</code> or <code>"node"</code>, and <code>"moduleResolution classic"</code> if it is <code>"classic"</code>.</p>',
       'function removedOptions(compilerOptions) {\n  \n}\n',
       [('removedOptions({ baseUrl: ".", target: "ES5", moduleResolution: "node" })', ['baseUrl', 'target es5', 'moduleResolution node10']), ('removedOptions({ strict: true })', []), ('removedOptions({ outFile: "a.js", moduleResolution: "classic" })', ['outFile', 'moduleResolution classic'])],
       'function removedOptions(o) {\n  const out = [];\n  if (o.baseUrl !== undefined) out.push("baseUrl");\n  if (o.outFile !== undefined) out.push("outFile");\n  if (String(o.target).toLowerCase() === "es5") out.push("target es5");\n  const mr = String(o.moduleResolution).toLowerCase();\n  if (mr === "node10" || mr === "node") out.push("moduleResolution node10");\n  if (mr === "classic") out.push("moduleResolution classic");\n  return out;\n}', hint='One if per rule, in the given order. Lower case strings before comparing.', why='A small script like this can scan every tsconfig in a monorepo before the TypeScript 7 upgrade.'),
]

T = {
    'slug': 'ts-whats-new', 'title': 'What is new in TypeScript: 5.0 to 7.0', 'short': 'What is new up to TS 7', 'emoji': '🆕', 'module': MODULE, 'minutes': 22,
    'lead': 'TypeScript changes quickly, and each release removes a little more friction. This chapter walks from TypeScript 5.0 to 7.0: const type parameters, using for automatic cleanup, import attributes, NoInfer, filters that narrow by themselves, regex and truthiness checks, the ES2025 and Temporal types of 6.0, and the native, parallel TypeScript 7 compiler, each checked by the real compiler and run on Node.js.',
    'desc': 'What is new in TypeScript 5.0 to 7.0: const type parameters, using and await using, import attributes, NoInfer, inferred type predicates, regex checking, always truthy checks, iterator helpers, never initialised variables, import defer, TypeScript 6.0 defaults, Temporal, Map.getOrInsert, RegExp.escape and deprecations, and the native TypeScript 7 compiler with --checkers and --builders.',
    'summary': 'A release table from 5.0 to 7.0, const type parameters, using with an animated cleanup order, JSON import attributes, NoInfer and closure narrowing, inferred type predicates and regex checks, truthiness and never initialised checks, iterator helpers, import defer, 6.0 runtime types and deprecations, and the TypeScript 7 compiler with parallel checking.',
    'keywords': ['TypeScript 5.0', 'TypeScript 5.5', 'TypeScript 6.0', 'TypeScript 7.0', 'using', 'Symbol.dispose', 'import attributes', 'NoInfer', 'inferred type predicates', 'Temporal', 'getOrInsert', 'RegExp.escape', 'native compiler', '--checkers', 'what is new'],
    'qa_intro': 'Several of these features exist mainly to prevent the bugs test code is full of: leaked browsers, forgotten function calls in conditions, wrong regex patterns and null rows in filtered data.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
