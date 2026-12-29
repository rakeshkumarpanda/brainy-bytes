# Chapter 18: Node.js in depth: events, streams and backpressure, buffers and crypto, the built in SQLite database, processes and signals, and command line tools.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional style, metaprogramming and Node.js in depth.')

CODES = {
    'events': run('''
import { EventEmitter, once, on } from "node:events";

// A tiny test runner that reports progress with events
class Runner extends EventEmitter {
  async run(tests) {
    this.emit("start", tests.length);
    for (const [name, fn] of tests) {
      try { await fn(); this.emit("pass", name); }
      catch (e) { this.emit("fail", name, e.message); }
    }
    this.emit("end");
  }
}

const runner = new Runner();
let passed = 0;
runner.on("start", n => console.log(`running ${n} tests`));
runner.on("pass", () => passed++);
runner.on("fail", (name, msg) => console.log(`✖ ${name}: ${msg}`));
runner.once("end", () => console.log(`${passed} passed`));

const finished = once(runner, "end");               // a promise for one event
await runner.run([["login", async () => {}], ["cart", async () => { throw new Error("expected 2, got 3"); }], ["search", async () => {}]]);
await finished;

// An "error" event with no listener throws, so always listen for it
try { new EventEmitter().emit("error", new Error("socket closed")); } catch (e) { console.log("unhandled error event:", e.message); }

// Events as an async iterator, stopped by an AbortSignal
const ticker = new EventEmitter(), ac = new AbortController();
setTimeout(() => { ticker.emit("tick", 1); ticker.emit("tick", 2); ac.abort(); }, 5);
try { for await (const [n] of on(ticker, "tick", { signal: ac.signal })) console.log("tick", n); }
catch (e) { console.log("stopped:", e.name); }
''', 'EventEmitter: on, once, error and async iteration'),
    'streams': run('''
import { Readable, Transform, Writable } from "node:stream";
import { pipeline } from "node:stream/promises";
import { createWriteStream, createReadStream } from "node:fs";
import { createInterface } from "node:readline";

// 1. Generate a large log file without holding it in memory
function* lines() {
  for (let i = 1; i <= 50_000; i++) yield `${i} ${i % 97 === 0 ? 500 : 200} /api/item/${i % 50}\\n`;
}
await pipeline(Readable.from(lines()), createWriteStream("big.log"));

// 2. Transform stream: keep only the 5xx lines and turn them into JSON
const onlyErrors = new Transform({
  objectMode: true,
  transform(line, _enc, done) {
    const [id, status, path] = line.split(" ");
    if (status >= 500) this.push({ id: +id, status: +status, path });
    done();
  },
});

// 3. Writable sink that counts
let errors = 0, first;
const counter = new Writable({ objectMode: true, write(row, _enc, done) { errors++; first ??= row; done(); } });

const rl = createInterface({ input: createReadStream("big.log"), crlfDelay: Infinity });
await pipeline(Readable.from(rl), onlyErrors, counter);
console.log("5xx lines:", errors, "| first:", first);
console.log("memory stays small: the file was never read into one string");
''', 'Streams: generate, filter and count a big file', play=False),
    'backpressure': run('''
import { Writable } from "node:stream";

// A slow writer with a small buffer
const slow = new Writable({
  highWaterMark: 4,                                    // bytes before write() asks you to wait
  write(chunk, _enc, done) { setTimeout(done, 1); },
});

let refused = 0, drained = 0;
slow.on("drain", () => drained++);
for (let i = 0; i < 10; i++) if (!slow.write("ab")) refused++;
console.log("write() returned false", refused, "times: stop and wait for drain");

// The right way: await drain when write() returns false (pipeline does this for you)
async function writeAll(stream, chunks) {
  for (const c of chunks) if (!stream.write(c)) await new Promise(r => stream.once("drain", r));
}
await writeAll(slow, Array(10).fill("ab"));
console.log("drain events so far:", drained > 0);
''', 'Backpressure: when the reader is slower than the writer', play=False),
    'buffers': run('''
import { createHash, createHmac, randomUUID, timingSafeEqual, randomInt } from "node:crypto";

const buf = Buffer.from("Héllo ₹", "utf8");
console.log(buf, buf.length, "bytes for", "Héllo ₹".length, "characters");
console.log(buf.toString("hex"), buf.toString("base64"), Buffer.from("SMOpbGxvIOKCuQ==", "base64").toString());
console.log(buf instanceof Uint8Array);

// Hash a file's bytes for golden file tests: same bytes, same hash
const report = JSON.stringify({ passed: 41, failed: 1 });
console.log("sha256:", createHash("sha256").update(report).digest("hex").slice(0, 16), "...");

// HMAC signatures, as used by webhooks: compare in constant time
const secret = "whsec_test";
const sign = body => createHmac("sha256", secret).update(body).digest();
const sent = sign('{"event":"order.paid"}');
console.log("valid signature:", timingSafeEqual(sent, sign('{"event":"order.paid"}')));
console.log("tampered body:", timingSafeEqual(sent, sign('{"event":"order.refunded"}')));
console.log("unique ids:", typeof randomUUID(), randomInt(1, 7) >= 1);
''', 'Buffers, hashes and HMAC signatures', play=False),
    'sqlite': run('''
import { DatabaseSync } from "node:sqlite";

// A real SQL database built into Node.js: perfect for test data and quick checks
const db = new DatabaseSync(":memory:");
db.exec(`
  CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, role TEXT NOT NULL);
  CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), total REAL, status TEXT);
`);
const addUser = db.prepare("INSERT INTO users (email, role) VALUES (?, ?)");
const addOrder = db.prepare("INSERT INTO orders (user_id, total, status) VALUES (?, ?, ?)");
for (const [email, role] of [["asha@shop.test", "admin"], ["ravi@shop.test", "customer"], ["li@shop.test", "customer"]]) addUser.run(email, role);
for (const [u, t, s] of [[2, 450, "paid"], [2, 120, "refunded"], [3, 980, "paid"], [3, 40, "new"]]) addOrder.run(u, t, s);

// Parameters, never string building, so test data with quotes is safe
console.log(db.prepare("SELECT id, role FROM users WHERE email = ?").get("ravi@shop.test"));

const report = db.prepare(`
  SELECT u.email, COUNT(o.id) AS orders, SUM(CASE WHEN o.status = 'paid' THEN o.total ELSE 0 END) AS paid
  FROM users u LEFT JOIN orders o ON o.user_id = u.id GROUP BY u.id ORDER BY paid DESC`).all();
console.table(report.map(r => ({ ...r })));

try { addUser.run("asha@shop.test", "customer"); } catch (e) { console.log("constraint:", e.message); }
''', 'The built in SQLite database', play=False),
    'process': run('''
import { spawn } from "node:child_process";

// spawn streams output as it arrives, unlike exec which waits for the end
const child = spawn(process.execPath, ["-e", `
  let n = 0;
  const t = setInterval(() => console.log("test", ++n, "passed"), 10);
  process.on("SIGTERM", () => { clearInterval(t); console.log("cleaning up, closing the browser"); process.exit(0); });
`]);

let lines = 0;
child.stdout.setEncoding("utf8");
child.stdout.on("data", chunk => {
  for (const line of chunk.trim().split("\\n")) {
    console.log("child:", line);
    if (++lines === 3) child.kill("SIGTERM");          // ask it to stop nicely
  }
});
const [code, signal] = await new Promise(r => child.on("exit", (c, s) => r([c, s])));
console.log("exit code", code, "signal", signal);
''', 'Child processes, streaming output and graceful shutdown', play=False),
    'cli': test({
        'package.json': pkg('log-check', 'module', {'test': 'node --test'}) .replace('"private": true', '"private": true,\n  "bin": { "log-check": "./bin/log-check.js" }'),
        'bin/log-check.js': '''
#!/usr/bin/env node
import { parseArgs, styleText } from "node:util";
import { createReadStream } from "node:fs";
import { createInterface } from "node:readline";

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    "max-errors": { type: "string", default: "0" },
    json: { type: "boolean", default: false },
    help: { type: "boolean", short: "h" },
  },
});
if (values.help || positionals.length === 0) {
  console.log("usage: log-check [--max-errors N] [--json] FILE");
  process.exit(values.help ? 0 : 2);                      // 2 means "used wrongly"
}

let total = 0, errors = 0;
for await (const line of createInterface({ input: createReadStream(positionals[0]) })) {
  total++;
  if (/ 5\\d\\d /.test(line)) errors++;
}
const ok = errors <= Number(values["max-errors"]);
if (values.json) console.log(JSON.stringify({ total, errors, ok }));
else console.log(styleText(ok ? "green" : "red", `${errors} errors in ${total} lines`));
process.exitCode = ok ? 0 : 1;                            // CI fails the job on 1
''',
        'test/cli.test.js': '''
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { writeFileSync } from "node:fs";

const cli = (...args) => spawnSync(process.execPath, ["bin/log-check.js", ...args], { encoding: "utf8" });
writeFileSync("ok.log", "GET /a 200 \\nGET /b 200 \\n");
writeFileSync("bad.log", "GET /a 200 \\nPOST /orders 503 \\nGET /b 500 \\n");

test("no file prints usage and exits with 2", () => {
  const r = cli();
  assert.equal(r.status, 2);
  assert.match(r.stdout, /usage/);
});
test("a clean log passes", () => {
  assert.deepEqual(JSON.parse(cli("--json", "ok.log").stdout), { total: 2, errors: 0, ok: true });
});
test("errors over the limit fail with exit code 1", () => {
  const r = cli("bad.log");
  assert.equal(r.status, 1);
  assert.equal(r.stdout.trim(), "2 errors in 3 lines");
});
test("--max-errors raises the limit", () => assert.equal(cli("--max-errors", "2", "bad.log").status, 0));
''',
    }, 'npm test', 'A command line tool with parseArgs, tested with spawnSync', show=['bin/log-check.js', 'test/cli.test.js'],
        replace=[(r' \([\d.]+ms\)', ''), (r'ℹ duration_ms [\d.]+', 'ℹ duration_ms 212.4')]),
}

LANES = {
    'backpressure': {'t': 'Backpressure: write, pause, drain, resume', 'code': 'const out = fs.createWriteStream("big.csv", { highWaterMark: 16 * 1024 });\nfor (const row of rows) {\n  if (!out.write(row)) await once(out, "drain");\n}', 'lanes': ['Your loop', 'Buffer in memory (16 KB limit)', 'Disk'], 'tone': [2, 5, 1], 'steps': [{'l': 3, 'v': [['write 4 KB: true'], ['4 KB'], []], 'm': "write puts the chunk in the stream's buffer and returns true: there is room for more."}, {'l': 3, 'v': [['write 4 KB: true'], ['8 KB'], ['writing...']], 'm': 'The disk starts writing in the background, but the loop is faster.'}, {'l': 3, 'v': [['write 4 KB: true'], ['12 KB'], ['writing...']], 'm': 'The buffer keeps growing because the producer is faster than the disk.'}, {'l': 3, 'v': [['write 4 KB: false'], ['16 KB, full'], ['writing...']], 'm': 'The buffer reached highWaterMark, so write returns false. That is the signal to stop.'}, {'l': 3, 'v': [['await once(out, "drain")'], ['8 KB'], ['8 KB written']], 'm': 'The loop pauses. Memory stays small while the disk catches up.'}, {'l': 3, 'v': [['drain fired, keep going'], ['0 KB'], ['16 KB written']], 'm': 'When the buffer is empty, the stream emits drain and the loop continues. Ignoring false would let memory grow until the process crashes on a big file.'}]},
}

PARTS = [
    part('events', '📣', 'Events and EventEmitter', '''
<h3>The bell in the school corridor</h3>
<p>At ten o&rsquo;clock the bell rings in a school. The bell does not know who hears it. The children run into the yard, the caretaker opens the back door, the kitchen puts the milk out. If one day somebody new wants to react to it, nothing about the bell needs to be changed. The newcomer just has to listen.</p>
<p>Large parts of Node.js are built like that. A part says &ldquo;something has happened&rdquo; and does not know who is interested. This part is called an <b>EventEmitter</b>. Saying it is <code>emit</code>, and listening is <code>on</code>. With <code>once</code> you listen only the first time. Servers, connections, streams and started programs all report in this way.</p>
<p>One thing is different from what many expect. <code>emit</code> does not wait and does not put anything in a queue. It calls the listeners directly, one after the other, in the order in which they registered. Only when the last one is finished does the program go on after <code>emit</code>. If one of them dawdles, everybody waits.</p>
[[events]]
<p>The class <code>Runner</code> is a tiny test runner. It runs the tests and reports: start, pass, fail, end. It prints nothing itself. Printing is done by listeners outside. This is how real test tools work too. One listener writes to the screen, another writes a file for the build server, a third sends a message to the chat, and the runner knows none of them.</p>
<p><code>once(runner, "end")</code> turns an event into a promise, so that you can wait for it with <code>await</code>. Notice that it stands before the start. Whoever starts listening after the bell has rung hears nothing.</p>
<p>Then there is a special name. If an emitter reports <code>"error"</code> and nobody is listening, Node.js does not shrug. It throws the error, and in a real program that means the end. The reasoning behind it: an error that nobody hears should not disappear.</p>
<p>At the end <code>on</code> turns the events into a sequence for <code>for await</code>. Two ticks arrive, then the abort signal ends the loop with an <code>AbortError</code>. This is not a breakdown, only the normal way of leaving.</p>
<div class="warn">An <code>"error"</code> event with no listener throws and can crash the process. Every emitter you create, and every stream and socket you use, needs an error listener or a <code>pipeline</code> that handles errors for you.</div>
<p class="key">An emitter reports, and any number of listeners react, directly and in order. Register before it starts, and always listen for &ldquo;error&rdquo;.</p>
''', qa=True, qa_why='Test runners, reporters and browser drivers report progress through events, and custom reporters listen to them.',
        kw=['EventEmitter', 'on', 'once', 'emit', 'error event', 'events.once', 'events.on', 'async iterator', 'AbortSignal', 'listener', 'reporter']),
    part('streams', '🌊', 'Streams and backpressure', '''
<h3>A chain of buckets</h3>
<p>A barn is burning, and the pond is a hundred metres away. Nobody carries the whole pond to the barn. People stand in a row, and one bucket after another goes from hand to hand. At each moment only a few litres are on their way. In the end the whole pond may have passed through.</p>
<p>A <b>stream</b> is such a chain. Data moves in small pieces, called <b>chunks</b>. A log file with 5 gigabytes never has to be in memory as a whole. There are three roles. A <code>Readable</code> fills buckets. A <code>Writable</code> empties them. A <code>Transform</code> stands in the middle and does something with the content: filter, compress, convert.</p>
<p><code>pipeline</code> puts the people in a row. It has a second task that is easy to overlook. If one of them falls over, it stops the entire chain and cleans up, so that no open file is left behind.</p>
[[streams]]
<p>The program does three things. First it creates a file with 50,000 lines. The lines come from a generator, one at a time, so they never exist all together. Then the file is read again line by line. The <code>Transform</code> looks at each line and passes on only those with a status of 500 and above, as an object. The last station counts them and remembers the first.</p>
<p>The number is easy to check. Every 97th line is an error. 50,000 divided by 97 is 515 and a bit, so 515 lines. The first one is line 97, and 97 divided by 50 leaves 47, so the path ends with 47.</p>
<p>With <code>objectMode</code> you say that the pieces are not bytes but finished objects.</p>
<h3>When the last one cannot keep up</h3>
<p>Back to the chain. The man at the pond is young and strong and fills two buckets a second. The woman at the barn needs two seconds to empty one. If nobody says anything, the full buckets pile up in the middle until there is no room left. What is missing is a shout: &ldquo;Stop, wait!&rdquo; And later: &ldquo;Go on!&rdquo;</p>
<p>This shout is called <b>backpressure</b>. In Node.js it is the return value of <code>write()</code>. If it is <code>false</code>, that means: I have accepted this, but please do not send any more. Later comes the event <code>drain</code>: the pile is gone, carry on.</p>
<div class="viz" data-viz="lanes" data-k="backpressure"></div>
<p>The animation has three lanes: your loop, the buffer in memory with a limit of 16 KB, and the disk. Watch how the buffer grows with every <code>write</code> until the answer is <code>false</code>. Then the loop waits, the disk catches up, the buffer empties, and <code>drain</code> sets the loop going again.</p>
<p>The treacherous thing is that ignoring it does not fail at first. <code>write()</code> still accepts everything. With a small file you notice nothing at all. With a large one the memory fills up, and after some minutes the program dies, on the server and at night, of course.</p>
[[backpressure]]
<p>This example shows both. The first loop writes ten times without caring and counts how often it was asked to stop. The buffer holds only 4 bytes, and each <code>"ab"</code> is two, so the second call already returns <code>false</code>. The function <code>writeAll</code> does it right. If the answer is <code>false</code>, it waits for <code>drain</code> before sending more.</p>
<p>You will seldom write this yourself. <code>pipeline</code> and <code>for await</code> take care of it, and that is the best reason for using them.</p>
<p class="key">Streams carry data in small pieces, so size no longer matters. When write returns false, wait for drain, or let pipeline do it for you.</p>
''', qa=True, qa_why='Reading huge logs, HAR files and test result exports needs streams, or the test tool runs out of memory.',
        kw=['streams', 'Readable', 'Writable', 'Transform', 'pipeline', 'stream/promises', 'backpressure', 'highWaterMark', 'drain', 'readline', 'Readable.from', 'objectMode', 'big files']),
    part('buffers', '🔢', 'Buffers, encodings and crypto', '''
<h3>The same word in Braille, in Morse and in ink</h3>
<p>A word can be written in ink, in raised dots or in short and long sounds. It is the same word, but the number of signs is different. Whoever wants to know how much paper is needed has to ask in which script.</p>
<p>In a file or on a cable there are no letters, only numbers from 0 to 255, the <b>bytes</b>. A <b>Buffer</b> is a row of such numbers. For text to become bytes, you need an agreement, the <b>encoding</b>. Today that is almost always UTF-8. An ordinary English letter needs one byte, é needs two, ₹ needs three, and an emoji usually four.</p>
[[buffers]]
<p>The first line shows it. &ldquo;Héllo ₹&rdquo; has seven characters and ten bytes. In the row of numbers you can see <code>c3 a9</code> for the é and <code>e2 82 b9</code> for the ₹. This is important if a rule says &ldquo;at most 100 characters&rdquo; while the database means bytes. A text made up of a hundred letters of Hindi does not fit into it.</p>
<p><code>hex</code> and <code>base64</code> are two ways of writing bytes as ordinary text, so that they can travel through an email or a JSON file, for example. Neither is a secret. Anyone can turn it back, as the third expression shows.</p>
<h3>A fingerprint and a seal</h3>
<p>Now for two tools from the <code>crypto</code> module. A <b>hash</b> is a fingerprint. From any amount of data it makes a short text of a fixed length. The same bytes give the same fingerprint, and if a single comma changes, it is a completely different one. In this way you can compare two files of a gigabyte by comparing two short lines.</p>
<p>But anybody can take a fingerprint. If a stranger changes a message, he simply takes a new one. That is why there is <b>HMAC</b>, a seal. A secret that only the two sides know goes into the calculation. Whoever does not know it cannot produce the right seal.</p>
<p>Payment services do it like this when they report &ldquo;this order has been paid&rdquo; to your server. Such a call is known as a webhook. In the example the seal of <code>order.paid</code> is right, and as soon as the text is changed to <code>order.refunded</code>, it no longer fits.</p>
<p>The comparison uses <code>timingSafeEqual</code>. An ordinary comparison stops at the first difference, and from the tiny differences in time somebody could learn how much was already right. This one always takes equally long. It does insist that both sides have the same length, so check that first with foreign input.</p>
<div class="qa-box">Testing webhooks means checking signatures: compute the HMAC of the exact raw body with the shared secret and compare with <code>timingSafeEqual</code>. Also test a changed body, a wrong secret and a missing signature header, which must all be rejected.</div>
<p class="key">Text and bytes have different lengths. A hash shows that nothing has changed, an HMAC also shows that the sender knows the secret.</p>
<p>The word &ldquo;exact&rdquo; in the box above deserves attention. If the server first reads the JSON and then writes it out anew, a space may be different, and the seal no longer fits. Calculate it over the bytes exactly as they arrived.</p>
''', qa=True, qa_why='Webhook signatures, file checksums and binary uploads all need bytes, hashes and HMACs in tests.',
        kw=['Buffer', 'Uint8Array', 'encoding', 'UTF-8', 'base64', 'hex', 'crypto', 'createHash', 'sha256', 'HMAC', 'timingSafeEqual', 'randomUUID', 'webhook signature']),
    part('sqlite', '🗄️', 'The built in SQLite database', '''
<h3>A filing cabinet in a drawer</h3>
<p>For a single evening&rsquo;s quiz with eighty questions, nobody rents an archive with a reading room and staff. But a pile of loose slips is a nuisance as well. A small box with dividers is just right.</p>
<p>A big database such as PostgreSQL is the archive. It runs as a program of its own, with users, passwords and maintenance. <b>SQLite</b> is the small box. The whole database is one file, or it lives only in memory and disappears at the end. In Node.js it is already built in, as <code>node:sqlite</code>. You need to install nothing.</p>
[[sqlite]]
<p><code>:memory:</code> means that nothing is saved. Two tables are created, users and orders. The users get their numbers automatically: Asha 1, Ravi 2, Li 3.</p>
<p>Then come the two <code>prepare</code> lines. The query is given once with question marks as gaps, and afterwards filled again and again. This is faster. Above all it is safe: whatever is in the value is content and never part of the command. It is the same thought as with the clerk who keeps form and answers apart, in {{ch:js-metaprogramming}}.</p>
<p>The report joins both tables. <code>LEFT JOIN</code> means that users without orders are included too, and that is why Asha appears with 0. Ravi has two orders, but only the 450 were paid, the other was refunded. Li comes first with 980.</p>
<p>The odd words <code>[Object: null prototype]</code> before the first result need not worry you. The row is an object without relatives, so that a column called <code>toString</code> cannot cause any confusion. The line with <code>console.table</code> copies each row into an ordinary object.</p>
<p>The last line tries to enter the same email address twice. The database refuses. That is a second net underneath your own checks, and it holds even if two requests arrive at the same moment.</p>
<div class="tip">Always use prepared statements with <code>?</code> placeholders. Test data such as <code>O'Brien</code> then works, and so does an SQL injection test that tries <code>' OR '1'='1</code>.</div>
<p class="key">node:sqlite is a real SQL database with no server and no installation. Always fill in values through placeholders.</p>
<p>For tests this is a present. Each test gets its own fresh database in memory in a few milliseconds, and none can leave dirt behind for the next.</p>
''', qa=True, qa_why='Database checks after an API or UI action confirm that data was really saved, which UI checks alone cannot prove.',
        kw=['node:sqlite', 'SQLite', 'DatabaseSync', 'SQL', 'prepared statement', 'placeholder', 'JOIN', 'GROUP BY', 'test data', 'database testing', 'constraint']),
    part('process', '⚙️', 'Processes, signals and graceful shutdown', '''
<h3>The site manager and the crane</h3>
<p>On a building site the manager does not climb onto the crane himself. He radios the crane driver, who works on his own, at his own pace, and reports: first beam in place, second beam in place. When it gets stormy, the manager radios &ldquo;please finish&rdquo;. The driver puts the load down, secures the crane and climbs down. Nobody would simply cut the power while three tonnes are hanging in the air.</p>
<p>A Node.js program can start others in the same way. <code>spawn</code> starts a <b>child process</b>, a program of its own with its own memory. What it writes arrives bit by bit while it is still running. The sister function <code>exec</code> waits until the end and hands over everything in one piece, which is fine for short commands.</p>
<p>The radio messages are called <b>signals</b>. <code>SIGINT</code> comes when you press Ctrl and C. <code>SIGTERM</code> means &ldquo;please finish&rdquo;, and that is how build servers and Docker stop a program. <code>SIGKILL</code> is the power cut. It cannot be caught.</p>
[[process]]
<p>The child counts tests every ten milliseconds. The parent reads along, and after the third line it radios <code>SIGTERM</code>. The child has set up a listener for it: stop the clock, say that it is tidying up, leave with 0.</p>
<p>Look at the last line of output: <code>exit code 0 signal null</code>. The child has left on its own. If it had not had a listener, the signal would have ended it, and there would stand no code but <code>SIGTERM</code>. On Windows there are no real signals, and there <code>kill</code> ends the program immediately.</p>
<p>Why this matters becomes clear when a build is stopped and nobody has caught the signal. Then browsers go on running that no one is looking at any more. After twenty stopped builds the machine is slow, and nobody knows why.</p>
<div class="note">Exit codes are the contract with CI: 0 means success, 1 means the check failed, and 2 is the usual code for "used wrongly". Set <code>process.exitCode</code> instead of calling <code>process.exit()</code> so pending output is still written.</div>
<p class="key">spawn delivers output while the program is running. Catch SIGTERM, tidy up, leave. The exit code is the only word that the build server understands.</p>
<p>The advice about <code>process.exitCode</code> is based on experience. <code>process.exit()</code> slams the door at once, and the last lines of the report may still be on their way. If you only set the code, the program ends by itself as soon as there is nothing left to do.</p>
''', qa=['CI', 'Node.js'], qa_why='Starting servers for tests, stopping them cleanly and returning the right exit code are what make a suite reliable in CI.',
        kw=['child_process', 'spawn', 'exec', 'stdout', 'signals', 'SIGTERM', 'SIGINT', 'graceful shutdown', 'exit code', 'process.exitCode', 'kill']),
    part('cli', '💻', 'Building and testing a command line tool', '''
<h3>A tool for the belt</h3>
<p>A good tool has a handle, does one thing, and you can tell from the outside whether it has worked. The pliers do not explain anything. A small program for the command line is similar. It gets a file, it does one thing, and it gives back a sign: good or not good.</p>
<div class="scenario"><b>The situation</b>The release pipeline needs a small tool that reads a server log and fails the job when there are more 5xx errors than allowed.</div>
[[cli]]
<p>Start with <code>parseArgs</code>. It splits what the person typed into options and the rest. <code>--max-errors 2</code> is an option with a value, <code>--json</code> is a switch, and the file name is the rest, called <code>positionals</code>. Unknown options lead to an error, so a typing mistake does not go unnoticed.</p>
<p>If the file name is missing, the program prints how to use it and leaves with the code 2. That is a convention: 1 means &ldquo;checked and found bad&rdquo;, and 2 means &ldquo;you have used me wrongly&rdquo;. For a person this is a small difference. For someone who is looking at a red build at night it is a big one.</p>
<p>Then the file is read line by line, so it may be as large as it likes. The pattern <code>/ 5\\d\\d /</code> looks for a three digit number with a 5 in front and a space on both sides. At the end there is either a sentence in colour for people or JSON for machines, and the exit code is set.</p>
<h3>Tests that use the tool as a stranger would</h3>
<p>The tests do not import any function. They start the real program, just as the build server will do it, and look at two things only: what was printed and which code came back. Four cases are enough: called wrongly, everything fine, too many errors, limit raised.</p>
<p>The third test is worth a second look. The program prints its sentence in red, yet the comparison is with plain text. That works because <code>styleText</code> notices that no person is sitting at a screen but another program is listening, and then it leaves out the colours.</p>
<p class="key">A good command line tool speaks to people in words and to machines in exit codes. 0 is good, 1 is found bad, 2 is used wrongly.</p>
<h3>A second example: the tide tables of Marstal</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Birgit and Søren look after a small harbour near Marstal in Denmark. A measuring post in the water writes the water level into a file every second. In the course of a year that makes 31,536,000 lines, about 900 megabytes. In January the harbour board would like to know how often the water stood more than one metre above normal, and for how long.</p>
<p>Søren&rsquo;s first program reads the file with <code>readFile</code> and splits it into lines. On his computer it swallows several gigabytes of memory, and then it dies. He buys more memory. It gets a little further and dies as well.</p>
<p>Birgit rebuilds it as a chain of buckets. One station reads. One turns each line into a number. One remembers only whether the water is high at the moment and since when, and passes on something only when a flood ends. The last one writes these floods into a SQLite file. The memory used stays below 100 megabytes from the first line to the last. After a little more than a minute there are 14 floods in the table.</p>
<p>Then they turn it into a tool: <code>floods --limit 100 year.log</code>. If there was a flood, it leaves with 1, otherwise with 0. Now it can run every night on the file of the day, and the computer sends Søren a message only if the code is 1.</p>
<p>One night in February it reports the code 2. Nobody had thought of that. The measuring post had been taken in for cleaning, and there was no file. In the old version this would have appeared as &ldquo;no flood&rdquo;. Now they know the difference between &ldquo;nothing happened&rdquo; and &ldquo;nobody looked&rdquo;.</p>
<h3>A wrong belief: Node.js is only for web servers</h3>
<p>Many meet Node.js as the thing that answers requests, as in {{ch:js-http-node}}. But the greater part of the tools you use every day in development are programs like the one above: the test runner, the formatter, the bundler. They read files, start other programs, report by events and finish with a code. With the pieces from this chapter you can build your own.</p>
<h3>What you should take with you</h3>
<p>The bell does not know its listeners, but somebody must listen for errors. Large data travels in buckets, and whoever is at the front must hear the shout from the back. Characters are not bytes. A fingerprint shows changes, a seal shows the sender. A small database fits in a drawer. Ask a program politely to finish, and teach your own to understand the request. And give each tool three clear answers: good, bad, used wrongly.</p>
<p>Something for today: write a tool that gets a text file and prints the number of lines, words and characters. Let it read line by line, give it a switch <code>--json</code>, and let it leave with 2 if the file is missing. Then write a test that starts it as the build server would.</p>
''', qa=True, qa_why='Small CLI tools glue test pipelines together, and they need tests of their own exit codes and output.',
        kw=['CLI', 'command line tool', 'parseArgs', 'util.parseArgs', 'bin', 'shebang', 'styleText', 'NO_COLOR', 'spawnSync', 'exit code', 'readline', 'CI gate']),
]

INFO = {'title': 'Node.js under the surface', 'panels': [
    panel([['e', '📣'], ['t', 'emitter.on("fail", …)', {'b': 1, 'size': 11}]], 'Events', 'Most of Node is event driven.', 'Always listen for "error".'),
    panel([['e', '🌊'], ['t', 'pipeline(read, transform, write)', {'b': 1, 'size': 10}]], 'Streams', 'Chunks, not whole files.', 'pipeline handles backpressure.'),
    panel([['e', '🔐'], ['t', 'createHmac("sha256", secret)', {'b': 1, 'size': 10}]], 'Crypto', 'Hashes and signatures.', 'Compare in constant time.'),
    panel([['e', '💻'], ['t', 'process.exitCode = 1', {'b': 1, 'size': 11}]], 'Tools', 'Flags in, exit code out.', 'Test them like CI uses them.')],
    'remember': 'Listen for errors, stream big data through pipeline, use prepared statements, and give every tool a clear exit code.'}

REAL = [
    ['📜', 'A load test team', 'Analysed a 12 GB access log with a Transform stream on a laptop with 8 GB of memory. Reading it as one string had crashed every time.'],
    ['🔔', 'A payments webhook', 'Failed signature checks in tests because the body was parsed and re-serialised before hashing. Hashing the raw bytes fixed it.'],
    ['🚦', 'A release pipeline', 'Uses a small log check CLI as a gate: more than five 5xx errors after a canary deploy and the job exits with 1 and rolls back.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter goes deep into Node: events, streams and backpressure, buffers and crypto, the built in SQLite database, processes and signals, and command line tools.',
        'यह अध्याय Node में गहराई से जाता है: events, streams और backpressure, buffers और crypto, SQLite, processes, signals और command line tools।',
        'ಈ ಅಧ್ಯಾಯ Node ಆಳವಾಗಿ: events, streams, backpressure, buffers, crypto, SQLite, processes ಮತ್ತು CLI tools.',
        'ଏହି ଅଧ୍ୟାୟ Node ଗଭୀରରେ: events, streams, backpressure, buffers, crypto, SQLite, processes ଓ CLI tools।',
        'يتعمق هذا الفصل في Node: الأحداث والتدفقات والضغط العكسي والمخازن والتشفير وقاعدة SQLite المدمجة والعمليات والإشارات وأدوات سطر الأوامر.',
        'Dieses Kapitel geht tief in Node: Events, Streams, Backpressure, Buffer, Crypto, SQLite, Prozesse, Signale und Kommandozeilen-Tools.'),
    say('events', 'Events', 'EventEmitter calls listeners in order when an event is emitted. events once gives a promise, and an error event with no listener throws.',
        'EventEmitter event होने पर listeners को क्रम से call करता है। events once promise देता है, और बिना listener का error event throw करता है।',
        'EventEmitter listeners ಅನ್ನು ಕ್ರಮವಾಗಿ call ಮಾಡುತ್ತದೆ. Listener ಇಲ್ಲದ error event throw ಮಾಡುತ್ತದೆ.',
        'EventEmitter listeners କୁ କ୍ରମରେ call କରେ। Listener ନଥିବା error event throw କରେ।',
        'يستدعي EventEmitter المستمعين بالترتيب عند إطلاق الحدث، ويعطي events.once وعدًا، ويرمي حدث الخطأ بلا مستمع استثناء.',
        'EventEmitter ruft Listener der Reihe nach auf. events.once liefert ein Promise, ein error-Event ohne Listener wirft.'),
    say('streams', 'Streams', 'Streams move data in chunks. pipeline connects them, passes errors on and handles backpressure, so a slow writer is never flooded.',
        'Streams data को टुकड़ों में भेजते हैं। pipeline उन्हें जोड़ता है, errors आगे भेजता है और backpressure संभालता है।',
        'Streams data ತುಂಡುಗಳಲ್ಲಿ ಸಾಗಿಸುತ್ತವೆ. pipeline ಜೋಡಿಸಿ backpressure ನಿಭಾಯಿಸುತ್ತದೆ.',
        'Streams data ଖଣ୍ଡରେ ପଠାନ୍ତି। pipeline ଯୋଡ଼େ ଓ backpressure ସମ୍ଭାଳେ।',
        'تنقل التدفقات البيانات على دفعات، ويربطها pipeline وينقل الأخطاء ويعالج الضغط العكسي.',
        'Streams bewegen Daten in Stücken. pipeline verbindet sie, reicht Fehler weiter und regelt den Rückstau.'),
    say('buffers', 'Buffers and crypto', 'A Buffer holds bytes, and text needs an encoding to become bytes. Use HMAC with timing safe equal to check webhook signatures.',
        'Buffer bytes रखता है, और text को bytes बनने के लिए encoding चाहिए। Webhook signatures के लिए HMAC और timing safe equal इस्तेमाल करें।',
        'Buffer bytes ಹಿಡಿಯುತ್ತದೆ, text ಗೆ encoding ಬೇಕು. Webhook ಗೆ HMAC ಬಳಸಿ.',
        'Buffer bytes ରଖେ, text ପାଇଁ encoding ଦରକାର। Webhook ପାଇଁ HMAC ବ୍ୟବହାର କରନ୍ତୁ।',
        'يحفظ Buffer البايتات ويحتاج النص إلى ترميز ليصبح بايتات. استخدم HMAC مع المقارنة الآمنة زمنيًا لفحص توقيعات الويب هوك.',
        'Ein Buffer hält Bytes, Text braucht eine Kodierung. Prüfe Webhook-Signaturen mit HMAC und zeitsicherem Vergleich.'),
    say('sqlite', 'SQLite', 'Node includes a SQLite database with no server. Use prepared statements with placeholders for safe test data and queries.',
        'Node में बिना server वाला SQLite database है। सुरक्षित test data के लिए placeholders वाले prepared statements इस्तेमाल करें।',
        'Node ನಲ್ಲಿ server ಇಲ್ಲದ SQLite ಇದೆ. Placeholders ಇರುವ prepared statements ಬಳಸಿ.',
        'Node ରେ server ବିନା SQLite ଅଛି। Placeholders ଥିବା prepared statements ବ୍ୟବହାର କରନ୍ତୁ।',
        'يتضمن Node قاعدة SQLite بلا خادم. استخدم عبارات معدة بعناصر نائبة لبيانات اختبار واستعلامات آمنة.',
        'Node enthält eine SQLite-Datenbank ohne Server. Nutze vorbereitete Anweisungen mit Platzhaltern.'),
    say('process', 'Processes', 'spawn streams the output of another program. Catch SIGTERM to clean up, and use exit codes: zero for success, one for failure.',
        'spawn दूसरे program का output stream करता है। साफ करने के लिए SIGTERM पकड़ें, और exit codes: शून्य सफलता, एक विफलता।',
        'spawn ಮತ್ತೊಂದು program output stream ಮಾಡುತ್ತದೆ. SIGTERM ಹಿಡಿದು clean up ಮಾಡಿ.',
        'spawn ଅନ୍ୟ program output stream କରେ। SIGTERM ଧରି clean up କରନ୍ତୁ।',
        'تبث spawn مخرجات برنامج آخر. التقط SIGTERM للتنظيف، واستخدم رموز الخروج: صفر للنجاح وواحد للفشل.',
        'spawn streamt die Ausgabe eines Programms. Fange SIGTERM zum Aufräumen ab, Exit-Code null heißt Erfolg.'),
    say('cli', 'A CLI tool', 'parseArgs reads the flags, readline reads the file, and the exit code tells CI the result. Test the tool by running it with spawnSync.',
        'parseArgs flags पढ़ता है, readline file पढ़ता है, और exit code CI को नतीजा बताता है। spawnSync से tool test करें।',
        'parseArgs flags, readline file ಓದುತ್ತವೆ, exit code CI ಗೆ ಫಲಿತಾಂಶ. spawnSync ನಿಂದ test ಮಾಡಿ.',
        'parseArgs flags, readline file ପଢ଼େ, exit code CI କୁ ଫଳାଫଳ। spawnSync ରେ test କରନ୍ତୁ।',
        'يقرأ parseArgs الخيارات ويقرأ readline الملف، ويخبر رمز الخروج نظام CI بالنتيجة. اختبر الأداة بتشغيلها عبر spawnSync.',
        'parseArgs liest Flags, readline die Datei, der Exit-Code meldet das Ergebnis. Teste das Tool mit spawnSync.'),
    say('practice', 'Hands-on', 'Practise a typed event bus, a line splitter for chunks, an HMAC style checksum check, and parsing command line flags.',
        'Event bus, chunks के लिए line splitter, checksum check और command line flags parse करने का अभ्यास करें।',
        'Event bus, line splitter, checksum check ಮತ್ತು command line flags ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Event bus, line splitter, checksum check ଓ command line flags ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على ناقل أحداث ومقسم أسطر للدفعات وفحص مجموع تحقق وتحليل خيارات سطر الأوامر.',
        'Übe einen Event-Bus, einen Zeilenteiler für Chunks, eine Prüfsummenkontrolle und Kommandozeilen-Flags.'),
]

QUIZ = [
    quiz('e', 'What does emitter.once("end", fn) do?', ['Calls fn for the first "end" event only', 'Calls fn for every event', 'Emits "end" once', 'Removes all listeners'], 0, 'One time.', 'The listener is removed after the first call.'),
    quiz('e', 'Why use streams for a 5 GB file?', ['So it never has to fit in memory at once', 'Streams are always faster', 'Files cannot be read otherwise', 'To compress it'], 0, 'Chunks.', 'Each chunk is processed and then released.'),
    quiz('e', 'Which exit code tells CI that a check failed?', ['1', '0', '200', '-1'], 0, 'Non zero means failure.', '0 means success. 2 often means the tool was used wrongly.'),
    quiz('m', 'What happens when an EventEmitter emits "error" with no listener?', ['It throws, which can crash the process', 'Nothing', 'It logs a warning', 'It retries'], 0, 'Special event.', 'Always add an error listener or use pipeline.'),
    quiz('m', 'write() on a stream returns false. What should you do?', ['Wait for the "drain" event before writing more', 'Write faster', 'Close the stream', 'Ignore it'], 0, 'Backpressure.', 'The internal buffer is full.'),
    quiz('m', 'How many bytes does "₹" take in UTF-8?', ['3', '1', '2', '4'], 0, 'Outside the first 2048 code points.', 'Buffer.byteLength("₹") is 3.'),
    quiz('m', 'Why use ? placeholders in SQL statements?', ['Values are passed separately, which prevents SQL injection and quoting bugs', 'It is faster to type', 'SQLite needs them', 'To hide the query'], 0, 'Parameters.', "O'Brien works without any escaping."),
    quiz('h', 'Why compare HMAC signatures with timingSafeEqual instead of ===?', ['=== can stop at the first different byte, which leaks timing information', '=== does not work on buffers', 'It is shorter', 'It hashes again'], 0, 'Timing attacks.', 'Constant time comparison takes the same time whatever the bytes are.'),
    quiz('h', 'What does pipeline give you over chaining .pipe()?', ['Error handling and clean up of every stream, as a promise', 'Faster code', 'Compression', 'Nothing'], 0, 'Errors and closing.', '.pipe() does not forward errors, so failures could leak open files.'),
    quiz('h', 'Which signal does CI usually send to stop a job?', ['SIGTERM', 'SIGKILL first', 'SIGHUP', 'SIGSTOP'], 0, 'Polite stop.', 'SIGKILL follows only if the process does not exit in time.'),
    quiz('x', 'Why set process.exitCode = 1 instead of calling process.exit(1)?', ['Pending output and async work can still finish', 'exit() is not allowed', 'It changes the code later', 'It is required by npm'], 0, 'Clean exit.', 'process.exit() stops at once and can cut off logs.'),
    quiz('x', 'A webhook test parses the JSON body and re-serialises it before computing the HMAC. Why do valid signatures fail?', ['The bytes differ, for example spacing or key order, so the hash differs', 'HMAC cannot hash JSON', 'The secret changed', 'JSON is binary'], 0, 'Hash the raw bytes.', 'Always sign and verify the exact bytes that were sent.'),
]

CALC = [
    calc('e', 'In the streams example, every line number divisible by 97 is a 500. How many 5xx lines are in 50,000 lines?', '515', 'Whole multiples.', ['<span class="eq">⌊50000 ÷ 97⌋ = 515</span>']),
    calc('e', 'Buffer.byteLength("Héllo") where é is 2 bytes. How many bytes?', '6', '5 characters, one of them 2 bytes.', ['<span class="eq">4 × 1 + 1 × 2 = 6</span>']),
    calc('m', 'A stream with highWaterMark 16 KB reads a 1 MB file. About how many chunks is that?', '64', '1 MB is 1024 KB.', ['<span class="eq">1024 ÷ 16 = 64</span>']),
    calc('m', 'A SHA-256 hash in hex has how many characters?', '64', '256 bits, 4 bits per hex digit.', ['<span class="eq">256 ÷ 4 = 64</span>']),
    calc('m', 'Users 2 and 3 have paid orders of 450 and 980. What is the sum of paid totals in the report?', '1430', 'Only status paid.', ['<span class="eq">450 + 980 = 1430</span>']),
    calc('h', 'base64 turns every 3 bytes into 4 characters. How long is the base64 of 9 bytes?', '12', 'Groups of 3.', ['<span class="eq">9 ÷ 3 × 4 = 12</span>']),
    calc('h', 'A log check allows at most 5 errors. A canary run has 3 errors in 2,000 lines. What exit code does the tool return?', '0', 'Within the limit.', ['3 is not more than 5, so the check passes.']),
    calc('x', 'A child test runner prints one line every 10 ms and is sent SIGTERM after its 3rd line. About how many ms did it run?', '30', 'Three intervals.', ['<span class="eq">3 × 10 = 30</span>']),
]

EX = [
    ex('bus', 'e', 'A tiny event bus', '<p>Write <code>createBus()</code> that returns <code>{ on, emit }</code>. <code>on(name, fn)</code> registers a listener and returns a function that removes it. <code>emit(name, ...args)</code> calls every listener for that name in order.</p>',
       'function createBus() {\n  \n}\n',
       [('(() => { const bus = createBus(); const log = []; const off = bus.on("pass", n => log.push("a" + n)); bus.on("pass", n => log.push("b" + n)); bus.emit("pass", 1); off(); bus.emit("pass", 2); bus.emit("other"); return log; })()', ['a1', 'b1', 'b2'])],
       'function createBus() {\n  const map = new Map();\n  return {\n    on(name, fn) {\n      if (!map.has(name)) map.set(name, new Set());\n      map.get(name).add(fn);\n      return () => map.get(name).delete(fn);\n    },\n    emit(name, ...args) {\n      for (const fn of map.get(name) ?? []) fn(...args);\n    },\n  };\n}', hint='A Map from event name to a Set of listeners.', why='Returning an unsubscribe function avoids the listener leaks from {{ch:js-expert}}.'),
    ex('splitter', 'm', 'Split chunks into lines', '<p>Streams deliver text in chunks that can cut a line in half. Write <code>lineSplitter()</code> that returns <code>{ push(chunk), end() }</code>. <code>push</code> returns the complete lines found so far, and <code>end</code> returns what is left as a final line, or an empty array.</p>',
       'function lineSplitter() {\n  \n}\n',
       [('(() => { const s = lineSplitter(); return [s.push("GET /a 200\\nGET /b"), s.push(" 500\\nPOST"), s.push(" /c 201\\n"), s.end()]; })()', [['GET /a 200'], ['GET /b 500'], ['POST /c 201'], []]),
        ('(() => { const s = lineSplitter(); return [s.push("a"), s.end()]; })()', [[], ['a']])],
       'function lineSplitter() {\n  let rest = "";\n  return {\n    push(chunk) {\n      const parts = (rest + chunk).split("\\n");\n      rest = parts.pop();\n      return parts;\n    },\n    end() {\n      return rest ? [rest] : [];\n    },\n  };\n}', hint='Keep the last, unfinished piece between calls.', why='This is what readline does inside. Forgetting the leftover piece loses or breaks lines at chunk edges.'),
    ex('checksum', 'h', 'Verify a checksum', '<p>Write <code>checksum(text)</code> that returns the sum of the UTF-8 byte values of the text modulo 256, and <code>verify(text, sum)</code> that returns true only when they match. Use <code>new TextEncoder().encode(text)</code> for the bytes.</p>',
       'function checksum(text) {\n  \n}\nfunction verify(text, sum) {\n  \n}\n',
       [('checksum("A")', 65), ('checksum("₹")', (0xE2 + 0x82 + 0xB9) % 256), ('verify("order.paid", checksum("order.paid"))', True), ('verify("order.refunded", checksum("order.paid"))', False)],
       'function checksum(text) {\n  return new TextEncoder().encode(text).reduce((s, b) => (s + b) % 256, 0);\n}\nfunction verify(text, sum) {\n  return checksum(text) === sum;\n}', hint='Encode to bytes, then reduce with addition modulo 256.', why='Real systems use SHA-256 or HMAC, but the idea is the same: compute over the exact bytes, then compare.'),
    ex('flags', 'x', 'Parse command line flags', '<p>Write <code>parseFlags(argv)</code> for arguments such as <code>["--json", "--max-errors", "3", "app.log", "--env=staging"]</code>. Return <code>{ flags, files }</code>. <code>--name=value</code> and <code>--name value</code> set a string, a <code>--name</code> followed by another flag or by nothing is <code>true</code>, and everything else is a file.</p>',
       'function parseFlags(argv) {\n  \n}\n',
       [('parseFlags(["--json", "--max-errors", "3", "app.log", "--env=staging"])', {'flags': {'json': True, 'max-errors': '3', 'env': 'staging'}, 'files': ['app.log']}),
        ('parseFlags(["a.log", "b.log", "--verbose"])', {'flags': {'verbose': True}, 'files': ['a.log', 'b.log']}), ('parseFlags([])', {'flags': {}, 'files': []})],
       'function parseFlags(argv) {\n  const flags = {}, files = [];\n  for (let i = 0; i < argv.length; i++) {\n    const a = argv[i];\n    if (!a.startsWith("--")) { files.push(a); continue; }\n    const [name, value] = a.slice(2).split("=");\n    if (value !== undefined) flags[name] = value;\n    else if (i + 1 < argv.length && !argv[i + 1].startsWith("--") && !/\\.\\w+$/.test(argv[i + 1])) flags[name] = argv[++i];\n    else flags[name] = true;\n  }\n  return { flags, files };\n}',
       hint='Loop with an index so you can take the next argument as a value. Here a word that looks like a file name, such as app.log, is a file, not a value.', why='In real tools, declare which flags take values, as util.parseArgs does, instead of guessing.'),
]

T = {
    'slug': 'js-node-deep', 'title': 'Node.js in depth', 'short': 'Node.js in depth', 'emoji': '🟩', 'module': MODULE, 'minutes': 19,
    'lead': 'The parts of Node.js that power real tools: EventEmitter and async event iteration, streams, pipeline and backpressure for huge files, buffers, encodings, hashes and webhook signatures, the built in SQLite database, child processes and signals, and a tested command line tool for CI.',
    'desc': 'Node.js in depth: EventEmitter, events.once, streams, Transform, pipeline, backpressure, readline, Buffer, UTF-8, crypto, HMAC, timingSafeEqual, node:sqlite, spawn, signals, graceful shutdown, exit codes, util.parseArgs and testing a CLI.',
    'summary': 'EventEmitter with once, error events and async iteration, generating and filtering a big file with streams, backpressure and drain, buffers, encodings, SHA-256 and HMAC webhook signatures, the built in SQLite database with prepared statements, spawn with streaming output and SIGTERM clean up, and a log check CLI tested with spawnSync.',
    'keywords': ['Node.js', 'EventEmitter', 'streams', 'pipeline', 'backpressure', 'Buffer', 'crypto', 'HMAC', 'webhook', 'node:sqlite', 'SQLite', 'spawn', 'SIGTERM', 'exit code', 'parseArgs', 'CLI', 'interview'],
    'qa_intro': 'Test tools are Node.js programs. Streams read huge logs, crypto checks webhooks, SQLite holds test data, and exit codes make your tools work in CI.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
