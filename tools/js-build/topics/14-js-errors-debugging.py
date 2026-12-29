# Chapter 14: errors in depth, async failures, debugging tools, structured logging and source maps.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional style, metaprogramming and Node.js in depth.')

CODES = {
    'builtin': run('''
const cases = [
  () => null.length,                         // TypeError: wrong kind of value
  () => notDefinedAnywhere,                  // ReferenceError: unknown name
  () => new Array(-1),                       // RangeError: value out of range
  () => JSON.parse("{bad json}"),            // SyntaxError: at run time, from a parser
  () => decodeURIComponent("%"),             // URIError
  () => { throw new AggregateError([new Error("a"), new Error("b")], "2 checks failed"); },
];
for (const fn of cases) {
  try { fn(); }
  catch (e) { console.log(e.constructor.name.padEnd(15), e.message, e.errors ? `(${e.errors.length} inside)` : ""); }
}
''', 'The built in error types'),
    'custom': run('''
// A small hierarchy: catch the family, or one exact kind
class AppError extends Error {
  constructor(message, { code, cause, details } = {}) {
    super(message, { cause });
    this.name = new.target.name;             // "ValidationError", not "Error"
    this.code = code;
    this.details = details;
  }
}
class ValidationError extends AppError {}
class HttpError extends AppError {
  constructor(status, url) { super(`HTTP ${status} from ${url}`, { code: `HTTP_${status}` }); this.status = status; }
  get retryable() { return this.status >= 500 || this.status === 429; }
}

function placeOrder(qty) {
  if (!Number.isInteger(qty) || qty < 1) throw new ValidationError("qty must be a whole number from 1", { code: "BAD_QTY", details: { qty } });
  throw new HttpError(503, "/api/orders");
}

for (const qty of [0, 2]) {
  try { placeOrder(qty); }
  catch (e) {
    if (e instanceof ValidationError) console.log("fix the input:", e.code, e.details);
    else if (e instanceof HttpError) console.log(e.name, e.message, "| retry?", e.retryable);
    console.log("  still an Error:", e instanceof Error, "| an AppError:", e instanceof AppError);
  }
}

// Wrap low level errors with cause so no detail is lost
try {
  try { JSON.parse("<html>502 Bad Gateway</html>"); }
  catch (e) { throw new AppError("Could not read the orders response", { code: "BAD_BODY", cause: e }); }
} catch (e) {
  console.log(`${e.name}: ${e.message}\\n  caused by ${e.cause.name}: ${e.cause.message.split(",")[0]}`);
}
''', 'Custom errors with code and cause'),
    'async-errors': run('''
// 1. try and catch does not reach a callback that runs later
try {
  setTimeout(() => { try { throw new Error("inside the timer"); } catch (e) { console.log("caught inside the callback:", e.message); } }, 0);
} catch { console.log("this outer catch never runs"); }

// 2. With await, a rejected promise becomes a normal throw
async function loadUser() { throw new Error("401 Unauthorized"); }
try { await loadUser(); } catch (e) { console.log("await turns rejection into throw:", e.message); }

// 3. Without await, the rejection escapes the try block
try { loadUser().catch(e => console.log("only .catch sees it:", e.message)); }
catch { console.log("never reached"); }

// 4. finally runs whatever happens, which is where clean up belongs
async function withBrowser() {
  try { throw new Error("assertion failed"); }
  finally { console.log("finally: browser closed"); }
}
await withBrowser().catch(e => console.log("test failed:", e.message));
await new Promise(r => setTimeout(r, 5));
''', 'Errors in async code'),
    'unhandled': run('''
async function save() { throw new Error("DB down"); }
save();                                      // nobody awaits or catches this promise
setTimeout(() => console.log("this line never prints"), 10);
''', 'An unhandled rejection stops Node.js', expect='throw', play=False),
    'handlers': run('''
// Last line of defence: log, then exit with a failure code so CI notices
process.on("unhandledRejection", (reason) => {
  console.log("unhandledRejection:", reason.message);
  process.exitCode = 1;
});
process.on("uncaughtException", (err, origin) => {
  console.log(`${origin}:`, err.message);
  process.exitCode = 1;
});
process.on("exit", code => console.log("exit code", code));

Promise.reject(new Error("forgot to await the cleanup"));
setTimeout(() => { throw new Error("bug in a timer"); }, 0);
''', 'Global handlers for the errors nobody caught', play=False, expect='throw'),
    'result': run('''
// Expected failures as values, unexpected ones as exceptions
const ok = value => ({ ok: true, value });
const fail = (code, message) => ({ ok: false, code, message });

function parseCoupon(text) {
  const m = /^([A-Z]+)(\\d{1,2})$/.exec(text.trim());
  if (!m) return fail("FORMAT", `"${text}" is not like SAVE10`);
  const percent = Number(m[2]);
  if (percent > 50) return fail("TOO_BIG", `${percent}% is over the 50% limit`);
  return ok({ name: m[1], percent });
}

for (const input of ["SAVE10", "save10", "MEGA90"]) {
  const r = parseCoupon(input);
  console.log(input.padEnd(7), r.ok ? `valid ${r.value.percent}%` : `${r.code}: ${r.message}`);
}
''', 'Errors as values for expected failures'),
    'inspect': run('''
import util from "node:util";

const response = { status: 200, body: { order: { id: 7, items: [{ sku: "PEN", price: { amount: 10, currency: "INR" } }] } } };
console.log(response);                                          // nested objects are cut at depth 2
console.log(util.inspect(response, { depth: null, compact: true, breakLength: 120 }));
console.dir(response.body.order.items, { depth: 0 });

console.table([{ test: "login", ms: 840, ok: true }, { test: "checkout", ms: 2310, ok: false }]);
console.group("checkout");
console.count("retry");
console.count("retry");
console.assert(1 + 1 === 3, "maths is broken");               // prints only when false
console.groupEnd();
console.log(util.format("%s took %d ms (%o)", "login", 840, { slow: false }));
''', 'Inspect what you log'),
    'debugger': show('''
# Pause on the first line, then open chrome://inspect in Chrome or press F5 in VS Code
node --inspect-brk src/checkout.js

# Debug a single test file
node --inspect-brk --test test/cart.test.js
npx vitest --inspect-brk --no-file-parallelism cart.test.js

# Playwright: step through actions in the Inspector, or record a trace to replay later
PWDEBUG=1 npx playwright test checkout.spec.ts
npx playwright test --trace on && npx playwright show-trace test-results/**/trace.zip

# A debugger; statement in code pauses there when DevTools or the debugger is attached
''', 'Starting the debuggers', lang='bash', note='Interactive tools'),
    'als': run('''
import { AsyncLocalStorage } from "node:async_hooks";

// Structured JSON logs with a request id that follows the work through every await
const context = new AsyncLocalStorage();
const log = (level, msg, extra = {}) =>
  console.log(JSON.stringify({ level, msg, requestId: context.getStore()?.requestId, ...extra }));

async function fetchStock(sku) { await new Promise(r => setTimeout(r, sku === "PEN" ? 20 : 5)); log("debug", "stock checked", { sku }); return 3; }
async function handleOrder(requestId, sku) {
  return context.run({ requestId }, async () => {
    log("info", "order received", { sku });
    await fetchStock(sku);
    log("info", "order placed");
  });
}

// Two requests run at the same time, yet every line carries the right id
await Promise.all([handleOrder("req-1", "PEN"), handleOrder("req-2", "BOOK")]);
''', 'Structured logs with a request id across awaits'),
    'sourcemaps': test({
        'package.json': pkg('maps', 'module'),
        'tsconfig.json': '''
{
  "compilerOptions": { "target": "es2022", "module": "nodenext", "rootDir": "src", "outDir": "dist", "sourceMap": true, "strict": true },
  "include": ["src"]
}
''',
        'src/price.ts': '''
export function lineTotal(price: number, qty: number): number {
  if (qty > 10) {
    throw new RangeError(`qty ${qty} is over the limit of 10`);
  }
  return price * qty;
}

lineTotal(99, 12);
''',
        'run.sh': '''
npx tsc || exit 1
echo "$ node dist/price.js"
node dist/price.js 2>&1 | grep -E "RangeError|at lineTotal"
echo
echo "$ node --enable-source-maps dist/price.js"
node --enable-source-maps dist/price.js 2>&1 | grep -E "RangeError|at lineTotal"
true
''',
    }, 'sh run.sh', 'Source maps point the trace at the TypeScript line', show=['src/price.ts', 'run.sh'], shown_cmd='sh run.sh',
        replace=[(r'file://\S*/(dist|src)/', r'file:///project/\1/')]),
    'scenario': run('''
// Sort failed tests into buckets before anyone starts debugging
const failures = [
  { test: "checkout total", error: { name: "AssertionError", message: "expected 450 to equal 405" } },
  { test: "login", error: { name: "TimeoutError", message: "locator.click: Timeout 5000ms exceeded" } },
  { test: "search", error: { name: "Error", message: "connect ECONNREFUSED 127.0.0.1:3000" } },
  { test: "profile", error: { name: "TypeError", message: "Cannot read properties of undefined (reading 'name')" } },
  { test: "orders", error: { name: "Error", message: "HTTP 503 from /api/orders" } },
];

const rules = [
  [e => /ECONNREFUSED|ENOTFOUND|HTTP 50[234]/.test(e.message), "environment"],
  [e => e.name === "TimeoutError", "timing or locator"],
  [e => e.name === "AssertionError" || /expect/.test(e.message), "possible product bug"],
  [e => ["TypeError", "ReferenceError"].includes(e.name), "test code bug"],
];
const bucket = e => rules.find(([match]) => match(e))?.[1] ?? "unknown";

const report = Object.groupBy(failures, f => bucket(f.error));
for (const [kind, list] of Object.entries(report)) console.log(kind.padEnd(21), list.map(f => f.test).join(", "));
''', 'Triage failures by error type'),
}

LANES = {
    'unwind': {'t': 'A thrown error travels down the call stack', 'code': 'function readConfig() { throw new ConfigError("missing url"); }\nfunction startSuite() {\n  try { readConfig(); }\n  finally { console.log("cleanup"); }\n}\ntry { startSuite(); }\ncatch (e) { console.log("caught", e.code); }', 'lanes': ['Call stack', 'Error in flight', 'Console'], 'tone': [2, 6, 4], 'steps': [{'l': 6, 'v': [['global', 'startSuite()'], [], []], 'm': 'The script calls startSuite inside a try block.'}, {'l': 3, 'v': [['global', 'startSuite()', 'readConfig()'], [], []], 'm': 'startSuite calls readConfig inside its own try block.'}, {'l': 1, 'v': [['global', 'startSuite()', 'readConfig()'], ['ConfigError: missing url'], []], 'm': 'throw creates the error and stops readConfig at once. No line after it runs.'}, {'l': 3, 'v': [['global', 'startSuite()'], ['ConfigError: missing url'], []], 'm': 'readConfig has no try, so its frame is removed and the error moves down to startSuite.'}, {'l': 4, 'v': [['global', 'startSuite()'], ['ConfigError: missing url'], ['cleanup']], 'm': 'startSuite has a try with only a finally. finally always runs, then the error keeps travelling.'}, {'l': 7, 'v': [['global'], [], ['cleanup', 'caught CONFIG']], 'm': 'The outer catch stops the error. The program carries on normally after it. With no catch at all, the error would reach the top and end the program.'}]},
}

PARTS = [
    part('types', '🧯', 'The error types and building your own', '''
<h3>What the mechanic hears</h3>
<p>You bring your car to the garage and say: &ldquo;It makes a noise.&rdquo; The mechanic asks: &ldquo;A squeak, a knock or a hum?&rdquo; A squeak means the belt, a knock means the chassis, a hum means the bearing. Before he has opened the bonnet, he already knows where to look first.</p>
<p>Errors in JavaScript have such sounds too. Each has a name, a message and a stack, the list of places it came through. The name is the sound. If you know it, you save half the search.</p>
[[builtin]]
<p>Six small mistakes, six names. <code>TypeError</code>: you did something with a value that it cannot do. <code>ReferenceError</code>: this name does not exist. <code>RangeError</code>: a number is outside what is allowed. <code>SyntaxError</code>: something is wrongly written, here a text that is supposed to be JSON. <code>URIError</code> is rare and concerns addresses. <code>AggregateError</code> is a bag with several errors in it.</p>
<p>Notice the wording of the first message as well: &ldquo;Cannot read properties of null (reading &rsquo;length&rsquo;)&rdquo;. It names two things, the thing that was missing and what you wanted from it. So you do not ask &ldquo;What is wrong with length?&rdquo; You ask &ldquo;Why is there nothing here?&rdquo; The mistake nearly always lies earlier, at the place where the value should have been filled.</p>
<p>Notice the wording of the first message as well: &ldquo;Cannot read properties of null (reading &rsquo;length&rsquo;)&rdquo;. It names two things, the thing that was missing and what you wanted from it. So you do not ask &ldquo;What is wrong with length?&rdquo; You ask &ldquo;Why is there nothing here?&rdquo; The mistake nearly always lies earlier, at the place where the value should have been filled.</p>
<p class="key">The name of an error narrows down the search. TypeError means a wrong kind of value, ReferenceError an unknown name, SyntaxError wrong writing and RangeError a number outside the limits.</p>
<h3>Sounds of your own</h3>
<p>For your own program the six are not enough. &ldquo;The coupon has expired&rdquo; is no type error. So you create your own classes.</p>
[[custom]]
<p>At the top stands a family, <code>AppError</code>. It can carry three additional things. A code is a fixed short word for programs. The message is for people. The cause is the original error, if you have wrapped one. Below it are two relatives, one for wrong input and one for the network.</p>
<p>In the output you see what this is good for. For the quantity 0 the program says: repair the input. For the quantity 2 it says: the server has a problem, and yes, trying again could help. The family membership remains visible in both cases.</p>
<p>At the bottom somebody tries to read a web page as JSON, a mistake that happens every day. The server had sent an error page. &ldquo;Unexpected token &rsquo;<&rsquo;&rdquo; on its own says little. Together with &ldquo;Could not read the orders response&rdquo; everybody understands it.</p>
<div class="viz" data-viz="lanes" data-k="unwind"></div>
<p>This animation shows the way of an error through the pile of calls. <code>readConfig</code> throws it, and there is no <code>catch</code> there. So its sheet is taken off the pile. The next one, <code>startSuite</code>, has no <code>catch</code> either, but it has a <code>finally</code>, and that is carried out. Only at the very bottom does somebody catch it. This process is called unwinding the stack.</p>
<div class="tip">Check the <code>code</code> or the class, never the message text. Messages change with translations and wording fixes, codes do not.</div>
''', qa=True, qa_why='Test frameworks, HTTP clients and drivers all throw typed errors, and good helpers in a test framework do the same.',
        kw=['Error', 'TypeError', 'ReferenceError', 'RangeError', 'SyntaxError', 'URIError', 'AggregateError', 'custom error', 'extends Error', 'error code', 'cause', 'instanceof', 'new.target']),
    part('async', '⏳', 'Errors in async code', '''
<h3>The boomerang that comes back when you have gone home</h3>
<p>Somebody stands on a meadow with a net and wants to catch a boomerang. Another one throws it. It takes a long time. The one with the net packs up and goes home. Then it comes flying back, and nobody is there.</p>
<p>A <code>try</code> block is a net that hangs only as long as the program is standing on this meadow. If a timer throws an error later, the net has long been put away.</p>
[[async-errors]]
<p>Look at the order of the output, for it is not that of the code. The first case comes last: the timer throws later, and only a net inside the timer itself can catch the error. The outer <code>catch</code> never runs. In the second case there is an <code>await</code>. It means: I stay here until it comes back. So the net catches it. In the third case the <code>await</code> is missing. Without the <code>.catch</code> behind it, nobody would have caught it.</p>
<p>The fourth case shows <code>finally</code> again. The assertion failed, and the browser was closed all the same.</p>
<p class="key">try and catch only catch what happens while the block is waiting. Put await in front of an asynchronous call, or the error flies past the net.</p>
<h3>What happens if nobody catches it</h3>
[[unhandled]]
<p>Node.js ends the program. That sounds harsh and is a blessing. In the past there was only a small warning, and then the program went on with half its data. An error that nobody has caught is one that nobody has thought about.</p>
[[handlers]]
<p>You can set up a last net right at the bottom. It is there to write down what happened and to end the program with a number other than 0, so that the pipeline turns red. It is not there to carry on as if nothing had happened. After a fall into the last net you do not know what state everything is in.</p>
<div class="qa-box">The most common cause of an unhandled rejection in tests is a missing <code>await</code> before a Playwright action or an API call. The test may even pass, then a later test fails with a strange error. Turn on the <code>no-floating-promises</code> lint rule.</div>
<p>The box describes one of the nastiest cases. Test A forgets an <code>await</code> and is green. A second later the error arrives. By now test B is running, and it turns red. Somebody spends the afternoon on test B, and it is entirely innocent.</p>
''', qa=['Playwright', 'Node.js'], qa_why='Missing awaits and unhandled rejections cause failures that appear in the wrong test, the hardest kind to debug.',
        kw=['async error', 'try catch', 'await', 'rejected promise', 'unhandledRejection', 'uncaughtException', 'finally', 'exit code', 'floating promise', 'process.on']),
    part('values', '📬', 'Throw or return: errors as values', '''
<h3>Sold out is no emergency</h3>
<p>You ask in a shop for a loaf with walnuts. &ldquo;Sold out today.&rdquo; Nobody presses the alarm button because of that. It is an ordinary answer, and the assistant says it in the same tone as the price. If the ceiling came down, on the other hand, that would be something different.</p>
<p>Programs know these two cases as well. Some failures are part of everyday life: a mistyped coupon, a wrong postcode. Others must never happen: a customer without a number in the database. For the second kind you throw an error. For the first you simply give an answer that contains both possibilities.</p>
[[result]]
<p><code>parseCoupon</code> always returns an object. Either it says <code>ok: true</code> and the value, or <code>ok: false</code> with a code and a sentence. Whoever calls it has to look at <code>ok</code> before they get to the value. That is the advantage. A thrown error can be forgotten. An answer that you are holding in your hand cannot.</p>
<p>In the output there is one valid coupon and two with a reason. &ldquo;save10&rdquo; fails because of the small letters, &ldquo;MEGA90&rdquo; because 90 percent is too much. With these two sentences you can go straight to the customer.</p>
<p>You can tell the two cases apart with a simple question: will the caller know what to do now. With a mistyped coupon they do. They show a sentence, and the customer tries again. With a customer record that has suddenly vanished, they do not, and nobody would believe a friendly sentence anyway. So the first is an answer and the second is an alarm.</p>
<p>You can tell the two cases apart with a simple question: will the caller know what to do now. With a mistyped coupon they do. They show a sentence, and the customer tries again. With a customer record that has suddenly vanished, they do not, and nobody would believe a friendly sentence anyway. So the first is an answer and the second is an alarm.</p>
<p class="key">Return a result for failures you expect and throw for those that should never happen. The caller then sees the everyday case and cannot overlook the serious one.</p>
<div class="note">A good rule: validation and parsing of outside input return results, while broken assumptions inside your own code throw. Never use an empty <code>catch {}</code>, which hides the very information you will need later.</div>
<p>The empty <code>catch {}</code> in the note is worth a second thought. It is as if somebody took the battery out of the smoke alarm because the beeping was a nuisance. There is peace in the house now. Whether there is also a fire you no longer know.</p>
''', kw=['result object', 'errors as values', 'throw vs return', 'validation', 'expected failure', 'empty catch']),
    part('debugging', '🔎', 'Debugging tools', '''
<h3>Looking in with a lamp</h3>
<p>A plumber hears water running behind the wall. He could tear the wall open. Instead he puts a tiny camera on a cable through a hole and has a look. He sees exactly what is going on, at exactly this place, without breaking everything else.</p>
<p>With programs you begin with the simple means and take a stronger one if it is not enough.</p>
[[inspect]]
<p>The first line shows the problem with <code>console.log</code>. The order is nested deeply, and at some point it just says <code>[Array]</code>. The very thing you are looking for is cut off. With <code>util.inspect</code> and <code>depth: null</code> you see everything. The other tools you know from {{ch:js-getting-started}}: tables, groups, counters.</p>
<h3>Stopping the film</h3>
[[debugger]]
<p>A debugger stops the program on a line you choose, called a breakpoint. The film stands still. Now you can look at every variable, go one line further, step into a function or carry on. For many people this is a small revelation, because they had been scattering <code>console.log</code> lines for years, a new one after each run, and removing them all again in the end.</p>
<p>Especially useful is the conditional breakpoint. The program handles 5,000 orders, and in one of them the total is negative. You say: stop only when <code>order.total &lt; 0</code>. The program runs past 4,999 and stops at the right one.</p>
<p>There is an order that has proved itself, and it costs nothing. First make the error happen again, as often as you like. An error that you cannot repeat you cannot repair either, because you will never know whether it is gone. Then halve the search area. If the value is still right in the middle of the way, the mistake is in the second half. After six or seven halvings you are standing in front of the line, even in a large program. And only then do you change something, one single thing, and look at whether it helps.</p>
<p>Most people do it the other way round. They change something straight away, then something else, and at some point it works, and nobody knows why. This feeling is a warning sign. If you cannot explain why the error is gone, it is probably still there and only hiding.</p>
<p>There is an order that has proved itself, and it costs nothing. First make the error happen again, as often as you like. An error that you cannot repeat you cannot repair either, because you will never know whether it is gone. Then halve the search area. If the value is still right in the middle of the way, the mistake is in the second half. After six or seven halvings you are standing in front of the line, even in a large program. And only then do you change something, one single thing, and look at whether it helps.</p>
<p>Most people do it the other way round. They change something straight away, then something else, and at some point it works, and nobody knows why. This feeling is a warning sign. If you cannot explain why the error is gone, it is probably still there and only hiding.</p>
<p class="key">Print values with full depth for a quick look, and use a debugger with breakpoints when you need to see how a value came about.</p>
<div class="qa-box">The Playwright <b>trace viewer</b> is the best debugger for a failed UI test: it shows every action, a DOM snapshot before and after, the network calls and the console, all from a CI run you cannot reproduce on your laptop.</div>
<p>A recording is worth so much because the hardest errors are those that do not happen on your own machine. With a trace you can sit down in the evening and watch what happened at three in the morning on a computer you have never seen.</p>
''', qa=['Playwright', 'Vitest'], qa_why='The Inspector and trace viewer turn a red CI run into a step by step replay of what the browser saw.',
        kw=['debugging', 'console.table', 'console.dir', 'util.inspect', 'console.count', 'console.assert', '--inspect', '--inspect-brk', 'breakpoint', 'conditional breakpoint', 'logpoint', 'debugger statement', 'PWDEBUG', 'trace viewer', 'VS Code debugger']),
    part('logging', '🪵', 'Structured logging', '''
<h3>The logbook of the ship</h3>
<p>In a ship&rsquo;s logbook it does not say: &ldquo;Everything a bit windy today.&rdquo; It says: time, position, wind force, speed, and always in the same columns. If somebody wants to know a year later on which days the wind was stronger than 8, they run a finger down a single column.</p>
<p>Many programs write diaries instead of logbooks. &ldquo;Order arrived for Asha, all good.&rdquo; For one reader that is nice. For a machine that has to search a million lines it is useless. Structured logging means that every line is a small object with fixed fields.</p>
[[als]]
<p>Each line in the output has a level, a message and a <code>requestId</code>. Two orders are handled at the same time, and their lines are mixed up. Read only those with req-1: received, stock checked, placed. A complete story. Without the number nobody could tell which &ldquo;stock checked&rdquo; belongs to which order.</p>
<p>The interesting thing is how the number gets there. <code>fetchStock</code> was never given it. <code>AsyncLocalStorage</code> is like a wristband that somebody gets at the entrance and that is still on their arm at every later station, even after waiting. In that way it does not have to be passed on by hand through ten functions.</p>
<p>Think about the levels too. <code>debug</code> is for details that you need only while searching. <code>info</code> says that something ordinary has happened. <code>warn</code> means that something is odd, but it goes on. <code>error</code> means that somebody has to look at it. If everything is marked as an error, nobody looks any more. In an office where every envelope is stamped &ldquo;urgent&rdquo;, none of them is.</p>
<p>Think about the <b>levels</b> too. <code>debug</code> is for details that you need only while searching. <code>info</code> says that something ordinary has happened. <code>warn</code> means that something is odd, but it goes on. <code>error</code> means that somebody has to look at it. If everything is marked as an error, nobody looks any more. In an office where every envelope is stamped &ldquo;urgent&rdquo;, none of them is.</p>
<p class="key">Write one JSON object per line with fixed fields. A request id on each line joins together what belongs to one order, even when many run at once.</p>
<p>And one thing does not belong in the logbook. No passwords, no tokens, no card numbers. A log is read by many people and kept for a long time.</p>
''', qa=True, qa_why='Attaching a test id or request id to every log line is how you find the server logs that match one failed test.',
        kw=['structured logging', 'JSON logs', 'log levels', 'pino', 'request id', 'correlation id', 'AsyncLocalStorage', 'context', 'observability']),
    part('sourcemaps', '🗺️', 'Source maps', '''
<h3>The page number in the other edition</h3>
<p>A friend writes: &ldquo;Look at page 212, there is a mistake.&rdquo; You turn to page 212 and find nothing. She has the paperback, you have the hardback. The text is the same, the pages have shifted.</p>
<p>What runs is often no longer what you wrote. TypeScript removes the types, other tools shorten names and squeeze everything into one line. An error in line 1, column 48,211 helps nobody. A source map is the table that translates the page numbers of one edition into those of the other.</p>
[[sourcemaps]]
<p>The same program is started twice. The first time the trace shows <code>dist/price.js:3</code>, the generated file. The second time, with one additional option, it shows <code>src/price.ts:3</code>, the file you wrote. In this tiny example the two lines are close to each other. In a real project there are worlds in between.</p>
<p class="key">A source map translates positions in the generated file back to your own code. Switch it on, so that stack traces point at lines you can open and repair.</p>
<div class="tip">Upload source maps to your error tracker, such as Sentry, so production errors show the real file and line. Keep them off the public web server if your source code is private.</div>
<p>The tip mentions a weighing up. With the map everybody can read your original code. For open projects that does not matter. If it does matter to you, hand the map only to the service that collects your errors.</p>
''', kw=['source map', 'sourceMap', '--enable-source-maps', 'minified code', 'stack trace', 'TypeScript', 'Sentry']),
    part('scenario', '🎬', 'Real world scenario: triage a red pipeline', '''
<h3>Sorting the post before opening it</h3>
<p>On Monday morning a basket of post lies on the desk of an office. An experienced person does not open the first envelope at once. She makes piles: bills, applications, advertising, urgent. In three minutes the basket is empty, and everybody knows which pile is theirs.</p>
<div class="scenario"><b>The situation</b>The nightly run has five failures. Before anyone opens a debugger, the team wants to know which failures are the product, which are the tests and which are the environment.</div>
[[scenario]]
<p>There are four rules, and each looks at the name or the message. A refused connection or a 503 belongs to the pile &ldquo;environment&rdquo;. A timeout belongs to &ldquo;timing or locator&rdquo;. A failed comparison could be a real bug in the product. And a <code>TypeError</code> in the test code belongs to those who write the tests.</p>
<p>In the output two of the five failures are the environment. Nobody needs to look at them until the server is running again. One is a serious candidate: the total should be 405 and is 450. That is where the day begins.</p>
<p>The order of the rules is important, as with every chain of questions. And there is an honest remainder, &ldquo;unknown&rdquo;. It is better to say &ldquo;I do not know&rdquo; than to put something on the wrong pile.</p>
<h3>A second example: the greenhouse in Tartu</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marta and Juhan look after a greenhouse near Tartu. A small program reads the temperature every ten minutes and opens the windows when it gets above 28 degrees. One day in June the windows stay shut. In the evening half of the seedlings are limp.</p>
<p>Juhan looks at the log. There it says, over and over: &ldquo;error&rdquo;. Forty times, the single word. He had written it himself in winter: <code>catch (e) { console.log("error") }</code>. Nothing about which error it was, nothing about where.</p>
<p>They need two days to find it. The sensor had sent &ldquo;28,4&rdquo; with a comma. <code>Number("28,4")</code> is <code>NaN</code>, and <code>NaN &gt; 28</code> is always false. So there was nothing to open. And the &ldquo;error&rdquo; lines had come from something quite different, a display that had been taken down in April.</p>
<p>Juhan rewrites it. Every reading gets a line with time, sensor, raw value and converted value. If the value is not a number, the function returns a result with the code <code>BAD_READING</code> and the raw text. After three of these in a row the telephone rings. In July it rings once. &ldquo;Sensor 2, raw value empty, 14:20.&rdquo; Marta walks over. A mouse had bitten through the cable. The windows were opened by hand four minutes later.</p>
<h3>A wrong belief: good programmers make no mistakes</h3>
<p>They make them too. The difference is that they make sure mistakes are loud, say their name and leave a trail. The time you put into a good message is given back to you the first time somebody rings at night. A program is not good because nothing ever goes wrong in it. It is good when you quickly find out what went wrong.</p>
<p class="key">Sort failures by name and message before you start to debug. Environment, timing, product and test code need different people, and an honest &ldquo;unknown&rdquo; is allowed.</p>
<h3>What you should take with you</h3>
<p>The name of the error is the sound, and it leads you to the right part of the car. Wrap errors, but keep the cause. Whatever takes time needs an <code>await</code> in the net. Everyday failures are answers, and only broken assumptions are alarms. Stop the film when printing is no longer enough, and write logs that a machine can read. And if you ever write an empty <code>catch</code>, think of the seedlings.</p>
<p>Something for today: take a program of your own and look for all the places where an error is caught. For each one ask: if this happens tonight, will tomorrow&rsquo;s log tell me what, where and with which value. Improve the one with the worst answer.</p>
''', qa=True, kw=['triage', 'test failure analysis', 'AssertionError', 'TimeoutError', 'ECONNREFUSED', 'environment issue', 'product bug', 'test bug', 'nightly run']),
]

INFO = {'title': 'When things go wrong', 'panels': [
    panel([['e', '🧯'], ['t', 'class HttpError extends AppError', {'b': 1, 'size': 11}]], 'Typed errors', 'A class and a code for each kind.', 'Wrap with cause, keep every detail.'),
    panel([['e', '⏳'], ['t', 'await or .catch', {'b': 1}]], 'Async errors', 'try only sees what it awaits.', 'Unhandled rejections stop Node.js.'),
    panel([['e', '🔎'], ['t', 'debugger;', {'b': 1}]], 'Real debuggers', 'Pause, look, step.', 'Trace viewer for UI tests.'),
    panel([['e', '🪵'], ['t', '{"level":"info","requestId":…}', {'b': 1, 'size': 11}]], 'Structured logs', 'JSON lines with ids.', 'Find every line of one request.')],
    'remember': 'Throw typed errors with a code and cause, await everything, and log JSON with an id you can search.'}

REAL = [
    ['🧾', 'A payments API', 'Gave every error a stable code such as CARD_DECLINED. Its client apps and the API tests check codes, so rewording messages never breaks anything.'],
    ['🌙', 'A nightly suite', 'Bucketed failures by error type and posted the summary to chat. Environment failures went to the platform team, product bugs to developers.'],
    ['🔗', 'A microservice team', 'Added a request id with AsyncLocalStorage and found a slow checkout by searching one id across five services.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers errors in depth, async errors and unhandled rejections, errors as values, debugging tools, structured logging and source maps.',
        'यह अध्याय errors, async errors और unhandled rejections, errors as values, debugging tools, structured logging और source maps सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ errors, async errors, unhandled rejections, debugging tools, structured logging ಮತ್ತು source maps ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ errors, async errors, unhandled rejections, debugging tools, structured logging ଓ source maps ଶିଖାଏ।',
        'يتناول هذا الفصل الأخطاء بعمق وأخطاء الشيفرة غير المتزامنة وأدوات التصحيح والسجلات المنظمة وخرائط المصدر.',
        'Dieses Kapitel behandelt Fehler im Detail, asynchrone Fehler, Debugging-Werkzeuge, strukturiertes Logging und Source Maps.'),
    say('types', 'Error types', 'Each built in error type points at a kind of mistake. Your own errors should have a class, a stable code and a cause when they wrap another error.',
        'हर built in error type एक तरह की गलती बताता है। अपने errors में class, stable code और cause रखें।',
        'ಪ್ರತಿ built in error type ಒಂದು ರೀತಿಯ ತಪ್ಪು ತೋರಿಸುತ್ತದೆ. ನಿಮ್ಮ errors ಗೆ class, code ಮತ್ತು cause ಇರಲಿ.',
        'ପ୍ରତ୍ୟେକ built in error type ଗୋଟିଏ ପ୍ରକାର ଭୁଲ ଦେଖାଏ। ନିଜ errors ରେ class, code ଓ cause ରଖନ୍ତୁ।',
        'كل نوع خطأ مدمج يشير إلى نوع من الأخطاء. اجعل لأخطائك صنفًا ورمزًا ثابتًا وسببًا عند تغليف خطأ آخر.',
        'Jeder eingebaute Fehlertyp zeigt eine Art von Fehler. Eigene Fehler brauchen eine Klasse, einen Code und eine Ursache.'),
    say('async', 'Async errors', 'try only catches what it awaits. A promise nobody handles is an unhandled rejection, and Node stops with exit code one.',
        'try केवल वही पकड़ता है जिसे वह await करता है। कोई promise handle न हो तो Node exit code एक के साथ रुकता है।',
        'try ತಾನು await ಮಾಡಿದ್ದನ್ನು ಮಾತ್ರ ಹಿಡಿಯುತ್ತದೆ. Handle ಆಗದ promise ಇದ್ದರೆ Node ನಿಲ್ಲುತ್ತದೆ.',
        'try କେବଳ await କରିଥିବା ଧରେ। Handle ହୋଇନଥିବା promise ଥିଲେ Node ବନ୍ଦ ହୁଏ।',
        'لا يلتقط try إلا ما ينتظره بـ await. الوعد المرفوض بلا معالجة يوقف Node برمز خروج واحد.',
        'try fängt nur, was es mit await abwartet. Eine unbehandelte Ablehnung beendet Node mit Exit-Code eins.'),
    say('values', 'Errors as values', 'Return a result object for failures you expect, such as bad input, and throw only for things that should never happen.',
        'अपेक्षित failures जैसे गलत input के लिए result object लौटाएं, और केवल असंभव चीज़ों पर throw करें।',
        'ನಿರೀಕ್ಷಿತ failures ಗೆ result object ಹಿಂದಿರುಗಿಸಿ, ಅಸಾಧ್ಯ ವಿಷಯಗಳಿಗೆ ಮಾತ್ರ throw ಮಾಡಿ.',
        'ଆଶା କରାଯାଉଥିବା failures ପାଇଁ result object ଫେରାନ୍ତୁ, କେବଳ ଅସମ୍ଭବ କଥାରେ throw କରନ୍ତୁ।',
        'أعد كائن نتيجة للأخطاء المتوقعة مثل المدخلات الخاطئة، وارمِ الاستثناء فقط لما لا يجب أن يحدث.',
        'Gib für erwartete Fehler wie falsche Eingaben ein Ergebnisobjekt zurück und wirf nur bei Unmöglichem.'),
    say('debugging', 'Debugging', 'Use util inspect, console table and console dir to see values clearly, and a real debugger with breakpoints for harder problems.',
        'Values साफ देखने के लिए util inspect, console table और console dir, और कठिन समस्याओं के लिए breakpoints वाला debugger इस्तेमाल करें।',
        'Values ನೋಡಲು util inspect, console table ಬಳಸಿ, ಕಠಿಣ ಸಮಸ್ಯೆಗೆ breakpoints ಇರುವ debugger.',
        'Values ଦେଖିବାକୁ util inspect, console table ବ୍ୟବହାର କରନ୍ତୁ, କଠିନ ସମସ୍ୟାରେ debugger।',
        'استخدم util.inspect وconsole.table وconsole.dir لرؤية القيم بوضوح، ومصححًا حقيقيًا بنقاط توقف للمشكلات الأصعب.',
        'Nutze util.inspect, console.table und console.dir für klare Werte und einen echten Debugger mit Haltepunkten.'),
    say('logging', 'Logging', 'Structured logs write one JSON object per line. AsyncLocalStorage keeps a request id attached to every await, so each line is easy to find.',
        'Structured logs हर line में एक JSON object लिखते हैं। AsyncLocalStorage हर await में request id साथ रखता है।',
        'Structured logs ಪ್ರತಿ ಸಾಲಿಗೆ ಒಂದು JSON object. AsyncLocalStorage request id ಅನ್ನು ಪ್ರತಿ await ಗೆ ಜೋಡಿಸುತ್ತದೆ.',
        'Structured logs ପ୍ରତି ଧାଡ଼ିରେ ଗୋଟିଏ JSON object। AsyncLocalStorage request id ପ୍ରତି await ରେ ରଖେ।',
        'السجلات المنظمة تكتب كائن JSON في كل سطر، وتحفظ AsyncLocalStorage معرف الطلب عبر كل await.',
        'Strukturierte Logs schreiben ein JSON-Objekt pro Zeile. AsyncLocalStorage hält die Request-ID über jedes await.'),
    say('sourcemaps', 'Source maps', 'Source maps map generated code back to your original lines. Node uses them with the enable source maps flag.',
        'Source maps बने हुए code को आपकी असली lines से जोड़ते हैं। Node इन्हें enable source maps flag से इस्तेमाल करता है।',
        'Source maps generated code ಅನ್ನು ಮೂಲ ಸಾಲುಗಳಿಗೆ ಜೋಡಿಸುತ್ತವೆ. Node flag ಮೂಲಕ ಬಳಸುತ್ತದೆ.',
        'Source maps generated code କୁ ମୂଳ ଧାଡ଼ି ସହ ଯୋଡ଼େ। Node flag ରେ ବ୍ୟବହାର କରେ।',
        'تربط خرائط المصدر الشيفرة المولدة بأسطرك الأصلية، ويستخدمها Node مع خيار enable source maps.',
        'Source Maps führen erzeugten Code auf deine Originalzeilen zurück. Node nutzt sie mit einem Schalter.'),
    say('scenario', 'Scenario', 'Sort failures by error type: connection errors are the environment, timeouts are timing, assertions are the product, TypeErrors are the tests.',
        'Failures को error type से बांटें: connection errors environment, timeouts timing, assertions product, TypeErrors tests।',
        'Failures ಅನ್ನು error type ನಿಂದ ವಿಂಗಡಿಸಿ: connection errors environment, timeouts timing, assertions product.',
        'Failures କୁ error type ରେ ଭାଗ କରନ୍ତୁ: connection errors environment, timeouts timing, assertions product।',
        'صنف الإخفاقات حسب نوع الخطأ: أخطاء الاتصال للبيئة، والمهلات للتوقيت، والتأكيدات للمنتج، وTypeError للاختبارات.',
        'Sortiere Fehler nach Typ: Verbindungsfehler sind die Umgebung, Timeouts das Timing, Assertions das Produkt.'),
    say('practice', 'Hands-on', 'Practise a custom error class, a safe JSON parser that returns a result, a retry that only retries the right errors, and a failure triage function.',
        'Custom error class, result लौटाने वाला safe JSON parser, सही errors पर retry और failure triage function का अभ्यास करें।',
        'Custom error class, safe JSON parser, ಸರಿಯಾದ errors ಗೆ retry ಮತ್ತು triage function ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Custom error class, safe JSON parser, ଠିକ୍ errors ରେ retry ଓ triage function ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على صنف خطأ مخصص ومحلل JSON آمن يعيد نتيجة وإعادة محاولة للأخطاء المناسبة فقط ودالة فرز للإخفاقات.',
        'Übe eine eigene Fehlerklasse, einen sicheren JSON-Parser, gezielte Wiederholungen und eine Triage-Funktion.'),
]

QUIZ = [
    quiz('e', 'Which error do you get from null.length?', ['TypeError', 'ReferenceError', 'RangeError', 'SyntaxError'], 0, 'Wrong kind of value.', 'Reading a property of null or undefined is a TypeError.'),
    quiz('e', 'What does finally do?', ['Runs after try and catch whether or not an error happened', 'Runs only on errors', 'Stops the error', 'Retries the try block'], 0, 'Always.', 'That makes it the place for clean up such as closing a browser.'),
    quiz('e', 'Which console method shows an array of objects as a grid?', ['console.table', 'console.dir', 'console.group', 'console.count'], 0, 'A table.', 'Handy for test results and API rows.'),
    quiz('m', 'Why set this.name = new.target.name in a base error class?', ['So every subclass reports its own class name', 'To make it faster', 'It is required by JavaScript', 'To hide the stack'], 0, 'Subclasses.', 'Otherwise every custom error prints as plain "Error".'),
    quiz('m', 'A function calls loadUser() inside try without await, and it rejects. What happens?', ['The catch block does not see it', 'catch handles it', 'It retries', 'Nothing ever'], 0, 'The promise is not awaited.', 'The rejection happens after the try block has finished.'),
    quiz('m', 'What does { cause } in new Error(msg, { cause }) give you?', ['The original error kept inside the new one', 'A retry count', 'A stack trace only', 'A status code'], 0, 'Wrapping.', 'Logs and inspect show both errors, so no detail is lost.'),
    quiz('m', 'Why check err.code instead of err.message?', ['Codes are stable while messages change', 'Messages are always empty', 'Codes are faster', 'Messages cannot be compared'], 0, 'Stability.', 'Rewording a message must never break a caller or a test.'),
    quiz('h', 'What does Node.js do by default with an unhandled rejection?', ['Prints it and exits with code 1', 'Ignores it', 'Retries it', 'Writes a warning only'], 0, 'Since Node.js 15.', 'Earlier versions only warned, which let bugs hide.'),
    quiz('h', 'What does AsyncLocalStorage give you?', ['A value that follows async work started inside run()', 'Browser local storage in Node', 'A database', 'A faster event loop'], 0, 'Context across awaits.', 'Used for request ids, user ids and test names in logs.'),
    quiz('h', 'What is a source map for?', ['Mapping generated code positions back to original source lines', 'Mapping URLs to routes', 'Drawing a site map', 'Compressing code'], 0, 'Stack traces.', 'It makes errors in compiled TypeScript point at the .ts line.'),
    quiz('x', 'A failure says "connect ECONNREFUSED 127.0.0.1:3000". Most likely cause?', ['The server under test is not running', 'An assertion is wrong', 'A locator is wrong', 'A TypeScript error'], 0, 'Connection refused.', 'Nothing is listening on that port, which is an environment problem.'),
    quiz('x', 'Which is the best use of AggregateError?', ['Reporting several failures together, as Promise.any does', 'Replacing all errors', 'Adding a stack', 'Catching syntax errors'], 0, 'Many at once.', 'Its errors property holds every inner error.'),
]

CALC = [
    calc('e', 'A suite has 5 failures: 2 environment, 1 timeout, 1 assertion, 1 TypeError. How many point at the product?', '1', 'Assertions.', ['Only the assertion failure is a possible product bug.']),
    calc('e', 'console.count("retry") is called 3 times. What number does the third call print?', '3', 'It counts calls with that label.', ['retry: 1, retry: 2, retry: 3.']),
    calc('m', 'util.inspect default depth is 2. An object nests 4 levels deep. How many levels are hidden behind [Object]?', '2', 'Shown levels are 0, 1 and 2.', ['Levels 3 and 4 are replaced by [Object].'], alt=['1']),
    calc('m', 'A retry helper tries 3 times. Each failing call takes 2 s and there is a 1 s wait between tries. How long until the final failure, in seconds?', '8', 'Calls plus waits.', ['<span class="eq">3 × 2 + 2 × 1 = 8</span>']),
    calc('m', 'Out of 200 nightly failures, 120 were environment problems. What percent is that?', '60', 'Part over whole.', ['<span class="eq">120 ÷ 200 × 100 = 60</span>']),
    calc('h', 'A 5xx retry policy retries 503 and 429 but not 400 or 404. Of the statuses 400, 404, 429, 500, 503, how many are retried if 5xx also includes 500?', '3', '429 plus the 5xx ones.', ['429, 500 and 503 are retried.', '400 and 404 are not.']),
    calc('h', 'Exponential backoff waits 100 ms, then doubles each time. What is the total wait over 4 retries, in ms?', '1500', '100 + 200 + 400 + 800.', ['<span class="eq">100 + 200 + 400 + 800 = 1500</span>']),
    calc('x', 'Two requests log 3 lines each, interleaved. With a request id on every line, how many lines does a search for one id return?', '3', 'Only its own lines.', ['The id filters exactly that request out of the 6 lines.']),
]

EX = [
    ex('httperror', 'e', 'A custom error class', '<p>Write a class <code>HttpError</code> that extends <code>Error</code>. <code>new HttpError(404, "/cart")</code> must have <code>name</code> "HttpError", <code>status</code> 404 and <code>message</code> "HTTP 404 from /cart".</p>',
       'class HttpError extends Error {\n  \n}\n',
       [('(() => { const e = new HttpError(404, "/cart"); return [e.name, e.status, e.message, e instanceof Error]; })()', ['HttpError', 404, 'HTTP 404 from /cart', True])],
       'class HttpError extends Error {\n  constructor(status, url) {\n    super(`HTTP ${status} from ${url}`);\n    this.name = "HttpError";\n    this.status = status;\n  }\n}', hint='Call <code>super(message)</code> first, then set the extra fields.', why='Subclasses of Error keep the stack trace and work with instanceof.'),
    ex('safejson', 'm', 'Parse JSON without throwing', '<p>Write <code>safeJson(text)</code> that returns <code>{ ok: true, value }</code> for valid JSON and <code>{ ok: false, error }</code> with the error message for invalid JSON.</p>',
       'function safeJson(text) {\n  \n}\n',
       [('safeJson(\'{"a":1}\')', {'ok': True, 'value': {'a': 1}}), ('safeJson("<html>").ok', False), ('typeof safeJson("{bad").error', 'string')],
       'function safeJson(text) {\n  try {\n    return { ok: true, value: JSON.parse(text) };\n  } catch (e) {\n    return { ok: false, error: e.message };\n  }\n}', hint='Wrap <code>JSON.parse</code> in try and catch and return an object from both branches.', why='An API test can now report "the body was HTML, not JSON" instead of crashing.'),
    ex('retryif', 'h', 'Retry only the right errors', '<p>Write <code>async retryIf(fn, shouldRetry, times)</code>. Call <code>fn()</code> up to <code>times</code> times. If it throws and <code>shouldRetry(error)</code> is true and tries are left, try again, otherwise rethrow at once. Return the first successful result.</p>',
       'async function retryIf(fn, shouldRetry, times) {\n  \n}\n',
       [('(async () => { let n = 0; const r = await retryIf(async () => { if (++n < 3) throw { status: 503 }; return "ok"; }, e => e.status >= 500, 5); return [r, n]; })()', ['ok', 3]),
        ('(async () => { let n = 0; try { await retryIf(async () => { n++; throw { status: 400 }; }, e => e.status >= 500, 5); } catch (e) { return [e.status, n]; } })()', [400, 1]),
        ('(async () => { let n = 0; try { await retryIf(async () => { n++; throw { status: 503 }; }, () => true, 2); } catch (e) { return [e.status, n]; } })()', [503, 2])],
       'async function retryIf(fn, shouldRetry, times) {\n  for (let i = 1; ; i++) {\n    try {\n      return await fn();\n    } catch (e) {\n      if (i >= times || !shouldRetry(e)) throw e;\n    }\n  }\n}', hint='A loop with try and catch. Rethrow when you are out of tries or the error is not retryable.', why='Retrying a 400 can never help and hides real bugs. Only retry errors that can go away by themselves.'),
    ex('triage', 'x', 'Triage a failure', '<p>Write <code>triage(error)</code> that returns <code>"environment"</code> when the message contains ECONNREFUSED or ENOTFOUND or "HTTP 5", <code>"timing"</code> when the name is TimeoutError, <code>"product"</code> when the name is AssertionError, <code>"test"</code> for TypeError or ReferenceError, and <code>"unknown"</code> otherwise. Check the rules in that order.</p>',
       'function triage(error) {\n  \n}\n',
       [('triage({ name: "Error", message: "connect ECONNREFUSED 127.0.0.1:3000" })', 'environment'), ('triage({ name: "TimeoutError", message: "Timeout 5000ms" })', 'timing'),
        ('triage({ name: "AssertionError", message: "HTTP 500 expected 200" })', 'environment'), ('triage({ name: "AssertionError", message: "1 !== 2" })', 'product'),
        ('triage({ name: "TypeError", message: "x is undefined" })', 'test'), ('triage({ name: "Error", message: "?" })', 'unknown')],
       'function triage(error) {\n  const { name, message } = error;\n  if (/ECONNREFUSED|ENOTFOUND|HTTP 5/.test(message)) return "environment";\n  if (name === "TimeoutError") return "timing";\n  if (name === "AssertionError") return "product";\n  if (name === "TypeError" || name === "ReferenceError") return "test";\n  return "unknown";\n}',
       hint='Use a regular expression for the message test and simple comparisons for the names.', why='The third test shows why order matters: an assertion that failed because of a 500 is still an environment problem.'),
]

T = {
    'slug': 'js-errors-debugging', 'title': 'Errors, debugging and logging', 'short': 'Errors and debugging', 'emoji': '🧯', 'module': MODULE, 'minutes': 18,
    'lead': 'Handle failure like an expert: the built in error types, custom errors with codes and causes, errors in async code and unhandled rejections, when to return a result instead of throwing, real debuggers and the Playwright trace viewer, structured logs with request ids, and source maps.',
    'desc': 'JavaScript errors and debugging: error types, custom errors, error cause, AggregateError, async errors, unhandled rejections, result objects, util.inspect, debugger, Playwright trace viewer, structured logging, AsyncLocalStorage and source maps.',
    'summary': 'Built in error types and custom error classes with codes and causes, errors in callbacks and promises, unhandled rejections and global handlers, errors as values, inspecting values and starting the debuggers, JSON logs with a request id through AsyncLocalStorage, source maps for TypeScript stack traces, and sorting test failures by error type.',
    'keywords': ['errors', 'custom error', 'error cause', 'AggregateError', 'unhandled rejection', 'uncaughtException', 'debugging', 'debugger', 'trace viewer', 'util.inspect', 'structured logging', 'AsyncLocalStorage', 'source maps', 'triage', 'interview'],
    'qa_intro': 'A tester spends much of the day reading failures. This chapter shows how errors are built, how to debug them fast, and how to sort a red pipeline into product, test and environment problems.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
