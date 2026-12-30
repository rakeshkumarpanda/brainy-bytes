# Chapter: workers, shared memory and real-time connections in depth. A worker pool, transferring instead of copying,
# SharedArrayBuffer with Atomics and the race it prevents, MessageChannel and BroadcastChannel, WebSocket rooms with
# heartbeats, reconnecting with backoff and jitter, Server-Sent Events that resume, and scaling a live score service.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional programming, metaprogramming and Node.js internals.')

CODES = {
    'pool': run('''
import { Worker } from "node:worker_threads";
import os from "node:os";

// The work each thread does: hash a password many times (slow on purpose, like bcrypt)
const job = `
  const { parentPort } = require("node:worker_threads");
  const { createHash } = require("node:crypto");
  parentPort.on("message", ({ id, text }) => {
    let h = text;
    for (let i = 0; i < 20000; i++) h = createHash("sha256").update(h).digest("hex");
    parentPort.postMessage({ id, hash: h.slice(0, 12) });
  });
`;

class Pool {
  constructor(size) {
    this.idle = Array.from({ length: size }, () => new Worker(job, { eval: true }));
    this.all = [...this.idle];
    this.queue = [];
  }
  run(task) {
    return new Promise(resolve => { this.queue.push({ task, resolve }); this.next(); });
  }
  next() {
    if (!this.queue.length || !this.idle.length) return;      // wait for a free worker
    const worker = this.idle.pop(), { task, resolve } = this.queue.shift();
    worker.once("message", result => { this.idle.push(worker); resolve(result); this.next(); });
    worker.postMessage(task);
  }
  close() { return Promise.all(this.all.map(w => w.terminate())); }
}

const pool = new Pool(Math.min(4, os.availableParallelism()));
const users = ["asha", "ravi", "meera", "john", "fatima", "li"];
const results = await Promise.all(users.map((text, id) => pool.run({ id, text })));
for (const r of results) console.log(users[r.id].padEnd(7), r.hash);
await pool.close();
console.log("6 jobs shared by", pool.all.length, "threads, results in the order asked");
''', 'A worker pool: a few threads, many jobs, a queue in between', play=False),
    'transfer': run('''
const { port1, port2 } = new MessageChannel();
const got = new Promise(r => (port2.onmessage = e => r(e.data)));

const photo = new ArrayBuffer(8 * 1024 * 1024);        // 8 MB of image bytes
console.log("before:", photo.byteLength, "bytes on this side");

port1.postMessage(photo, [photo]);                     // the second argument lists what to transfer
console.log("after: ", photo.byteLength, "bytes on this side, detached:", photo.detached);

const arrived = await got;
console.log("other side got", arrived.byteLength, "bytes, nothing was copied");
port1.close();

// A copy is the default: structuredClone shows what postMessage does without a transfer list
const copy = structuredClone({ when: new Date(0), tags: new Set(["a"]) });
console.log(copy.when instanceof Date, copy.tags.has("a"));
try { structuredClone({ run() {} }); } catch (e) { console.log("functions cannot be sent:", e.name); }
''', 'Transfer big data instead of copying it'),
    'atomics': run('''
import { Worker } from "node:worker_threads";

const job = `
  const { workerData } = require("node:worker_threads");
  const { shared, atomic } = workerData;
  const counter = new Int32Array(shared);
  for (let i = 0; i < 200000; i++) {
    if (atomic) Atomics.add(counter, 0, 1);       // one indivisible step
    else counter[0]++;                            // read, add, write: three steps another thread can cut into
  }
`;

async function count(atomic) {
  const shared = new SharedArrayBuffer(4);       // 4 bytes every thread can see
  const workers = Array.from({ length: 4 }, () => new Worker(job, { eval: true, workerData: { shared, atomic } }));
  await Promise.all(workers.map(w => new Promise(done => w.on("exit", done))));
  return new Int32Array(shared)[0];
}

console.log("expected:     800000");
const plain = await count(false);
console.log("plain ++:    ", plain, plain < 800000 ? "(updates were lost, and the number changes every run)" : "(lucky this time)");
console.log("Atomics.add: ", await count(true));
''', 'SharedArrayBuffer and Atomics: the race and the fix', play=False),
    'broadcast': run('''
// BroadcastChannel: every context with the same channel name hears each message, like tabs of one site
const tabA = new BroadcastChannel("cart");
const tabB = new BroadcastChannel("cart");
const tabC = new BroadcastChannel("cart");

const heard = [];
tabB.onmessage = e => heard.push("tab B: " + JSON.stringify(e.data));
tabC.onmessage = e => heard.push("tab C: " + JSON.stringify(e.data));

tabA.postMessage({ type: "added", item: "pen", count: 3 });    // the sender does not hear itself
await new Promise(r => setTimeout(r, 50));
console.log(heard.join("\\n"));

tabA.postMessage({ type: "logout" });
await new Promise(r => setTimeout(r, 50));
console.log(heard.at(-1));
[tabA, tabB, tabC].forEach(c => c.close());
''', 'BroadcastChannel: keep every open tab in sync'),
    'rooms': run('''
import { WebSocketServer } from "ws";

// A chat server with rooms and a heartbeat that drops dead connections
const wss = new WebSocketServer({ port: 0 });
const rooms = new Map();                                     // room name to a Set of sockets

wss.on("connection", (socket, req) => {
  const room = new URL(req.url, "http://x").searchParams.get("room");
  if (!rooms.has(room)) rooms.set(room, new Set());
  rooms.get(room).add(socket);
  socket.alive = true;
  socket.on("pong", () => (socket.alive = true));
  socket.on("message", text => { for (const s of rooms.get(room)) if (s !== socket) s.send(`[${room}] ${text}`); });
  socket.on("close", () => rooms.get(room).delete(socket));
});

const heartbeat = setInterval(() => {
  for (const s of wss.clients) {
    if (!s.alive) { s.terminate(); continue; }              // no pong since the last ping
    s.alive = false;
    s.ping();
  }
}, 30_000);

const url = room => `ws://localhost:${wss.address().port}/?room=${room}`;
const join = async (name, room) => {
  const ws = new WebSocket(url(room));                      // the browser style client built into Node.js
  ws.inbox = [];
  ws.onmessage = e => ws.inbox.push(`${name} got ${e.data}`);
  await new Promise(r => (ws.onopen = r));
  return ws;
};

const asha = await join("asha", "cricket"), ravi = await join("ravi", "cricket"), meera = await join("meera", "movies");
asha.send("Kohli is on 99!");
meera.send("Interval now");
await new Promise(r => setTimeout(r, 100));
console.log([...asha.inbox, ...ravi.inbox, ...meera.inbox].join("\\n") || "(nobody else in the room)");
console.log("rooms:", [...rooms].map(([k, v]) => `${k}=${v.size}`).join(", "));
[asha, ravi, meera].forEach(w => w.close());
clearInterval(heartbeat);
wss.close();
''', 'WebSocket rooms and a heartbeat', play=False),
    'backoff': run('''
// Reconnect delays: exponential growth, a ceiling, and random jitter so a million phones do not retry together
function delays({ base = 500, factor = 2, cap = 30_000, tries = 8, jitter = true, random = Math.random }) {
  const out = [];
  for (let n = 0; n < tries; n++) {
    const exp = Math.min(cap, base * factor ** n);
    out.push(Math.round(jitter ? random() * exp : exp));     // "full jitter": anywhere from 0 to exp
  }
  return out;
}

console.log("no jitter:  ", delays({ jitter: false }).join(", "));
let seed = 7;
const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);   // repeatable dice for this page
console.log("full jitter:", delays({ random }).join(", "));

// What a real client does with it
async function connect(open, opts) {
  const wait = delays(opts);
  for (let n = 0; ; n++) {
    try { return await open(n); }
    catch (e) {
      if (n >= wait.length) throw new Error("giving up after " + (n + 1) + " tries");
      console.log(`try ${n + 1} failed (${e.message}), waiting ${wait[n]} ms`);
      await new Promise(r => setTimeout(r, wait[n] / 100));   // divided by 100 so this page runs fast
    }
  }
}
const socket = await connect(n => n < 3 ? Promise.reject(new Error("server restarting")) : Promise.resolve("connected"), { jitter: false });
console.log(socket);
''', 'Reconnect with exponential backoff and jitter'),
    'resume': run('''
import http from "node:http";

// Every event has an id. A client that reconnects sends Last-Event-ID and gets only what it missed.
const events = ["toss: India bat", "over 1: 6 runs", "over 2: wicket!", "over 3: 11 runs", "over 4: 2 runs"];

const server = http.createServer((req, res) => {
  const last = Number(req.headers["last-event-id"] ?? -1);
  res.writeHead(200, { "Content-Type": "text/event-stream" });
  res.write("retry: 2000\\n\\n");                              // tells EventSource how long to wait before reconnecting
  const upTo = last < 0 ? 3 : events.length;                  // the first connection drops after 3 events
  for (let id = last + 1; id < upTo; id++) res.write(`id: ${id}\\ndata: ${events[id]}\\n\\n`);
  res.end();
}).listen(0);

async function read(headers = {}) {
  const res = await fetch(`http://localhost:${server.address().port}/score`, { headers });
  const text = await res.text();
  const got = text.split("\\n\\n").filter(b => b.startsWith("id:")).map(b => ({ id: b.match(/id: (\\d+)/)[1], data: b.split("data: ")[1] }));
  got.forEach(e => console.log(`  #${e.id} ${e.data}`));
  return got.at(-1).id;
}

console.log("first connection:");
const lastId = await read();
console.log(`connection dropped, reconnecting with Last-Event-ID: ${lastId}`);
await read({ "Last-Event-ID": lastId });
server.close();
''', 'Server-Sent Events that resume where they left off'),
    'scale': show('''
// Many servers behind a load balancer: a message from server A must reach fans connected to server B.
// Each server subscribes to a shared channel (Redis pub/sub here) and forwards to its own sockets.
import { createClient } from "redis";
const pub = createClient(), sub = pub.duplicate();
await Promise.all([pub.connect(), sub.connect()]);

await sub.subscribe("match:42", message => {
  for (const socket of localFans.get("match:42") ?? []) socket.send(message);
});

// When the scorer updates the score on any server:
await pub.publish("match:42", JSON.stringify({ runs: 187, wickets: 4, over: "18.2" }));
''', 'Fan out across many servers with pub/sub', note='Needs a Redis server, shown here', result='Every server receives the score once and sends it to the fans connected to it.'),
}

PARTS = [
    part('why', '🧵', 'One thread, many jobs', '''
<h3>The village with one post office counter</h3>
<p>In a village there is a post office with a single counter. Most matters take a minute. Then comes a man with a box full of 5,000 coins that need counting. The clerk begins to count. Behind him the queue grows. Nobody can buy a stamp, and nobody can fetch a parcel, although each of them would need only a moment.</p>
<p>JavaScript has one counter, the <b>main thread</b>. As long as it calculates, nothing else happens. On a page the buttons do not react and the animation stands still. On a server all the other visitors wait. Waiting for the network is harmless, because <code>await</code> gives the counter free in the meantime. What hurts is counting coins.</p>
<p>The solution is a second room with someone who does the counting. That is a <b>worker</b>, a thread of its own with its own memory. In {{ch:js-expert}} you see a first one. This chapter goes further.</p>
<p>If you hired somebody new for each box of coins and dismissed them afterwards, you would spend more time on contracts than on counting. That is why a busy server has a fixed team, a <b>pool</b>. The tasks go into a queue, and whoever is free takes the next one.</p>
[[pool]]
<p>The task is deliberately slow: 20,000 times the same calculation, as is done in a similar way with passwords. <code>Pool</code> starts a fixed number of workers and keeps two lists: who is free, and what is waiting.</p>
<p>Look at <code>next</code>. If nothing is waiting or nobody is free, it does nothing. Otherwise it takes a worker and a task out of the lists and sends the task. When the answer comes, the worker goes back on the list of those who are free, and <code>next</code> is called again. That is all there is to it. The queue empties itself.</p>
<p>There were six tasks and four workers, so two had to wait. And still the results are in the order in which they were asked for. That is because <code>Promise.all</code> keeps the order of the promises, no matter which is finished first.</p>
<p>For the number of workers there is a simple guide: about as many as the computer has cores. If you start a hundred for four cores, they only take turns and get in each other&rsquo;s way.</p>
<p class="key">Waiting does not block JavaScript, calculating does. Give heavy work to a small fixed team of workers with a queue in front.</p>
''', qa=True, qa_why='Test runners use worker pools, and tests that share files, ports or globals break when workers run in parallel.',
        kw=['main thread', 'CPU bound', 'worker_threads', 'worker pool', 'task queue', 'Piscina', 'availableParallelism', 'blocking the event loop']),
    part('transfer', '📦', 'Copy, transfer or share', '''
<h3>A photocopy, a parcel, a shared whiteboard</h3>
<p>Two colleagues sit in different rooms, and one needs a thick folder of the other&rsquo;s. There are three ways. He can copy every page. That takes time, and then there are two folders. He can hand over the folder. That takes a moment, but then his own shelf is empty. Or they hang the pages on a whiteboard in the corridor that both can see. That needs no transport at all, but if both write on it at the same time, things get confusing.</p>
<p>Between threads there are exactly these three ways. By default a message is <b>copied</b>. With a <b>transfer</b> the memory changes its owner. And with shared memory both look at the same bytes.</p>
[[transfer]]
<p>The photo has 8 MB. Before sending, there are 8,388,608 bytes on this side. The second argument of <code>postMessage</code> is the list of things that are to be handed over. Afterwards there are 0 bytes here, and <code>detached</code> says that the folder is gone. On the other side it has arrived complete, without a single byte being copied.</p>
<p>The last three lines show what copying can do and what it cannot. A date stays a date, a set stays a set. A function cannot be sent. It is made of code and of surroundings, and the surroundings stay in the old room. The answer is a <code>DataCloneError</code>.</p>
<div class="tw"><table class="jt"><tr><th>Way</th><th>Cost</th><th>After sending</th><th>Use for</th></tr>
<tr><td>Copy (default)</td><td>time and memory grow with size</td><td>both sides have their own copy</td><td>small objects</td></tr>
<tr><td>Transfer</td><td>almost free</td><td>the sender loses it</td><td>images, audio, big files</td></tr>
<tr><td>SharedArrayBuffer</td><td>free</td><td>both sides see the same bytes</td><td>counters, ring buffers, WebAssembly threads</td></tr></table></div>
<p>In practice the table boils down to a simple rule. For small things copy, and do not think about it. For big ones, pictures, sound, files, hand them over. Shared memory only if there is a reason you can name.</p>
<p class="key">Messages between threads are copied. Large buffers can be handed over instead, and then the sender no longer has them.</p>
<p>People often notice the empty buffer only when they want to use the picture again after sending it. The error message then speaks of a detached buffer. Now you know what that means.</p>
''', kw=['structured clone', 'structuredClone', 'postMessage', 'transferable', 'transfer list', 'detached ArrayBuffer', 'MessageChannel', 'MessagePort', 'copy cost']),
    part('atomics', '⚛️', 'Shared memory and Atomics', '''
<h3>Two brothers and one tally on the wall</h3>
<p>Two brothers count the sheep that come through two gates. On the wall hangs a board with a number. The rule is: look at the board, add one in your head, write down the new number. The board says 41. Both look at the same moment. Both think 42. Both write 42. Two sheep have come in, and the board has grown by one.</p>
<p>Neither of them did anything wrong. The mistake lies in the gap between looking and writing.</p>
<p><code>counter[0]++</code> looks like one step in JavaScript. For the computer there are three: read, add, write. If two threads share the same memory, a <b>SharedArrayBuffer</b>, one can come in between. This is called a <b>race condition</b>, since the result depends on who is faster.</p>
<div class="viz" data-viz="jsrace"></div>
<p>Each of the two threads here increases the counter by one. You type the order in which they get their turns as letters. Begin with &ldquo;One after the other&rdquo;: A does all three steps, then B. The counter is at 2. Then &ldquo;Interleaved&rdquo;, ABABAB: both read 0, both write 1. Now switch to <code>Atomics.add</code> and try the same order again. The step can no longer be divided, and the 2 is right, whatever you type.</p>
[[atomics]]
<p>Four threads each count to 200,000. That should make 800,000. With <code>++</code> some thousands are missing, and it is a different number each time. With <code>Atomics.add</code> it is exactly 800,000, always.</p>
<p>What is nasty about it is that the wrong version is nearly right. If you test with ten sheep instead of 200,000, you will probably get ten. Such a mistake then sleeps for months and wakes up on the day when a lot is going on.</p>
<p><b>Atomics</b> offers more besides: <code>wait</code> lets a thread sleep, and <code>notify</code> wakes it up. From these, locks and queues are built. In the browser there is a condition for shared memory. The page has to be isolated from others by two headers, <code>Cross-Origin-Opener-Policy</code> and <code>Cross-Origin-Embedder-Policy</code>, since otherwise it could be misused for spying by means of exact timing.</p>
<p class="key">Read, add and write are three steps, and another thread can come between them. Atomics makes one indivisible step out of them.</p>
<p>The best advice about shared memory is still to avoid it. If each brother has his own board and somebody adds the two up in the evening, there is nothing to fight about.</p>
''', kw=['SharedArrayBuffer', 'Atomics', 'Atomics.add', 'Atomics.wait', 'Atomics.notify', 'race condition', 'lost update', 'Int32Array', 'cross origin isolation', 'COOP', 'COEP', 'Spectre']),
    part('channels', '📻', 'Talking between tabs and frames', '''
<h3>The intercom in the block of flats</h3>
<p>A block of flats has an intercom. If the caretaker presses the button for all, everybody hears: &ldquo;The water will be turned off at ten.&rdquo; He himself does not hear it from the loudspeaker, since he has just said it. In addition there is a direct line between the caretaker&rsquo;s flat and the boiler room that nobody else hears.</p>
<p>A <code>BroadcastChannel</code> is the button for all. Every tab and every worker of the same website that has opened the same name hears each message. A <code>MessageChannel</code> is the direct line with two ends, for instance between a page and an embedded frame.</p>
[[broadcast]]
<p>Three channels with the name &ldquo;cart&rdquo; stand for three open tabs. Tab A reports that three pens have been added. B and C hear it, A does not. After that A reports the logout. The last line in the list comes from tab C.</p>
<p>This is an everyday thing. Many people have a shop open in four tabs. In one they add something, in another they look at the basket. Without the intercom the second one shows the old state, and at the checkout there is a surprise.</p>
<p>With logging out it becomes serious. Someone logs out in the library in one tab and leaves. In the second tab the account statement is still open.</p>
<div class="qa-box">Multi tab bugs are common and rarely tested: log out in one tab and check the other tab stops showing private data, add to the cart in two tabs and check the count, and change the language in one tab.</div>
<p class="key">BroadcastChannel reaches all tabs of a site at once. Use it for logout, basket and settings, and test with two open tabs.</p>
''', qa=['Playwright'], qa_why='Playwright can open several pages in one context, which is how multi tab behaviour is tested.',
        kw=['MessageChannel', 'BroadcastChannel', 'tabs in sync', 'cross tab logout', 'iframe messaging', 'postMessage targetOrigin']),
    part('rooms', '💬', 'WebSockets in production: rooms and heartbeats', '''
<h3>The interpreter&rsquo;s booths and the knock on the door</h3>
<p>At a conference there are three halls. Whoever sits in hall one hears only the speaker in hall one. The technicians have divided the headphones into groups. If everybody heard everything, nobody would understand anything.</p>
<p>In a chat it is the same. A message about the cricket match should go only to those who are following the match. A <b>room</b> is such a group: a name and a set of connections. The WebSocket itself, the open line between browser and server, you already know from {{ch:js-http-node}}.</p>
<p>The second problem is quieter. In a guest house a caretaker knocks on each door every evening. If nobody answers, and nobody answers on the next evening either, the guest has probably left without checking out, and the room can be given to someone else. Connections also disappear without a goodbye. A phone goes into a lift, a laptop is closed. From the server&rsquo;s point of view the line still looks open. That is why it sends a <b>ping</b> at regular intervals. A living client answers automatically with a <b>pong</b>. This is called a <b>heartbeat</b>.</p>
[[rooms]]
<p>When a connection comes in, the server reads the name of the room from the address and puts the socket into the right set. A message goes to everybody in the same room except the sender. When someone leaves, they are taken out of the set.</p>
<p>The heartbeat runs every 30 seconds. Look at the order. If <code>alive</code> is still false, there has been no answer since the last round, and the line is cut. Otherwise it is set to false and a ping is sent. If the pong comes, it becomes true again. So each connection has a whole round to reply.</p>
<p>In the output only Ravi hears about the 99. Asha wrote it herself, and Meera sits in another room. Her own message disappears into nothing, as she is alone there.</p>
<p>There is something else that the knocking is good for. Many devices along the way cut lines on which nothing happens for a minute or two. A small ping keeps them open.</p>
<p class="key">Rooms limit who hears a message. A heartbeat finds connections that died without saying goodbye and keeps quiet ones open.</p>
<p>What is missing in the example and must not be missing in a real server is a check at the door. Who is allowed into this room. Here anyone who knows the name gets in.</p>
''', qa=True, qa_why='Live features need tests for rooms, dropped clients and messages that go to the wrong people.',
        kw=['WebSocket server', 'ws library', 'rooms', 'channels', 'broadcast to room', 'heartbeat', 'ping pong', 'dead connections', 'idle timeout']),
    part('reconnect', '🔁', 'Reconnecting without a stampede', '''
<h3>When the baker opens again</h3>
<p>A bakery had to close for an hour. When the door opens again, forty people are standing outside and all want to go in at once. The first six get stuck in the doorframe. The baker closes the door again in fright. Everyone waits exactly one minute, and then all forty try again at the same moment.</p>
<p>This happens when a server restarts. Thousands of clients lose their connection at the same second, and all try again in the same rhythm. The fresh server falls over once more. This is known as a <b>thundering herd</b>.</p>
<p>Two things help. First, wait longer after each failed attempt: half a second, one, two, four, up to an upper limit. This is called <b>exponential backoff</b>. Second, chance. Everybody rolls a dice for how long they really wait within this time. This is called <b>jitter</b>, and it is the more important part. Without it everybody waits longer, but still in step.</p>
<div class="viz" data-viz="jsbackoff"></div>
<p>Six phones reconnect here after a restart. Start with &ldquo;No jitter&rdquo; and look at the timeline: all the points lie one above the other. Then choose &ldquo;Full jitter&rdquo;, and they spread out. &ldquo;New dice&rdquo; rolls again. You can change the first wait, the ceiling and the number of tries, and see how a low ceiling pushes everything together again.</p>
[[backoff]]
<p>The first line of output shows the waiting times without chance: 500, 1,000, 2,000 and so on, up to the ceiling of 30,000 milliseconds. The second shows the same eight attempts with dice. Each number lies somewhere between 0 and the value above it. That one of them is 0 is no mistake.</p>
<p>The function <code>connect</code> shows how it is used. Three attempts fail, each with a longer pause, and the fourth succeeds. In the example the pauses are divided by 100, so that you do not have to wait. And after a certain number it gives up and says so. A client that keeps trying in silence for ever helps nobody.</p>
<h3>Where were we</h3>
<p>Somebody who comes back into the room during a football match does not want to hear the whole match again. They ask: &ldquo;What has happened since the penalty?&rdquo;</p>
<p><b>Server-Sent Events</b>, SSE for short, have this question built in. The server sends a stream of events over an ordinary HTTP connection, and each has a number. If the connection breaks, the browser reconnects by itself and says which number it saw last, in the header <code>Last-Event-ID</code>.</p>
[[resume]]
<p>The first connection delivers events 0 to 2 and then ends. On the second visit the client says &ldquo;2&rdquo; and gets 3 and 4. Nothing twice, nothing missing. The line <code>retry: 2000</code> at the start tells the browser how long to wait before trying again.</p>
<p>The server needs something for this, though: it has to keep the events for a while. If somebody comes back after two hours and the list goes back only ten minutes, it is more honest to send the complete current state.</p>
<p class="key">Wait longer after each failure and add chance, so that not everyone comes back at once. With event numbers a client gets exactly what it missed.</p>
''', kw=['reconnect', 'exponential backoff', 'jitter', 'full jitter', 'thundering herd', 'retry ceiling', 'Server-Sent Events', 'Last-Event-ID', 'retry field', 'EventSource']),
    part('scenario', '🎬', 'Real world scenario: live scores for a final', '''
<h3>The final</h3>
<p>A final of a big tournament is played. Millions of people hold a phone in their hands and want to know the score at the same second. Some are sitting in the train and go through a tunnel. A few are chatting at the same time.</p>
<div class="scenario"><b>The situation</b>A sports app shows ball by ball scores of a cricket final to millions of fans. Scores flow one way, from the scorer to the fans, and every phone must catch up after a tunnel.</div>
<p>The team first asks in which direction the messages go. The score comes from one place and goes to everybody. No fan sends anything back. For that SSE is enough, and it brings reconnecting and event numbers with it. For the chat, where all talk to each other, a WebSocket is needed.</p>
[[scale]]
<p>Then comes a problem that you do not see with only one server. Ten servers stand behind a distributor. The person who enters the score is connected to server 3. The fans are spread over all ten. How do those on server 7 find out about it. Through a common noticeboard in the background. Every server subscribes to it. Whoever has news pins it up once, and each server tells its own fans. This is called <b>publish and subscribe</b>, pub/sub for short, and here Redis does it.</p>
<div class="tw"><table class="jt"><tr><th>Need</th><th>Choice</th></tr>
<tr><td>Score updates, one way</td><td>SSE with event ids</td></tr>
<tr><td>Chat, both ways</td><td>WebSocket with rooms and heartbeats</td></tr>
<tr><td>Many servers</td><td>pub/sub (Redis, NATS or Kafka) behind the sockets</td></tr>
<tr><td>Server restarts</td><td>backoff with jitter on every client</td></tr>
<tr><td>Heavy stats on the server</td><td>a worker pool, so the event loop stays free</td></tr></table></div>
<p>The table puts the chapter together. Each line is a need and the tool that belongs to it. Notice that no line says &ldquo;always WebSocket&rdquo;.</p>
<h3>A second example: the avalanche bulletin of Kals</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Magdalena and Lukas look after an information page about avalanches for a valley near Kals. In winter 3,000 people have it open in the morning: guides, ski schools, the bus company. The page should show immediately if a road is closed.</p>
<p>Lukas builds it with a WebSocket and is proud. In January there is a night with a metre of fresh snow. At six in the morning the server needs an update and restarts. At this moment 3,000 pages lose their connection and try again every second. The server comes up, gets 3,000 greetings at once, sends each one a map, and falls over. This goes on for twenty minutes. The road is closed at 6:10. The guides find out by telephone.</p>
<p>They rebuild it over the following week. The messages go only in one direction, so they change to SSE. Each message gets a number. The waiting time grows with each attempt and is rolled with dice. And Magdalena wants something else. If the connection has been gone for longer than a minute, a yellow bar appears on the page: &ldquo;Status from 6:04. Connection interrupted.&rdquo; A page that looks up to date and is not would be the worst thing here.</p>
<p>There was a second discovery. The map with the slopes was drawn anew on the server for each visitor, and each drawing took 40 milliseconds. During this time the server answered nobody. Now a small team of two workers draws it once after each change, and everyone gets the same picture.</p>
<p>In February there is another restart in the morning. The curve of new connections rises gently over half a minute and falls again. The telephone does not ring.</p>
<h3>A wrong belief: with more threads everything gets faster</h3>
<p>A worker helps only if there is something to calculate. If your server spends its time waiting for a database, ten workers wait ten times. And each one costs memory and start-up time. Measure first where the time goes. In most web applications it is a slow query and not a lack of threads.</p>
<p class="key">One direction is SSE, both directions is WebSocket, several servers need pub/sub, and heavy calculations go to workers. Always show how old the information is.</p>
<h3>What you should take with you</h3>
<p>There is one counter, and whoever counts coins there holds up everyone. A small team with a queue takes over the heavy work. Large things are handed over and not copied. If two write on the same board, read and write must be one step. Rooms keep conversations apart, knocking finds those who have left quietly. And after a breakdown nobody should come back in step with all the others.</p>
<p>Something for today: open the backoff animation, set the ceiling to 1000 and the tries to 8, and compare &ldquo;No jitter&rdquo; with &ldquo;Full jitter&rdquo;. Then look in a project of your own for a place that repeats a request after an error, and check whether the pause grows and whether chance is involved.</p>
''', kw=['live scores', 'SSE against WebSocket', 'pub/sub', 'Redis', 'load balancer', 'sticky sessions', 'scaling WebSockets', 'fan out']),
]

INFO = {'title': 'Busy threads and live lines', 'panels': [
    panel([['e', '🏦'], ['t', 'pool.run(job)', {'b': 1}]], 'Worker pool', 'A few counters, a token queue.', 'The main thread stays free.'),
    panel([['e', '📦'], ['t', 'postMessage(buf, [buf])', {'b': 1, 'size': 10}]], 'Transfer', 'Hand over, do not photocopy.', 'The sender loses the bytes.'),
    panel([['e', '⚛️'], ['t', 'Atomics.add(c, 0, 1)', {'b': 1, 'size': 10}]], 'Atomics', 'No lost updates.', 'One indivisible step.'),
    panel([['e', '🔁'], ['t', 'random() * min(cap, base * 2^n)', {'b': 1, 'size': 9}]], 'Backoff', 'Retry later and later.', 'Jitter spreads the herd.')],
    'remember': 'Run heavy work in a pool of workers, transfer big buffers, and use Atomics whenever threads share memory. Keep tabs in sync with BroadcastChannel. Give WebSockets rooms and heartbeats, reconnect with backoff and jitter, and let SSE resume with event ids.'}

REAL = [
    ['🏏', 'A sports app', 'Sends ball by ball scores to millions of phones with one way streams, and lets each phone resume from the last ball it saw.'],
    ['🖼️', 'A photo editor in the browser', 'Transfers each image to a pool of workers for filters, so the page never freezes while sliders move.'],
    ['💬', 'A chat service', 'Pings every connection every 30 seconds and closes the ones that do not answer, so the online list stays true.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to workers, shared memory and real time connections. We will keep the main thread free and keep live connections healthy.',
        'Workers, shared memory और real time connections में स्वागत है। हम main thread को खाली रखेंगे और live connections को ठीक रखेंगे।',
        'Workers ಮತ್ತು real time ಸಂಪರ್ಕಗಳಿಗೆ ಸ್ವಾಗತ.',
        'Workers ଏବଂ real time ସଂଯୋଗକୁ ସ୍ୱାଗତ।',
        'مرحبًا بك في العمال والذاكرة المشتركة والاتصالات الحية، سنُبقي الخيط الرئيسي حرًا والاتصالات الحية سليمة.',
        'Willkommen zu Workern, geteiltem Speicher und Echtzeitverbindungen. Wir halten den Hauptthread frei und Live-Verbindungen gesund.'),
    say('why', 'Worker pool', 'Heavy calculation blocks the main thread. A pool keeps a few workers ready and feeds them jobs from a queue.',
        'भारी calculation main thread को रोक देता है। Pool कुछ workers तैयार रखता है और queue से काम देता है।',
        'Pool ಕೆಲವು workers ಸಿದ್ಧವಾಗಿಡುತ್ತದೆ.',
        'Pool କିଛି workers ପ୍ରସ୍ତୁତ ରଖେ।',
        'الحساب الثقيل يوقف الخيط الرئيسي، ويحتفظ المجمّع بعدد قليل من العمال ويغذيهم بالمهام من طابور.',
        'Schwere Rechnungen blockieren den Hauptthread. Ein Pool hält ein paar Worker bereit und füttert sie aus einer Warteschlange.'),
    say('transfer', 'Transfer', 'Messages are copied by default. Transferring a buffer moves it for free, and the sender loses it.',
        'Messages default रूप से copy होते हैं। Buffer transfer करने से वह मुफ़्त में चला जाता है और भेजने वाले के पास नहीं रहता।',
        'Transfer ಮಾಡಿದರೆ copy ಇಲ್ಲ.',
        'Transfer କଲେ copy ନାହିଁ।',
        'تُنسخ الرسائل افتراضيًا، أما نقل المخزن المؤقت فينقله مجانًا ويفقده المرسل.',
        'Nachrichten werden standardmäßig kopiert. Ein übertragener Puffer wandert kostenlos, und der Absender verliert ihn.'),
    say('atomics', 'Atomics', 'Plus plus on shared memory is three steps, so two threads can lose an update. Atomics make each step indivisible.',
        'Shared memory पर plus plus तीन steps है, इसलिए दो threads एक update खो सकते हैं। Atomics हर step को अविभाज्य बनाते हैं।',
        'Atomics update ಕಳೆದುಹೋಗದಂತೆ ತಡೆಯುತ್ತದೆ.',
        'Atomics update ହଜିବାକୁ ଦିଏ ନାହିଁ।',
        'الزيادة على الذاكرة المشتركة ثلاث خطوات فقد يضيع تحديث بين خيطين، وتجعل Atomics كل خطوة غير قابلة للتجزئة.',
        'Plus plus auf geteiltem Speicher sind drei Schritte, so gehen Updates verloren. Atomics machen jeden Schritt unteilbar.'),
    say('channels', 'Channels', 'A broadcast channel lets every tab of a site hear each message, so logout or cart changes reach all tabs at once.',
        'Broadcast channel से site के हर tab को हर message मिलता है, इसलिए logout या cart बदलाव सभी tabs तक पहुँचते हैं।',
        'Broadcast channel ಎಲ್ಲಾ tabs ಗೆ ತಿಳಿಸುತ್ತದೆ.',
        'Broadcast channel ସବୁ tabs କୁ ଜଣାଏ।',
        'تسمح قناة البث لكل تبويبات الموقع بسماع كل رسالة، فيصل تسجيل الخروج أو تغيير السلة إلى كل التبويبات.',
        'Ein Broadcast Channel lässt jeden Tab einer Seite jede Nachricht hören, so erreichen Logout oder Warenkorb alle Tabs.'),
    say('rooms', 'Rooms and heartbeats', 'Rooms send messages only to the people who joined. Heartbeats ping every connection and close the ones that stopped answering.',
        'Rooms सिर्फ़ जुड़े लोगों को message भेजते हैं। Heartbeats हर connection को ping करते हैं और जवाब न देने वालों को बंद करते हैं।',
        'Rooms ಮತ್ತು heartbeats.',
        'Rooms ଏବଂ heartbeats।',
        'ترسل الغرف الرسائل لمن انضم فقط، وتنبّه نبضات القلب كل اتصال وتغلق الذي توقف عن الرد.',
        'Räume schicken Nachrichten nur an Mitglieder. Heartbeats pingen jede Verbindung und schließen stumme.'),
    say('reconnect', 'Reconnect', 'Retry with exponential backoff and random jitter, so clients do not all hit a restarting server at once. Server sent events resume from the last id.',
        'Exponential backoff और random jitter के साथ retry करें, ताकि सभी clients एक साथ server पर न टूटें। Server sent events आखिरी id से आगे शुरू होते हैं।',
        'Backoff ಮತ್ತು jitter ಜೊತೆ retry ಮಾಡಿ.',
        'Backoff ଓ jitter ସହ retry କରନ୍ତୁ।',
        'أعد المحاولة بتراجع أسّي وعشوائية حتى لا يضرب كل العملاء الخادم معًا، وتستأنف أحداث الخادم من آخر معرّف.',
        'Wiederhole mit exponentiellem Backoff und Zufall, damit nicht alle Clients gleichzeitig kommen. Server-Sent Events setzen bei der letzten ID fort.'),
    say('scenario', 'Scenario', 'Live scores flow one way with server sent events, chat uses WebSockets, and pub sub carries each update to every server.',
        'Live scores server sent events से एक तरफ़ जाते हैं, chat WebSockets इस्तेमाल करता है, और pub sub हर update को हर server तक ले जाता है।',
        'Score SSE, chat WebSocket.',
        'Score SSE, chat WebSocket।',
        'تتدفق النتائج الحية في اتجاه واحد عبر أحداث الخادم، وتستخدم الدردشة WebSocket، وتنقل قناة النشر كل تحديث إلى كل خادم.',
        'Live-Ergebnisse fließen per Server-Sent Events, der Chat nutzt WebSockets, und Pub/Sub bringt jedes Update zu jedem Server.'),
    say('practice', 'Hands-on', 'Practise backoff delays, a tiny job queue, splitting work into chunks and filtering events after the last id.',
        'Backoff delays, छोटी job queue, काम को हिस्सों में बाँटना और आखिरी id के बाद के events चुनना अभ्यास करें।',
        'Backoff, queue, chunks ಅಭ್ಯಾಸ.',
        'Backoff, queue, chunks ଅଭ୍ୟାସ।',
        'تدرّب على تأخيرات التراجع وطابور مهام صغير وتقسيم العمل إلى أجزاء وتصفية الأحداث بعد آخر معرّف.',
        'Übe Backoff-Wartezeiten, eine kleine Job-Queue, das Aufteilen von Arbeit und das Filtern von Ereignissen nach der letzten ID.'),
]

QUIZ = [
    quiz('e', 'Which work belongs in a worker thread?', ['Hashing thousands of passwords', 'Waiting for a fetch', 'Reading a small JSON file', 'Showing an alert'], 0, 'CPU heavy.', 'Waiting is already handled by async code.'),
    quiz('e', 'What happens to an ArrayBuffer after it is transferred?', ['The sender\'s copy becomes empty (detached)', 'Both sides keep a copy', 'It is deleted everywhere', 'It turns into a string'], 0, 'Handed over.', 'byteLength becomes 0 on the sending side.'),
    quiz('e', 'Which API lets every open tab of a site hear a logout message?', ['BroadcastChannel', 'localStorage.clear', 'setTimeout', 'fetch'], 0, 'Broadcast.', 'All contexts with the same channel name receive it.'),
    quiz('m', 'Why can <code>counter[0]++</code> lose updates on a SharedArrayBuffer?', ['It is read, add and write, and another thread can cut in between', 'Int32Array is too small', 'SharedArrayBuffer is read only', 'Workers cannot write'], 0, 'Three steps.', 'Atomics.add does it as one step.'),
    quiz('m', 'What do browsers require before a page may use SharedArrayBuffer?', ['Cross origin isolation with COOP and COEP headers', 'A service worker', 'HTTP/3', 'A manifest'], 0, 'After Spectre.', 'The page must be served with both headers.'),
    quiz('m', 'Why does a WebSocket server send pings?', ['To find connections that died without closing', 'To speed up messages', 'To compress data', 'To log users out'], 0, 'Heartbeat.', 'A client that misses a pong is closed.'),
    quiz('m', 'What does jitter add to retry delays?', ['A random part, so clients spread out', 'A fixed extra second', 'A smaller ceiling', 'Nothing useful'], 0, 'Spread the herd.', 'Without it every client retries at the same moment.'),
    quiz('h', 'Base 500 ms, factor 2, no jitter. What is the delay before the fourth retry (n = 3)?', ['4000 ms', '2000 ms', '1500 ms', '8000 ms'], 0, 'base × 2ⁿ.', '500 × 2³ = 4000.'),
    quiz('h', 'How does an EventSource catch up after reconnecting?', ['It sends the last id in the Last-Event-ID header', 'It downloads everything again', 'It asks the user', 'It cannot'], 0, 'Event ids.', 'The server sends only the events after that id.'),
    quiz('h', 'Many WebSocket servers sit behind a load balancer. How does a message reach fans on other servers?', ['Each server subscribes to a shared pub/sub channel', 'The load balancer copies sockets', 'Browsers connect to every server', 'It cannot be done'], 0, 'Fan out.', 'Redis, NATS or Kafka carry the message to every server.'),
]

CALC = [
    calc('e', 'A pool has 4 workers and each job takes 2 seconds. How many seconds do 8 jobs take?', '4', 'Two rounds of four.', ['<span class="eq">8 ÷ 4 = 2 rounds</span>', '<span class="eq">2 × 2 = 4 seconds</span>']),
    calc('e', 'With no pool and one thread, how many seconds do the same 8 jobs take?', '16', 'One after another.', ['<span class="eq">8 × 2 = 16 seconds</span>']),
    calc('m', 'Base 500 ms, factor 2, ceiling 30000 ms, no jitter. What is the delay for n = 7?', '30000', 'Check the ceiling.', ['<span class="eq">500 × 2⁷ = 64000</span>', 'The ceiling is 30000, so 30000 ms.']),
    calc('m', '4 threads each add 1 to a shared counter 200000 times with Atomics. What is the final value?', '800000', 'No lost updates.', ['<span class="eq">4 × 200000 = 800000</span>']),
    calc('m', 'A server pings every 30 seconds and closes a socket that missed one pong. What is the longest a dead socket can stay open, in seconds?', '60', 'One missed ping plus the next check.', ['A ping goes out at 0 s and no pong comes.', 'At 30 s it is marked dead only after the next check, and closed by 60 s at the latest.']),
    calc('h', 'Copying 8 MB to 4 workers sends how many MB in total? Transferring would send how many? Give the copy total.', '32', 'Four copies.', ['<span class="eq">8 × 4 = 32 MB copied</span>', 'Transfers move the same bytes, so nothing extra is copied, but each buffer can go to only one worker.']),
    calc('h', 'An SSE client saw events up to id 41 before a tunnel. The server has events 0 to 50. How many does it send on reconnect?', '9', 'After 41 up to 50.', ['<span class="eq">50 − 41 = 9 events (42 to 50)</span>']),
    calc('x', 'Full jitter picks a delay from 0 to base × 2ⁿ. With base 500 ms and n = 4, what is the average delay in ms?', '4000', 'Half of the maximum.', ['<span class="eq">500 × 2⁴ = 8000</span>', '<span class="eq">8000 ÷ 2 = 4000</span>']),
]

EX = [
    ex('delays', 'e', 'Backoff delays', '<p>Write <code>backoff(base, cap, tries)</code> returning an array of <code>tries</code> delays: <code>base × 2ⁿ</code> for n = 0, 1, 2 and so on, never more than <code>cap</code>.</p>',
       'function backoff(base, cap, tries) {\n  \n}\n',
       [('backoff(500, 30000, 5)', [500, 1000, 2000, 4000, 8000]), ('backoff(1000, 5000, 5)', [1000, 2000, 4000, 5000, 5000]), ('backoff(100, 100, 2)', [100, 100])],
       'function backoff(base, cap, tries) {\n  return Array.from({ length: tries }, (_, n) => Math.min(cap, base * 2 ** n));\n}',
       hint='<code>Math.min(cap, base * 2 ** n)</code> for each n.', why='Without the ceiling, the tenth retry would wait over four minutes.'),
    ex('queue', 'm', 'Run jobs with a limit', '<p>Write <code>async limit(tasks, n)</code>. <code>tasks</code> is an array of functions that return promises. Run at most <code>n</code> at the same time and return all results in the original order.</p>',
       'async function limit(tasks, n) {\n  \n}\n',
       [('(async () => { let now = 0, most = 0; const t = Array.from({ length: 6 }, (_, i) => async () => { now++; most = Math.max(most, now); await new Promise(r => setTimeout(r, 10)); now--; return i * 2; }); const out = await limit(t, 2); return [out, most]; })()', [[0, 2, 4, 6, 8, 10], 2]),
        ('(async () => limit([async () => "a"], 3))()', ['a'])],
       'async function limit(tasks, n) {\n  const results = new Array(tasks.length);\n  let next = 0;\n  async function lane() {\n    while (next < tasks.length) {\n      const i = next++;\n      results[i] = await tasks[i]();\n    }\n  }\n  await Promise.all(Array.from({ length: Math.min(n, tasks.length) }, lane));\n  return results;\n}',
       hint='Start n "lanes" that each keep taking the next index until none are left.', why='This is the same idea as the worker pool, used for API calls that must not flood a server.'),
    ex('chunks', 'h', 'Split work into chunks', '<p>Write <code>chunks(total, parts)</code> that splits the numbers 0 to total into <code>parts</code> ranges <code>[from, to)</code> as equal as possible, giving the extra numbers to the first ranges.</p>',
       'function chunks(total, parts) {\n  \n}\n',
       [('chunks(10, 3)', [[0, 4], [4, 7], [7, 10]]), ('chunks(8, 4)', [[0, 2], [2, 4], [4, 6], [6, 8]]), ('chunks(2, 3)', [[0, 1], [1, 2], [2, 2]])],
       'function chunks(total, parts) {\n  const size = Math.floor(total / parts), extra = total % parts;\n  const out = [];\n  let from = 0;\n  for (let i = 0; i < parts; i++) {\n    const to = from + size + (i < extra ? 1 : 0);\n    out.push([from, to]);\n    from = to;\n  }\n  return out;\n}',
       hint='Each range gets <code>Math.floor(total / parts)</code>, and the first <code>total % parts</code> ranges get one more.', why='Even chunks keep every worker busy for about the same time.'),
    ex('missed', 'x', 'Events after the last id', '<p>Write <code>missed(events, lastId)</code>. <code>events</code> is an array of <code>{ id, data }</code> with number ids in order. Return the data of every event with an id greater than <code>lastId</code>. A <code>lastId</code> of <code>null</code> means the client saw nothing yet.</p>',
       'function missed(events, lastId) {\n  \n}\n',
       [('missed([{ id: 1, data: "a" }, { id: 2, data: "b" }, { id: 3, data: "c" }], 1)', ['b', 'c']), ('missed([{ id: 5, data: "x" }], null)', ['x']), ('missed([{ id: 5, data: "x" }], 5)', [])],
       'function missed(events, lastId) {\n  return events.filter(e => lastId === null || e.id > lastId).map(e => e.data);\n}',
       hint='Filter by id, then map to data.', why='This is what an SSE server does with the Last-Event-ID header.'),
]

T = {
    'slug': 'js-workers-realtime', 'title': 'Workers, shared memory and real-time connections in depth', 'short': 'Workers and real-time', 'emoji': '⚡', 'module': MODULE, 'minutes': 25,
    'lead': 'Heavy work freezes a page or a server, and live connections drop all the time. This chapter builds a worker pool, transfers big data instead of copying it, shows the race that SharedArrayBuffer invites and how Atomics prevents it, keeps tabs in sync, then hardens real time features with WebSocket rooms, heartbeats, reconnect backoff with jitter and resumable Server-Sent Events.',
    'desc': 'Workers and real time in depth: worker pools with a queue, structured clone against transfer, SharedArrayBuffer, Atomics and race conditions, cross origin isolation, MessageChannel and BroadcastChannel, WebSocket rooms and heartbeats, exponential backoff with jitter, Server-Sent Events with Last-Event-ID, and scaling live updates with pub/sub.',
    'summary': 'Worker pools, copy against transfer against share, a real race condition fixed with Atomics, BroadcastChannel across tabs, WebSocket rooms and heartbeats, reconnect backoff with jitter, SSE that resumes by id, and a live cricket score service at scale.',
    'keywords': ['worker pool', 'worker_threads', 'transferable', 'SharedArrayBuffer', 'Atomics', 'race condition', 'BroadcastChannel', 'MessageChannel', 'WebSocket', 'heartbeat', 'exponential backoff', 'jitter', 'Server-Sent Events', 'Last-Event-ID', 'pub/sub'],
    'qa_intro': 'Testers break live features on purpose: drop the connection, restart the server, open two tabs, and check that nothing is lost, doubled or sent to the wrong room.',
    'parts': PARTS, 'codes': CODES, 'dg': {}, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
