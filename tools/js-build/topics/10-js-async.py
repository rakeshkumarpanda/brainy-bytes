# Chapter 10: the event loop, callbacks, promises, async and await, combinators, cancellation, retries and polling.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('⏳', 'Async and the platform', 'js-platform', 'Promises and the event loop, the browser DOM, and HTTP from both sides: everything a UI or API test waits for.')

TIMES = [(r'duration_ms [\d.]+', 'duration_ms 90'), (r' \(\d+(\.\d+)?ms\)', ''), (r'\n    generatedMessage[\s\S]*?\n  \}', '')]

CODES = {
    'order': run('''
console.log("1 start");
setTimeout(() => console.log("5 timeout"), 0);
Promise.resolve().then(() => console.log("3 promise"));
queueMicrotask(() => console.log("4 microtask"));
console.log("2 end");
''', 'Which line prints first'),
    'blocking': run('''
const started = Date.now();
setTimeout(() => console.log(`timer fired after ${Math.round((Date.now() - started) / 100) * 100} ms`), 100);

// A long loop keeps the only thread busy. Nothing else can run meanwhile.
const until = Date.now() + 500;
while (Date.now() < until) {}
console.log("busy loop done");
''', 'One thread: a busy loop delays everything'),
    'callbacks': run('''
import { readFile } from "node:fs";

// Node.js style: the callback receives (error, result)
readFile("missing.json", "utf8", (err, text) => {
  if (err) return console.log("callback got an error:", err.code);
  console.log(text);
});

// Callbacks inside callbacks get deep quickly
function step(name, done) { setTimeout(() => done(null, name), 10); }
step("login", (e1, a) => {
  step("search", (e2, b) => {
    step("checkout", (e3, c) => {
      console.log("finished:", a, b, c);
    });
  });
});
''', 'Callbacks and the pyramid they build', play=False),
    'promise': run('''
function wait(ms, value, fail = false) {
  return new Promise((resolve, reject) => {
    setTimeout(() => (fail ? reject(new Error(`${value} failed`)) : resolve(value)), ms);
  });
}

const p = wait(20, "token-123");
console.log(p);                              // still pending

p.then(token => {
  console.log("got", token);
  return wait(10, `profile for ${token}`);    // returning a promise chains it
})
  .then(profile => console.log(profile))
  .then(() => wait(10, "orders", true))
  .catch(err => console.log("caught:", err.message))   // one catch for the whole chain
  .finally(() => console.log("cleanup runs either way"));
''', 'Creating and chaining promises'),
    'with-resolvers': run('''
// ES2024: create a promise and get its resolve and reject functions outside it
const { promise, resolve } = Promise.withResolvers();

const events = [];
function onMessage(msg) {
  events.push(msg);
  if (msg === "order-confirmed") resolve(events.length);
}

setTimeout(() => onMessage("cart-updated"), 5);
setTimeout(() => onMessage("payment-ok"), 10);
setTimeout(() => onMessage("order-confirmed"), 15);

console.log("confirmed after", await promise, "events");
''', 'Promise.withResolvers for event driven code'),
    'async-await': run('''
const wait = (ms, v) => new Promise(r => setTimeout(() => r(v), ms));

async function login(user) {
  await wait(10);
  if (user === "blocked") throw new Error("account locked");
  return { user, token: "t-" + user };
}

async function main() {
  const session = await login("asha");      // reads like normal code
  console.log(session);
  try {
    await login("blocked");
  } catch (e) {
    console.log("caught:", e.message);
  }
  return "done";
}

const result = main();
console.log(result instanceof Promise);     // an async function always returns a promise
console.log(await result);
''', 'async and await'),
    'seq-par': run('''
const wait = (ms, v) => new Promise(r => setTimeout(() => r(v), ms));
const t = () => Math.round((performance.now() - start) / 100) * 100;
let start = performance.now();

const a = await wait(300, "users");
const b = await wait(300, "orders");
console.log("one after another:", t(), "ms", a, b);

start = performance.now();
const [c, d] = await Promise.all([wait(300, "users"), wait(300, "orders")]);
console.log("at the same time:", t(), "ms", c, d);
''', 'Sequential or parallel'),
    'forgot-await': test({
        'package.json': pkg('await-bug', 'module', {'test': 'node --test --test-reporter=spec'}),
        'status.test.js': '''
import { test } from "node:test";
import assert from "node:assert/strict";

async function getStatus() {
  await new Promise(r => setTimeout(r, 20));
  return 500;                                  // the server is broken
}

test("forgot await: passes by mistake", () => {
  getStatus().then(s => assert.equal(s, 200)); // the test ends before this runs
});

test("with await: fails as it should", async () => {
  assert.equal(await getStatus(), 200);
});
''',
    }, 'npm test', 'A missing await hides a real failure', expect='fail', replace=TIMES),
    'combinators': run('''
const ok = (ms, v) => new Promise(r => setTimeout(() => r(v), ms));
const bad = (ms, msg) => new Promise((_, j) => setTimeout(() => j(new Error(msg)), ms));

try {
  await Promise.all([ok(10, "a"), bad(20, "b broke"), ok(30, "c")]);
} catch (e) {
  console.log("all: rejects on the first failure ->", e.message);
}

const settled = await Promise.allSettled([ok(10, "a"), bad(20, "b broke")]);
console.log("allSettled:", settled.map(r => r.status === "fulfilled" ? r.value : r.reason.message));

console.log("race:", await Promise.race([ok(30, "slow"), ok(10, "fast")]));

console.log("any:", await Promise.any([bad(5, "mirror 1 down"), ok(20, "mirror 2"), ok(30, "mirror 3")]));
try {
  await Promise.any([bad(5, "x"), bad(10, "y")]);
} catch (e) {
  console.log("any, all failed:", e.constructor.name, e.errors.map(x => x.message));
}
''', 'all, allSettled, race and any'),
    'abort': run('''
async function slowRequest(signal) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => resolve("response"), 500);
    signal.addEventListener("abort", () => {
      clearTimeout(timer);
      reject(signal.reason);
    }, { once: true });
  });
}

// Cancel by hand
const controller = new AbortController();
setTimeout(() => controller.abort(new Error("user left the page")), 50);
await slowRequest(controller.signal).catch(e => console.log("aborted:", e.message));

// Cancel on a timeout
await slowRequest(AbortSignal.timeout(100)).catch(e => console.log("timed out:", e.name));

// Whichever comes first
const either = AbortSignal.any([AbortSignal.timeout(80), new AbortController().signal]);
await slowRequest(either).catch(e => console.log("any:", e.name));
''', 'Cancelling with AbortController'),
    'retry': run('''
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function retry(fn, { attempts = 4, baseMs = 20 } = {}) {
  for (let i = 1; ; i++) {
    try {
      return await fn(i);
    } catch (e) {
      if (i === attempts) throw e;
      const delay = baseMs * 2 ** (i - 1);            // 20, 40, 80 ...
      console.log(`attempt ${i} failed (${e.message}), waiting ${delay} ms`);
      await sleep(delay);
    }
  }
}

let calls = 0;
const flakyService = async () => {
  calls++;
  if (calls < 3) throw new Error("503 Service Unavailable");
  return { status: 200 };
};
console.log(await retry(flakyService));
''', 'Retry with exponential backoff'),
    'poll': run('''
const sleep = ms => new Promise(r => setTimeout(r, ms));

// Keep checking until the condition is true, or give up after timeout
async function waitFor(check, { timeout = 1000, interval = 50, message = "condition" } = {}) {
  const deadline = Date.now() + timeout;
  let lastError;
  while (Date.now() < deadline) {
    try {
      const value = await check();
      if (value) return value;
    } catch (e) {
      lastError = e;
    }
    await sleep(interval);
  }
  throw new Error(`Timed out after ${timeout} ms waiting for ${message}` + (lastError ? `: ${lastError.message}` : ""));
}

// A report that becomes ready after about 200 ms
const readyAt = Date.now() + 200;
const getReport = async () => (Date.now() >= readyAt ? { status: "ready", rows: 42 } : { status: "processing" });

const report = await waitFor(async () => {
  const r = await getReport();
  return r.status === "ready" && r;
}, { message: "the report" });
console.log(report);

await waitFor(() => false, { timeout: 150, message: "a button that never appears" }).catch(e => console.log(e.message));
''', 'Poll until a condition is true'),
    'pw-waits': show('''
// Playwright waits for you: actions wait for the element to be visible, enabled and stable
await page.getByRole("button", { name: "Pay" }).click();

// Web first assertions keep retrying until they pass or time out
await expect(page.getByText("Payment received")).toBeVisible({ timeout: 10_000 });

// Poll anything, such as an API, with expect.poll
await expect.poll(async () => {
  const res = await request.get("/api/orders/42");
  return (await res.json()).status;
}, { timeout: 30_000 }).toBe("shipped");

// Wait for a response the page makes
const [response] = await Promise.all([
  page.waitForResponse(r => r.url().includes("/api/cart") && r.ok()),
  page.getByRole("button", { name: "Add to cart" }).click(),
]);

// Avoid: a fixed sleep is either too long or too short
await page.waitForTimeout(3000);
''', 'Waiting the right way in Playwright', note='Runs for real in {{ch:js-ui-automation}}'),
    'scenario': run('''
// Check 8 product URLs, at most 3 requests at a time, with a timeout on each.
const sleep = ms => new Promise(r => setTimeout(r, ms));
const latency = { "/p/1": 30, "/p/2": 50, "/p/3": 400, "/p/4": 20, "/p/5": 40, "/p/6": 30, "/p/7": 25, "/p/8": 35 };
let active = 0, peak = 0;

async function fakeFetch(url, { signal }) {
  active++; peak = Math.max(peak, active);
  try {
    await new Promise((resolve, reject) => {
      const t = setTimeout(resolve, latency[url]);
      signal.addEventListener("abort", () => { clearTimeout(t); reject(signal.reason); });
    });
    return { url, status: url === "/p/5" ? 404 : 200 };
  } finally {
    active--;
  }
}

async function mapLimit(items, limit, fn) {
  const results = new Array(items.length);
  let next = 0;
  async function worker() {
    while (next < items.length) {
      const i = next++;
      results[i] = await fn(items[i]);
    }
  }
  await Promise.all(Array.from({ length: limit }, worker));
  return results;
}

const urls = Object.keys(latency);
const results = await mapLimit(urls, 3, url =>
  fakeFetch(url, { signal: AbortSignal.timeout(200) })
    .then(r => ({ url, ok: r.status === 200, status: r.status }))
    .catch(e => ({ url, ok: false, status: e.name })));

console.table(results);
console.log("peak parallel requests:", peak);
console.log("broken:", results.filter(r => !r.ok).map(r => `${r.url} (${r.status})`).join(", "));
''', 'A link checker with a concurrency limit and timeouts'),
}

PARTS = [
    part('event-loop', '🔄', 'One thread and the event loop', '''
<h3>The café with one waiter</h3>
<p>A small café in Trogir has eight tables and one waiter. He takes an order, hands it to the kitchen and goes to the next table. He does not stand in front of the stove for ten minutes until the omelette is ready. When the kitchen rings, he brings the plate, but only after he has finished what he is doing at the moment.</p>
<p>JavaScript is this waiter. There is one thread, which means one pair of hands. Slow things such as a request to a server, a timer or reading a file go to the kitchen, that is, to the browser or to Node.js. When something is ready, a small function is placed in a queue. The event loop is the habit of looking at the queue as soon as the hands are free.</p>
<div class="viz" data-viz="lanes" data-k="loop"></div>
<p>Follow the five lines through the animation. &ldquo;1 start&rdquo; is printed at once. The timer goes into the queue on the right, the promise and the microtask into the one in the middle. &ldquo;2 end&rdquo; is printed at once. Now the hands are free, and it becomes clear that the two queues have different priority.</p>
[[order]]
<p>The order 1, 2, 3, 4, 5 does not match the order in which the lines stand in the file. The timer with 0 milliseconds comes last. Zero does not mean &ldquo;now&rdquo;. It means: as soon as possible, but at the back of the queue.</p>
<div class="viz" data-viz="loopsim"></div>
<p>Take the example &ldquo;Nested&rdquo; and predict before you press Simulate. A callback inside a callback goes into the queue only when the outer one runs.</p>
<div class="tw"><table class="jt"><tr><th>Queue</th><th>What goes there</th><th>When it runs</th></tr>
<tr><td>Microtasks</td><td>promise callbacks (<code>then</code>, code after <code>await</code>), <code>queueMicrotask</code></td><td>right after the current code, all of them, before anything else</td></tr>
<tr><td>Tasks (macrotasks)</td><td><code>setTimeout</code>, <code>setInterval</code>, clicks, network and file events</td><td>one per turn of the loop, after the microtasks are empty</td></tr>
</table></div>
<p class="key">JavaScript has one thread. Slow work happens elsewhere, and its callback runs only when the current code is finished, promises first and timers afterwards.</p>
<h3>When the waiter gets stuck</h3>
<p>A guest involves the waiter in a long conversation about his holiday. In the kitchen it rings. It rings again. At the other tables people are looking at the clock.</p>
[[blocking]]
<p>The timer was set to 100 milliseconds. It fires after 500, because a loop occupied the only thread for so long. The kitchen was on time. Nobody came to fetch the plate. That is why there is a simple rule: long calculations are cut into pieces or handed to somebody else, as you saw in {{ch:js-how-it-runs}}.</p>
''', kw=['event loop', 'single thread', 'call stack', 'microtask', 'macrotask', 'task queue', 'setTimeout', 'queueMicrotask', 'blocking', 'non-blocking']),
    part('callbacks', '📞', 'Callbacks', '''
<h3>&ldquo;Ring me when it is ready&rdquo;</h3>
<p>You take your shoes to the cobbler and leave him your telephone number. &ldquo;Ring me when they are ready.&rdquo; You go home and do something else. That is a callback: a function that you hand over so that somebody can call it later.</p>
<p>This was the first way of dealing with slow things, and for a single step it is excellent. In Node.js there is a fixed form for it. The first argument is always the error, and the second one the result. If the error is empty, everything went well.</p>
[[callbacks]]
<p>The first part tries to read a file that does not exist. The code <code>ENOENT</code> means that there is no such entry. The line <code>if (err) return</code> deals with the error first.</p>
<p>Then come three steps, each of which needs the previous one. Look at the shape of the code. It moves to the right with every step. With three steps you can still live with it. With seven, and with error handling at each one, nobody can read it any more. People called it the pyramid of doom or callback hell.</p>
<p>Imagine it with the cobbler. &ldquo;Ring me when the shoes are ready, then I will ring my sister, and when she has time, she will ring you, and when you then have the bill, ring me again.&rdquo; Each single call is reasonable. The whole thing is a tangle.</p>
<p class="key">A callback is a function that is called when slow work is finished. It is fine for one step, but steps that depend on each other become deeply nested.</p>
<div class="tip">Most Node.js APIs now have promise versions: <code>import { readFile } from "node:fs/promises"</code>. For an old callback API, <code>util.promisify(fn)</code> creates one.</div>
<p>You will still see callbacks every day, and rightly so. A click handler is one, and so is the function in <code>map</code>. They are the wrong tool only for long chains of slow steps.</p>
''', kw=['callback', 'error-first callback', 'callback hell', 'promisify', 'fs/promises']),
    part('promises', '🤝', 'Promises', '''
<h3>The cloakroom ticket for something that does not exist yet</h3>
<p>You order a birthday cake for Saturday. The baker gives you a slip of paper. The cake does not exist yet, but the slip is real. You can put it in your pocket, show it or give it to your brother. On Saturday one of two things happens. Either there is a cake, or the baker says: &ldquo;I am sorry, the oven broke down.&rdquo; After that nothing changes any more. A cake that has been handed over does not turn back into an order.</p>
<p>This slip is a promise. It has three states. At first it is pending. Then it becomes either fulfilled, with a value, or rejected, with an error. And then it stays that way.</p>
[[promise]]
<p>In the first line of the output you see the slip itself: pending. With <code>then</code> you say what is to happen when the cake is there. With <code>catch</code> you say what happens if the oven has broken down. <code>finally</code> runs in both cases.</p>
<p>The important thing stands in the middle. If a <code>then</code> gives back a new promise, the chain waits for it. So the steps stand below each other and no longer inside each other. And a single <code>catch</code> at the end is responsible for all of them. The third step fails, and the program jumps straight there.</p>
<div class="viz" data-viz="lanes" data-k="states"></div>
<p>Step through and watch the column &ldquo;State&rdquo;. Each <code>then</code> creates a new slip of its own. That is why one can pass something to the next.</p>
<p>One mistake happens to nearly everybody at the start of a chain. In a <code>then</code> they start a second slow step and forget the word <code>return</code>. The chain does not know anything about this step and runs on. It is like ordering the candles as well and not telling the baker that you want to collect both together. The cake is there, the candles are not, and nobody reports an error. With an arrow function without curly brackets this cannot happen, because it returns its value by itself.</p>
<p>One mistake happens to nearly everybody at the start of a chain. In a <code>then</code> they start a second slow step and forget the word <code>return</code>. The chain does not know anything about this step and runs on. It is like ordering the candles as well and not telling the baker that you want to collect both together. The cake is there, the candles are not, and nobody reports an error. With an arrow function without curly brackets this cannot happen, because it returns its value by itself.</p>
<p class="key">A promise stands for a result that will come later. It is pending, then fulfilled or rejected once and for all, and then passes results along a flat chain.</p>
<h3>When somebody else decides</h3>
[[with-resolvers]]
<p>Sometimes the result does not come from a single request. Here messages arrive one after the other, and only the third is the one you are waiting for. <code>Promise.withResolvers</code> gives you the slip and the pen with which it is signed. As soon as &ldquo;order-confirmed&rdquo; arrives, somebody signs it, and the <code>await</code> further down continues.</p>
<div class="warn">A rejected promise that nobody catches is an <b>unhandled rejection</b>. In Node.js it crashes the process, and in test runners it often shows up as a confusing failure in a different test.</div>
<p>A forgotten <code>catch</code> is like a call from the baker that nobody answers. The problem still exists. You learn of it on Saturday at three, in front of the guests.</p>
''', qa=True, qa_why='Every Playwright, WebdriverIO and Selenium call returns a promise, so you need to know what one is.',
        kw=['Promise', 'pending', 'fulfilled', 'rejected', 'then', 'catch', 'finally', 'chaining', 'unhandled rejection', 'Promise.withResolvers', 'resolve', 'reject']),
    part('async-await', '⏸️', 'async and await', '''
<h3>Reading like a recipe again</h3>
<p>&ldquo;Knead the dough. Wait until it has risen. Then bake it.&rdquo; That is how people write down things that take time. Nobody writes: &ldquo;Knead the dough, and hand over a function that is to be called when it has risen.&rdquo;</p>
<p>With <code>async</code> and <code>await</code> a program can sound like that again. <code>async</code> stands in front of a function and means: something in here will take a while. <code>await</code> stands in front of a promise and means: wait here until it is ready, and give me the value.</p>
[[async-await]]
<p><code>await login("asha")</code> looks like an ordinary line. The second login fails, and an ordinary <code>catch</code> picks up the error. But look at the first line of the output: <code>true</code>. It was printed before the login was complete. When a function waits, only this function waits. The waiter leaves the table and serves the others. An <code>async</code> function therefore always returns a promise, even if a simple text stands behind <code>return</code>.</p>
<p>There is one more place where people like to forget the word. If you write <code>return login(user)</code> inside a <code>try</code>, without <code>await</code>, the promise leaves the block before it has failed. The <code>catch</code> never sees the error. With <code>return await login(user)</code> it does. In most places <code>return</code> alone is fine. Inside a <code>try</code> it makes the difference between caught and lost.</p>
<p>There is one more place where people like to forget the word. If you write <code>return login(user)</code> inside a <code>try</code>, without <code>await</code>, the promise leaves the block before it has failed. The <code>catch</code> never sees the error. With <code>return await login(user)</code> it does. In most places <code>return</code> alone is fine. Inside a <code>try</code> it makes the difference between caught and lost.</p>
<p class="key">await pauses only the function in which it stands and hands you the finished value. Everything else goes on running.</p>
<h3>One after the other or both at once</h3>
<p>Two pots of water have to boil. You can put one on, wait, take it off and then put the second one on. Or you put both on at the same time.</p>
[[seq-par]]
<p>600 milliseconds against 300, for the same two results. Two <code>await</code> lines below each other mean one after the other. <code>Promise.all</code> puts both pots on the stove. This is often the easiest way of making a page faster. Ask of every <code>await</code>: does this step need the result of the previous one. If not, they may run together.</p>
<h3>The test that is always green</h3>
[[forgot-await]]
<p>This is probably the most expensive missing word in the world of testing. The server answers 500, which means it is broken. The first test should notice that. It starts the request and is over before the answer is there. Nobody has complained in the meantime, so it counts as passed. The second test has an <code>await</code> and fails as it should.</p>
<p>Imagine an inspector who rings the bell, does not wait for anyone to open and writes &ldquo;everything in order&rdquo;. Node.js at least prints a warning. Many other tools say nothing.</p>
<div class="qa-box">Every Playwright action (<code>click</code>, <code>fill</code>, <code>goto</code>) and every <code>expect(locator)</code> assertion must be awaited. WebdriverIO and Selenium JavaScript are the same. Cypress is the exception: its commands are queued and you must not await them. Turn on the lint rule <code>no-floating-promises</code> to catch a missing await automatically.</div>
''', qa=['Playwright', 'Selenium', 'WebdriverIO', 'Jest', 'Cypress'], qa_why='A missing await is the number one cause of flaky and falsely passing automated tests.',
        kw=['async', 'await', 'try catch', 'Promise.all', 'sequential', 'parallel', 'forgot await', 'floating promise', 'false positive', 'flaky test', 'top level await']),
    part('combinators', '🧮', 'Running many promises: all, allSettled, race, any', '''
<h3>Four ways of waiting for friends</h3>
<p>You are meeting three friends in front of the cinema. There are different agreements.</p>
<p>&ldquo;We go in when all of us are here. If one cancels, we go home.&rdquo; That is <code>Promise.all</code>. &ldquo;At eight o&rsquo;clock I make a list of who came and who did not.&rdquo; That is <code>Promise.allSettled</code>. &ldquo;The first one to show up or to cancel decides what we do.&rdquo; That is <code>Promise.race</code>. &ldquo;I go in with the first one who really comes. Cancellations do not interest me unless everybody cancels.&rdquo; That is <code>Promise.any</code>.</p>
[[combinators]]
<p>Go through the output with the four agreements in mind. <code>all</code> ends with &ldquo;b broke&rdquo;, although a was ready and c would have been. <code>allSettled</code> delivers both, the value and the reason. <code>race</code> takes the fast one. <code>any</code> skips the broken mirror and takes the second. If all fail, there is an <code>AggregateError</code> with all the reasons in it.</p>
<div class="viz" data-viz="lanes" data-k="combine"></div>
<p>All four run on the same three requests here, on one clock. After 100 milliseconds <code>race</code> and <code>any</code> have made up their minds. After 200 <code>all</code> gives up. Only after 300 does <code>allSettled</code> have its list. And note that the requests go on running even when nobody is interested in them any more.</p>
<div class="tw"><table class="jt"><tr><th>Helper</th><th>Fulfils when</th><th>Rejects when</th><th>Good for</th></tr>
<tr><td><code>Promise.all</code></td><td>all fulfil</td><td>the first one rejects</td><td>steps that must all succeed</td></tr>
<tr><td><code>Promise.allSettled</code></td><td>all have finished, either way</td><td>never</td><td>reports: check every link, list each result</td></tr>
<tr><td><code>Promise.race</code></td><td>the first one settles</td><td>the first one settles with an error</td><td>timeouts</td></tr>
<tr><td><code>Promise.any</code></td><td>the first one fulfils</td><td>all reject (<code>AggregateError</code>)</td><td>the fastest of several mirrors</td></tr>
</table></div>
<p class="key">all needs every result, allSettled reports every result, race takes the first to finish in any way, and any takes the first success.</p>
<p>For a report you almost always want <code>allSettled</code>. If you check 50 links, one broken one should not swallow the other 49 results.</p>
<h3>Calling something off</h3>
<p>You have ordered a taxi, and then a friend takes you along. If you simply drive off with him, the taxi still comes. You have to ring and cancel.</p>
[[abort]]
<p>An <code>AbortController</code> is the telephone for this. You hand its signal along with the request, and with <code>abort()</code> you cancel. In the first example a user leaves the page. In the second the signal cancels by itself after 100 milliseconds. In the third two signals are combined, and whichever comes first counts. Without this your page goes on loading data for a view that has long been closed.</p>
''', qa=['Playwright', 'Jest'], qa_why='Clicking and waiting for a response together, checking many endpoints, and timeouts all use these helpers.',
        kw=['Promise.all', 'Promise.allSettled', 'Promise.race', 'Promise.any', 'AggregateError', 'AbortController', 'AbortSignal', 'AbortSignal.timeout', 'AbortSignal.any', 'cancel', 'timeout']),
    part('waiting', '⏱️', 'Retries, polling and waiting the right way', '''
<h3>At the bus stop</h3>
<p>According to the timetable the bus comes at 8:10. You can sit down with your eyes closed, count to six hundred and then get on, whether there is a bus or not. Nobody does that. You look up now and then, and when it is there, you get on.</p>
<p>Programs do the first thing surprisingly often. &ldquo;Wait three seconds, then the report will be ready.&rdquo; Some days it takes four. On most days half a second.</p>
<div class="viz" data-viz="wait"></div>
<p>Move the slider and compare the two rows. The fixed sleep is right only by chance. The one that looks again and again is always just late enough.</p>
[[poll]]
<p><code>waitFor</code> receives a check and looks every 50 milliseconds. As soon as the check delivers something, it is returned. If the time runs out, an error is thrown, and it says what was being waited for: &ldquo;a button that never appears&rdquo;. This text costs you ten seconds when writing and saves somebody an hour later on.</p>
[[retry]]
<p>Repeating is something different from waiting. Here a call has failed, and it is tried again. After 20 milliseconds, then after 40. The pauses grow, so that a service that is just getting up is not immediately run over by everybody at once.</p>
<p>How long should the limit be? Take the slowest case you would still accept as normal, and double it. A limit that is too short makes healthy things look ill. One that is too long only costs time when something is really broken. And vary the pauses for repeats a little. If a thousand programs all ask again after exactly 40 milliseconds, they all arrive at the door together once more.</p>
<p>How long should the limit be? Take the slowest case you would still accept as normal, and double it. A limit that is too short makes healthy things look ill. One that is too long only costs time when something is really broken. And vary the pauses for repeats a little. If a thousand programs all ask again after exactly 40 milliseconds, they all arrive at the door together once more.</p>
<p class="key">Look again and again until a condition is true, with a limit and a clear message. Repeat failed calls with growing pauses.</p>
[[pw-waits]]
<p>The good test tools do all this for you. Pay attention to the block with <code>Promise.all</code>. The waiting for the response begins before the click. If you clicked first, the answer could already have come and gone by the time you start listening. It is like opening the letterbox before the postman comes.</p>
<div class="qa-box">Retrying a whole test hides flakiness. Use retries for setup calls to unstable services and report retried tests as flaky, but fix the cause: a missing wait for a response, a fixed sleep, or shared test data.</div>
''', qa=['Playwright', 'Cypress', 'Selenium', 'WebdriverIO'], qa_why='Waiting correctly is the difference between a stable suite and a flaky one.',
        kw=['wait', 'polling', 'waitFor', 'sleep', 'fixed sleep', 'retry', 'exponential backoff', 'auto-waiting', 'expect.poll', 'waitForResponse', 'flaky']),
    part('scenario', '🎬', 'Real world scenario: a link checker', '''
<h3>Eight letters and three messengers</h3>
<p>A town hall has eight letters to deliver and three messengers. Each one takes a letter, runs, comes back and takes the next. Nobody has two at the same time. If one stands in front of a closed gate for longer than agreed, he notes it down and comes back. In the evening there is a list with eight lines.</p>
<div class="scenario"><b>The situation</b>Before a release you must check that 8 product pages respond. The server must not get more than 3 requests at once, a page that takes longer than 200 ms counts as broken, and the report must list every page, not stop at the first problem.</div>
[[scenario]]
<p><code>mapLimit</code> is the desk with the letters. Three <code>worker</code> functions run at the same time. Each one takes the next number, <code>next++</code>, waits for the answer, enters it in the right line and takes the next one. Because there is only one thread, two of them can never take the same letter.</p>
<p>Every request carries a signal with it that cancels after 200 milliseconds. Page 3 needs 400, so it is recorded as <code>TimeoutError</code>. Page 5 does not exist, so 404. The <code>catch</code> behind each request turns the error into a line of the list. That is why the run does not stop at the first problem.</p>
<p>The proof stands under the table: at most 3 requests at the same time. The value was measured and not merely promised.</p>
<h3>A second example: the seven weather stations around Bergen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ingrid and Tor look after a hiking page for the area around Bergen. In the morning it is supposed to show the wind from seven small weather stations. Tor has written the first version. It asks one after the other, and each one needs about a second. The page appears after seven seconds, and by then most visitors have gone.</p>
<p>He changes it to <code>Promise.all</code>. Now it takes one second. Both are pleased for exactly four days. On the fifth the page is empty. The station on the northern ridge is covered in snow and does not answer, and with it all the others are gone as well.</p>
<p>&ldquo;What would you say on the telephone?&rdquo; asks Ingrid. &ldquo;Six stations have wind, one does not answer,&rdquo; says Tor. So that is what the page should say. He takes <code>allSettled</code> and gives each request a limit of two seconds. The northern station now gets a grey field with the words &ldquo;no data since yesterday, 18:40&rdquo;.</p>
<p>On Sunday somebody writes that the page has become unreliable, because there is always a grey field. Ingrid writes back that it is the other way round. It was unreliable before. Now it says so.</p>
<h3>A wrong belief: await makes a program slow</h3>
<p>You hear that <code>await</code> blocks everything and should be avoided. It does not block. It lets the others go first. What makes a program slow is the wrong order: seven errands one after the other that could have been done at the same time. The word is not to blame. It is worth asking at each one whether you really have to wait here already.</p>
<p class="key">Limit how many requests run at once, give each one a time limit, and turn every failure into a line of the report.</p>
<h3>What you should take with you</h3>
<p>There is one waiter, and he never stands around. Whatever is slow goes to the kitchen and comes back through a queue. A promise is the slip that you hold in the meantime, and with <code>await</code> the code reads like a recipe. Start together what is independent of each other. Decide deliberately what one failure means for the rest. And never guess how long something takes, if you can look.</p>
<p>Something for today: write a function <code>wait(ms, value)</code> as in this chapter and use it to boil three pots, 300, 200 and 100 milliseconds. Measure the time once with three <code>await</code> lines and once with <code>Promise.all</code>. Write down both numbers before you run it. You should get about 600 and about 300.</p>
''', qa=True, kw=['link checker', 'concurrency limit', 'mapLimit', 'timeout', 'smoke test', 'AbortSignal.timeout', 'report']),
]

LANES = {
    'combine': {'t': 'all, allSettled, race and any on the same three promises', 'code': 'const fast = wait(100, "fast ok");\nconst bad  = fail(200, "500 error");\nconst slow = wait(300, "slow ok");\nPromise.all([fast, bad, slow]);\nPromise.allSettled([fast, bad, slow]);\nPromise.race([fast, bad, slow]);\nPromise.any([fast, bad, slow]);', 'lanes': ['Clock', 'all', 'allSettled', 'race', 'any'], 'tone': [5, 2, 1, 0, 3], 'steps': [{'l': [1, 2, 3], 'v': [['0 ms'], ['pending'], ['pending'], ['pending'], ['pending']], 'm': 'All three requests start at the same time. All four combined promises are pending.'}, {'l': [1, 6, 7], 'v': [['100 ms: fast fulfils'], ['pending'], ['pending'], ['fulfilled: "fast ok"'], ['fulfilled: "fast ok"']], 'm': 'fast is first. race settles with the first result of any kind, any settles with the first success.'}, {'l': [2, 4], 'v': [['200 ms: bad rejects'], ['rejected: "500 error"'], ['pending'], ['fulfilled: "fast ok"'], ['fulfilled: "fast ok"']], 'm': 'bad fails. all rejects at once with that error and stops caring about slow.'}, {'l': [3, 5], 'v': [['300 ms: slow fulfils'], ['rejected: "500 error"'], ['fulfilled: [ok, error, ok]'], ['fulfilled: "fast ok"'], ['fulfilled: "fast ok"']], 'm': 'allSettled waits for every promise and reports each one, fulfilled or rejected. It never rejects.'}]},
    'states': {'t': 'A promise chain, one state at a time', 'code': 'fetch("/api/orders/7")\n  .then(res => res.json())\n  .then(order => order.total)\n  .catch(err => 0)\n  .finally(() => hideSpinner());', 'lanes': ['Promise', 'State', 'What runs'], 'tone': [2, 3, 1], 'steps': [{'l': 1, 'v': [['fetch(...)'], ['pending'], ['the request is on its way']], 'm': 'fetch returns a promise at once. It is pending while the request travels.'}, {'l': 1, 'v': [['fetch(...)'], ['fulfilled: Response'], []], 'm': 'The server answers. The promise is fulfilled with a Response object. It can never change again.'}, {'l': 2, 'v': [['then #1'], ['pending'], ['res.json() reads the body']], 'm': 'The first then callback runs as a microtask. It returns another promise, so the chain waits for it.'}, {'l': 3, 'v': [['then #2'], ['fulfilled: 1250'], ['order => order.total']], 'm': 'The body is parsed. The second then receives the order and returns its total, 1250.'}, {'l': 4, 'v': [['catch'], ['skipped'], []], 'm': 'Nothing failed, so catch is skipped and the value 1250 passes straight through.'}, {'l': 5, 'v': [['finally'], ['fulfilled: 1250'], ['hideSpinner()']], 'm': 'finally runs either way and keeps the value. If the network had failed, every then would be skipped, catch would return 0, and finally would still hide the spinner.'}]},
    'loop': {'t': 'The event loop runs the queues in order',
             'code': 'console.log("1 start");\nsetTimeout(() => console.log("5 timeout"), 0);\nPromise.resolve().then(() => console.log("3 promise"));\nqueueMicrotask(() => console.log("4 microtask"));\nconsole.log("2 end");',
             'lanes': ['Call stack', 'Microtasks', 'Tasks', 'Console'], 'tone': [2, 1, 3, 4],
             'steps': [{'l': 1, 'v': [['main code'], [], [], ['1 start']], 'm': 'The main code starts running on the call stack.'},
                       {'l': 2, 'v': [['main code'], [], ['timeout callback'], ['1 start']], 'm': 'setTimeout hands its callback to the timer. Even with 0 ms it waits in the task queue.'},
                       {'l': 3, 'v': [['main code'], ['promise callback'], ['timeout callback'], ['1 start']], 'm': 'The promise is already resolved, so its then callback goes to the microtask queue.'},
                       {'l': 4, 'v': [['main code'], ['promise callback', 'microtask callback'], ['timeout callback'], ['1 start']], 'm': 'queueMicrotask adds another microtask behind it.'},
                       {'l': 5, 'v': [[], ['promise callback', 'microtask callback'], ['timeout callback'], ['1 start', '2 end']], 'm': 'The main code ends. The call stack is empty, so the event loop takes over.'},
                       {'l': [3, 4], 'v': [[], [], ['timeout callback'], ['1 start', '2 end', '3 promise', '4 microtask']], 'm': 'All microtasks run first, in order, until that queue is empty.'},
                       {'l': 2, 'v': [[], [], [], ['1 start', '2 end', '3 promise', '4 microtask', '5 timeout']], 'm': 'Only then does the loop take one task: the timeout callback.'}]},
}

INFO = {'title': 'Waiting without stopping', 'panels': [
    panel([['e', '🧵'], ['t', 'one thread', {'b': 1}]], 'One thread', 'JavaScript runs one thing at a time.', 'Slow work is handed off so the page stays responsive.'),
    panel([['e', '🤝'], ['t', 'pending → fulfilled', {'b': 1}]], 'Promises', 'A placeholder for a value that comes later.', 'then, catch and finally react to the result.'),
    panel([['e', '⏸️'], ['t', 'await page.click()', {'b': 1}]], 'await', 'Pause this function until the promise settles.', 'Forget it and the test ends before the check runs.'),
    panel([['e', '⏱️'], ['t', 'poll, do not sleep', {'b': 1}]], 'Waiting', 'Check until true, with a timeout.', 'Fixed sleeps are the classic source of flaky tests.')],
    'remember': 'Await every promise you care about, run independent work in parallel, and poll instead of sleeping.'}

REAL = [
    ['🛍️', 'A product page', 'The page asks for details, reviews and stock at the same time with Promise.all, so it loads in the time of the slowest call, not the sum of all three.'],
    ['🔁', 'A flaky payment sandbox', 'A test setup call to a third party sandbox retries with backoff, while the tests themselves never retry silently.'],
    ['🔗', 'Release smoke check', 'A CI job checks 500 URLs with 10 requests at a time and allSettled, then posts the broken ones to the team.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers the event loop, callbacks, promises, async and await, combining promises, cancelling, retries and polling.',
        'यह अध्याय event loop, callbacks, promises, async और await, promises को जोड़ना, cancel करना, retries और polling सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ event loop, callbacks, promises, async ಮತ್ತು await, promises ಜೋಡಣೆ, cancel, retries ಮತ್ತು polling ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ event loop, callbacks, promises, async ଓ await, promises ଯୋଡ଼ିବା, cancel, retries ଓ polling ଶିଖାଏ।',
        'يتناول هذا الفصل حلقة الأحداث والاستدعاءات الراجعة والوعود وasync وawait ودمج الوعود والإلغاء وإعادة المحاولة والاستطلاع.',
        'Dieses Kapitel behandelt die Event Loop, Callbacks, Promises, async und await, kombinierte Promises, Abbruch, Wiederholungen und Polling.'),
    say('event-loop', 'Event loop', 'JavaScript runs on one thread. When the stack is empty, the event loop runs all microtasks first, then one task such as a timer.',
        'JavaScript एक thread पर चलता है। Stack खाली होने पर event loop पहले सारे microtasks, फिर एक task जैसे timer चलाता है।',
        'JavaScript ಒಂದು thread ನಲ್ಲಿ ಓಡುತ್ತದೆ. Stack ಖಾಲಿಯಾದಾಗ event loop ಮೊದಲು ಎಲ್ಲ microtasks, ನಂತರ timer ನಂತಹ ಒಂದು task ಓಡಿಸುತ್ತದೆ.',
        'JavaScript ଗୋଟିଏ thread ରେ ଚାଲେ। Stack ଖାଲି ହେଲେ event loop ପ୍ରଥମେ ସବୁ microtasks, ତାପରେ timer ପରି ଗୋଟିଏ task ଚଲାଏ।',
        'تعمل JavaScript على خيط واحد. عندما يفرغ المكدس تنفذ حلقة الأحداث كل المهام الدقيقة أولًا ثم مهمة واحدة مثل المؤقت.',
        'JavaScript läuft auf einem Thread. Ist der Stack leer, führt die Event Loop erst alle Microtasks aus, dann eine Task wie einen Timer.'),
    say('callbacks', 'Callbacks', 'Callbacks are functions called later. Nested callbacks get deep, so modern code uses promise based versions.',
        'Callbacks बाद में call होने वाले functions हैं। Nested callbacks गहरे हो जाते हैं, इसलिए आधुनिक code promise वाले versions इस्तेमाल करता है।',
        'Callbacks ನಂತರ ಕರೆಯುವ functions. Nested callbacks ಆಳವಾಗುತ್ತವೆ, ಆದ್ದರಿಂದ ಆಧುನಿಕ code promise versions ಬಳಸುತ್ತದೆ.',
        'Callbacks ପରେ call ହେଉଥିବା functions। Nested callbacks ଗଭୀର ହୁଏ, ତେଣୁ ଆଧୁନିକ code promise versions ବ୍ୟବହାର କରେ।',
        'الاستدعاءات الراجعة دوال تستدعى لاحقًا. تتعمق المتداخلة منها، لذا يستخدم الكود الحديث نسخًا تعتمد على الوعود.',
        'Callbacks sind Funktionen, die später aufgerufen werden. Verschachtelt werden sie tief, daher nutzt moderner Code Promise-Versionen.'),
    say('promises', 'Promises', 'A promise is pending, then fulfilled or rejected. Then, catch and finally react to it, and a chain stays flat.',
        'Promise पहले pending होता है, फिर fulfilled या rejected। then, catch और finally उस पर react करते हैं।',
        'Promise ಮೊದಲು pending, ನಂತರ fulfilled ಅಥವಾ rejected. then, catch ಮತ್ತು finally ಅದಕ್ಕೆ ಪ್ರತಿಕ್ರಿಯಿಸುತ್ತವೆ.',
        'Promise ପ୍ରଥମେ pending, ତାପରେ fulfilled କିମ୍ବା rejected। then, catch ଓ finally ତାହା ଉପରେ react କରନ୍ତି।',
        'يكون الوعد معلقًا ثم يتحقق أو يرفض. تستجيب له then وcatch وfinally وتبقى السلسلة مسطحة.',
        'Ein Promise ist erst ausstehend, dann erfüllt oder abgelehnt. then, catch und finally reagieren darauf.'),
    say('async-await', 'async and await', 'await pauses a function until a promise settles. Forgetting await in a test lets it pass while the real check fails later.',
        'await function को promise पूरा होने तक रोकता है। Test में await भूलने से test pass हो जाता है जबकि असली check बाद में fail होता है।',
        'await promise ಮುಗಿಯುವವರೆಗೆ function ನಿಲ್ಲಿಸುತ್ತದೆ. Test ನಲ್ಲಿ await ಮರೆತರೆ test pass ಆಗುತ್ತದೆ, ನಿಜವಾದ check ನಂತರ fail ಆಗುತ್ತದೆ.',
        'await promise ଶେଷ ହେବା ପର୍ଯ୍ୟନ୍ତ function କୁ ଅଟକାଏ। Test ରେ await ଭୁଲିଲେ test pass ହୁଏ, ଅସଲ check ପରେ fail ହୁଏ।',
        'توقف await الدالة حتى يستقر الوعد. نسيانها في الاختبار يجعله ينجح بينما يفشل الفحص الحقيقي لاحقًا.',
        'await pausiert eine Funktion, bis das Promise fertig ist. Fehlt await im Test, besteht er, obwohl die Prüfung später scheitert.'),
    say('combinators', 'Combinators', 'all needs every promise, allSettled reports each one, race takes the first to finish and any takes the first success. AbortController cancels work.',
        'all को हर promise चाहिए, allSettled हर एक बताता है, race पहला खत्म होने वाला और any पहली सफलता लेता है। AbortController काम cancel करता है।',
        'all ಗೆ ಎಲ್ಲ promise ಬೇಕು, allSettled ಪ್ರತಿಯೊಂದನ್ನು ತಿಳಿಸುತ್ತದೆ, race ಮೊದಲು ಮುಗಿದದ್ದು, any ಮೊದಲ ಯಶಸ್ಸು. AbortController ಕೆಲಸ cancel ಮಾಡುತ್ತದೆ.',
        'all କୁ ସବୁ promise ଦରକାର, allSettled ପ୍ରତ୍ୟେକକୁ ଜଣାଏ, race ପ୍ରଥମ ଶେଷ ହେଉଥିବା ଓ any ପ୍ରଥମ ସଫଳତା ନିଏ। AbortController କାମ cancel କରେ।',
        'تحتاج all كل الوعود، وتبلغ allSettled عن كل واحد، وتأخذ race أول من ينتهي وany أول نجاح. ويلغي AbortController العمل.',
        'all braucht jedes Promise, allSettled meldet jedes, race nimmt das erste fertige, any den ersten Erfolg. AbortController bricht Arbeit ab.'),
    say('waiting', 'Waiting', 'Poll until a condition is true instead of sleeping for a fixed time. Retry with backoff for unstable services.',
        'Fixed समय sleep करने की जगह condition true होने तक poll करें। अस्थिर services के लिए backoff के साथ retry करें।',
        'Fixed ಸಮಯ sleep ಬದಲು condition true ಆಗುವವರೆಗೆ poll ಮಾಡಿ. ಅಸ್ಥಿರ services ಗೆ backoff ಜೊತೆ retry ಮಾಡಿ.',
        'Fixed ସମୟ sleep ବଦଳରେ condition true ହେବା ପର୍ଯ୍ୟନ୍ତ poll କରନ୍ତୁ। ଅସ୍ଥିର services ପାଇଁ backoff ସହ retry କରନ୍ତୁ।',
        'استطلع حتى يتحقق الشرط بدل الانتظار لوقت ثابت. أعد المحاولة مع تراجع تدريجي للخدمات غير المستقرة.',
        'Prüfe wiederholt, bis eine Bedingung stimmt, statt fest zu warten. Wiederhole mit Backoff bei instabilen Diensten.'),
    say('scenario', 'Scenario', 'A link checker runs three requests at a time, stops slow ones with a timeout and reports every page.',
        'Link checker एक साथ तीन requests चलाता है, धीमी requests timeout से रोकता है और हर page की report देता है।',
        'Link checker ಒಮ್ಮೆಗೆ ಮೂರು requests ಓಡಿಸುತ್ತದೆ, ನಿಧಾನವಾದವನ್ನು timeout ನಿಂದ ನಿಲ್ಲಿಸುತ್ತದೆ, ಪ್ರತಿ page ವರದಿ ಮಾಡುತ್ತದೆ.',
        'Link checker ଏକାସାଙ୍ଗରେ ତିନୋଟି requests ଚଲାଏ, ଧୀର ଗୁଡ଼ିକୁ timeout ରେ ଅଟକାଏ ଏବଂ ପ୍ରତ୍ୟେକ page ର report ଦିଏ।',
        'يشغل مدقق الروابط ثلاثة طلبات في وقت واحد، ويوقف البطيء منها بمهلة، ويبلغ عن كل صفحة.',
        'Ein Linkprüfer führt drei Anfragen gleichzeitig aus, stoppt langsame per Timeout und meldet jede Seite.'),
    say('practice', 'Hands-on', 'Practise a sleep helper, a timeout wrapper, a retry helper and a concurrency limit.',
        'Sleep helper, timeout wrapper, retry helper और concurrency limit का अभ्यास करें।',
        'Sleep helper, timeout wrapper, retry helper ಮತ್ತು concurrency limit ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Sleep helper, timeout wrapper, retry helper ଓ concurrency limit ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على دالة انتظار وغلاف مهلة ودالة إعادة محاولة وحد للتوازي.',
        'Übe einen Sleep-Helfer, einen Timeout-Wrapper, einen Retry-Helfer und ein Parallelitätslimit.'),
]

QUIZ = [
    quiz('e', 'What does an async function always return?', ['A promise', 'undefined', 'The value directly', 'A callback'], 0, 'Even return 5 is wrapped.', 'The returned value becomes the fulfilled value of a promise.'),
    quiz('e', 'Which helper rejects as soon as one promise rejects?', ['Promise.all', 'Promise.allSettled', 'Promise.any', 'None of them'], 0, 'All or nothing.', 'Promise.all fails fast on the first rejection.'),
    quiz('e', 'In Playwright, what is missing in page.getByRole("button").click() inside an async test?', ['await', 'then', 'async', 'Nothing'], 0, 'Actions return promises.', 'Without await the test moves on before the click finishes.'),
    quiz('m', 'Which runs first: a setTimeout(fn, 0) callback or a Promise.resolve().then(fn) callback?', ['The promise callback', 'The timeout callback', 'They run together', 'It is random'], 0, 'Microtasks before tasks.', 'Promise callbacks are microtasks and run before the next task.'),
    quiz('m', 'Two independent awaits of 300 ms each, one after the other, take about how long?', ['600 ms', '300 ms', '0 ms', '900 ms'], 0, 'One waits for the other.', 'Sequential awaits add up. Promise.all would take about 300 ms.'),
    quiz('m', 'What does Promise.allSettled never do?', ['Reject', 'Fulfil', 'Wait for every promise', 'Return statuses'], 0, 'It always reports.', 'It waits for all and fulfils with a status for each.'),
    quiz('h', 'A test calls getStatus().then(s => assert.equal(s, 200)) without returning or awaiting it. Why does it pass?', ['The test ends before the assertion runs', 'assert.equal never fails', 'then swallows errors', 'Status is 200'], 0, 'Who waits for the promise?', 'Nothing waits for the promise, so the runner sees a test that finished without errors.'),
    quiz('h', 'Promise.any rejects with which error when every promise rejects?', ['AggregateError', 'TypeError', 'RangeError', 'AbortError'], 0, 'It collects all the errors.', 'An AggregateError has an errors array with each reason.'),
    quiz('h', 'Why is page.waitForTimeout(3000) considered a bad wait?', ['It is too long when the app is fast and too short when it is slow', 'It is not supported', 'It clicks the page', 'It never ends'], 0, 'A guess.', 'A fixed sleep wastes time or fails. Waiting for a condition does neither.'),
    quiz('x', 'In Cypress, why should you not write await cy.get("button")?', ['Cypress commands are queued, not promises you await', 'Cypress has no buttons', 'await is not allowed in tests', 'It is faster without'], 0, 'Cypress has its own command queue.', 'Cypress runs its queued commands in order by itself. Mixing await with them breaks that.'),
    quiz('x', 'What is the delay before the 3rd retry when the base is 20 ms and it doubles each time?', ['80 ms', '60 ms', '40 ms', '20 ms'], 0, '20, 40, 80.', 'The waits are base × 2 to the power of (attempt minus 1).'),
    quiz('x', 'What does AbortSignal.any([a, b]) return?', ['A signal that aborts when either a or b aborts', 'The first signal', 'A promise', 'A boolean'], 0, 'Combine reasons to stop.', 'Useful to stop on a timeout or when the user cancels, whichever comes first.'),
]

CALC = [
    calc('e', 'Three API calls take 200, 350 and 150 ms. How many ms does Promise.all take?', '350', 'The slowest decides.', ['They run together, so the time is the longest one.']),
    calc('e', 'The same three calls awaited one after another take how many ms?', '700', 'Add them.', ['<span class="eq">200 + 350 + 150 = 700</span>']),
    calc('m', 'Retry with base 100 ms doubling, 4 attempts. How many ms of waiting in total if all 4 fail?', '700', 'Waits happen between attempts.', ['Three waits: 100, 200 and 400.', '<span class="eq">100 + 200 + 400 = 700</span>']),
    calc('m', 'Polling every 50 ms with a 1000 ms timeout checks at most how many times?', '20', 'Divide.', ['<span class="eq">1000 ÷ 50 = 20</span>']),
    calc('h', 'In the order example, which number is printed last?', '5', 'Tasks come after all microtasks.', ['1 and 2 are the main code.', '3 and 4 are microtasks.', '5 is the timeout task.']),
    calc('h', '12 requests of 100 ms each run with a limit of 3 at a time. About how many ms in total?', '400', 'Batches of 3.', ['<span class="eq">12 ÷ 3 = 4</span> rounds.', '<span class="eq">4 × 100 = 400</span> ms.']),
    calc('x', 'A test suite has 200 fixed sleeps of 2 s. The real waits average 0.4 s. How many seconds are wasted per run?', '320', 'Wasted time per sleep times count.', ['<span class="eq">2 − 0.4 = 1.6</span> s per sleep.', '<span class="eq">1.6 × 200 = 320</span> s.']),
    calc('x', 'The exponential backoff delay is base × 2<sup>n−1</sup>. With base 250 ms, what is the delay before attempt 5, that is after 4 failures?', '2000', 'n is 4 here.', ['<span class="eq">250 × 2<sup>3</sup> = 250 × 8 = 2000</span> ms.']),
]

EX = [
    ex('sleep', 'e', 'A sleep helper', '<p>Write <code>sleep(ms, value)</code> that returns a promise which fulfils with <code>value</code> after <code>ms</code> milliseconds.</p>',
       'function sleep(ms, value) {\n  \n}\n',
       [('sleep(10, "done")', 'done'), ('(async () => { const t = Date.now(); await sleep(50); return Date.now() - t >= 45; })()', True)],
       'function sleep(ms, value) {\n  return new Promise(resolve => setTimeout(() => resolve(value), ms));\n}', hint='<code>new Promise(resolve =&gt; setTimeout(...))</code>.', why='Wrapping a callback API in a promise is how almost every async helper is built.'),
    ex('timeout', 'm', 'Give up after a timeout', '<p>Write <code>withTimeout(promise, ms)</code>. It fulfils with the promise value if it settles in time, otherwise it rejects with an Error whose message is <code>"Timed out after ms ms"</code> (with the number).</p>',
       'function withTimeout(promise, ms) {\n  \n}\n',
       [('withTimeout(new Promise(r => setTimeout(() => r("ok"), 10)), 100)', 'ok'),
        ('withTimeout(new Promise(r => setTimeout(() => r("late"), 200)), 30).catch(e => e.message)', 'Timed out after 30 ms')],
       'function withTimeout(promise, ms) {\n  const timer = new Promise((_, reject) =>\n    setTimeout(() => reject(new Error(`Timed out after ${ms} ms`)), ms));\n  return Promise.race([promise, timer]);\n}',
       hint='<code>Promise.race</code> with a promise that rejects after <code>ms</code>.', why='race settles with whichever finishes first. A production version also clears the timer, which AbortSignal.timeout does for you.'),
    ex('retry', 'h', 'Retry a flaky call', '<p>Write <code>retry(fn, attempts)</code> that calls the async function <code>fn</code> and returns its result. If it throws, call it again, up to <code>attempts</code> times in total. If the last attempt also throws, reject with that last error.</p>',
       'async function retry(fn, attempts) {\n  \n}\n',
       [('(async () => { let n = 0; return await retry(async () => { n++; if (n < 3) throw new Error("x"); return n; }, 5); })()', 3),
        ('(async () => { let n = 0; try { await retry(async () => { n++; throw new Error("down " + n); }, 2); } catch (e) { return [n, e.message]; } })()', [2, 'down 2'])],
       'async function retry(fn, attempts) {\n  let lastError;\n  for (let i = 0; i < attempts; i++) {\n    try {\n      return await fn();\n    } catch (e) {\n      lastError = e;\n    }\n  }\n  throw lastError;\n}',
       hint='A loop with <code>try</code> and <code>return await fn()</code> inside.', why='<code>return await</code> inside <code>try</code> matters: without await, a rejection would escape the try block and skip the retry.'),
    ex('limit', 'x', 'Run with a concurrency limit', '<p>Write <code>mapLimit(items, limit, fn)</code> that calls the async <code>fn(item)</code> for every item, with at most <code>limit</code> calls running at the same time, and returns the results in the original order.</p>',
       'async function mapLimit(items, limit, fn) {\n  \n}\n',
       [('(async () => { let active = 0, peak = 0; const out = await mapLimit([30, 10, 20, 5, 15], 2, async ms => { active++; peak = Math.max(peak, active); await new Promise(r => setTimeout(r, ms)); active--; return ms * 2; }); return [out, peak]; })()', [[60, 20, 40, 10, 30], 2]),
        ('mapLimit([], 3, async x => x)', [])],
       'async function mapLimit(items, limit, fn) {\n  const results = new Array(items.length);\n  let next = 0;\n  async function worker() {\n    while (next < items.length) {\n      const i = next++;\n      results[i] = await fn(items[i]);\n    }\n  }\n  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));\n  return results;\n}',
       hint='Start <code>limit</code> workers. Each one takes the next index in a loop until none are left.', why='Saving each result at its own index keeps the order, even though calls finish in a different order.'),
]

T = {
    'slug': 'js-async', 'title': 'Asynchronous JavaScript: Promises, async and await', 'short': 'Async JavaScript', 'emoji': '⏳', 'module': MODULE, 'minutes': 18,
    'lead': 'How one thread handles slow work with the event loop, callbacks, promises, async and await, running promises together, cancelling with AbortController, and waiting with retries and polling instead of fixed sleeps.',
    'desc': 'Event loop, microtasks, callbacks, promises, async, await, Promise.all, allSettled, race, any, AbortController, retries with backoff and polling.',
    'summary': 'The single thread and the event loop with microtasks and tasks, error first callbacks, promises and chaining, Promise.withResolvers, async and await, sequential against parallel awaits, the missing await that makes a test pass by mistake, all, allSettled, race and any, AbortController and AbortSignal.timeout, polling and retry with exponential backoff, waiting in Playwright, and a link checker with a concurrency limit.',
    'keywords': ['event loop', 'microtask', 'callback', 'Promise', 'then', 'catch', 'async', 'await', 'Promise.all', 'Promise.allSettled', 'Promise.race', 'Promise.any', 'AbortController', 'timeout', 'retry', 'backoff', 'polling', 'flaky tests'],
    'qa_intro': 'Every browser and API action in a test is asynchronous. Missing awaits and fixed sleeps cause most flaky tests, and this chapter shows both.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
