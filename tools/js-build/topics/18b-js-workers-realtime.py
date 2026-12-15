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
<p>A JavaScript program runs your code on one main thread. While it is busy, nothing else happens: clicks wait, animations freeze, and a server stops answering every other user. Waiting for the network is fine, because <code>await</code> hands the thread back. Heavy <b>calculation</b> is the problem. {{Ch:js-expert}} showed the first worker. This chapter goes further: pools of workers, sharing memory safely, and connections that stay open for live updates.</p>
<p>Starting a worker costs time and memory, so a busy server keeps a fixed <b>pool</b> of them and feeds jobs through a queue, the way a bank keeps a few counters open and customers take a token.</p>
[[pool]]
<p>Libraries such as Piscina do exactly this for Node.js servers. In the browser the same idea keeps a photo editor or a spreadsheet smooth while it calculates.</p>
''', qa=True, qa_why='Test runners use worker pools, and tests that share files, ports or globals break when workers run in parallel.',
        kw=['main thread', 'CPU bound', 'worker_threads', 'worker pool', 'task queue', 'Piscina', 'availableParallelism', 'blocking the event loop']),
    part('transfer', '📦', 'Copy, transfer or share', '''
<p>Messages between threads are <b>copied</b> with the structured clone algorithm, the same one <code>structuredClone()</code> uses. Copying 8 MB takes time and doubles the memory. A <b>transfer</b> moves the bytes instead: the sender's buffer becomes empty (detached) and the receiver owns it, like handing over a parcel rather than photocopying it.</p>
[[transfer]]
<div class="tw"><table class="jt"><tr><th>Way</th><th>Cost</th><th>After sending</th><th>Use for</th></tr>
<tr><td>Copy (default)</td><td>time and memory grow with size</td><td>both sides have their own copy</td><td>small objects</td></tr>
<tr><td>Transfer</td><td>almost free</td><td>the sender loses it</td><td>images, audio, big files</td></tr>
<tr><td>SharedArrayBuffer</td><td>free</td><td>both sides see the same bytes</td><td>counters, ring buffers, WebAssembly threads</td></tr></table></div>
''', kw=['structured clone', 'structuredClone', 'postMessage', 'transferable', 'transfer list', 'detached ArrayBuffer', 'MessageChannel', 'MessagePort', 'copy cost']),
    part('atomics', '⚛️', 'Shared memory and Atomics', '''
<p>A <b>SharedArrayBuffer</b> is memory that several threads see at the same time. That is fast, and also dangerous. <code>counter[0]++</code> looks like one step but is three: read the value, add one, write it back. Two threads can both read 41 and both write 42, and one update is lost. This is called a <b>race condition</b>.</p>
<div class="viz" data-viz="jsrace"></div>
[[atomics]]
<p><b>Atomics</b> make each step indivisible, so no other thread can cut in. <code>Atomics.wait</code> and <code>Atomics.notify</code> also let threads sleep until another one signals, which is how locks and queues are built. In browsers, SharedArrayBuffer is only allowed on <b>cross origin isolated</b> pages, served with the headers <code>Cross-Origin-Opener-Policy: same-origin</code> and <code>Cross-Origin-Embedder-Policy: require-corp</code>. This rule arrived after the Spectre attacks of 2018 showed that precise shared timers can leak memory between sites.</p>
''', kw=['SharedArrayBuffer', 'Atomics', 'Atomics.add', 'Atomics.wait', 'Atomics.notify', 'race condition', 'lost update', 'Int32Array', 'cross origin isolation', 'COOP', 'COEP', 'Spectre']),
    part('channels', '📻', 'Talking between tabs and frames', '''
<p>Not every message needs a thread. A <b>MessageChannel</b> is a private pipe with two ends, used between a page and an iframe or a worker. A <b>BroadcastChannel</b> lets every tab and worker of the same site hear each other, so adding an item in one tab, or logging out, updates all the others at once.</p>
[[broadcast]]
<div class="qa-box">Multi tab bugs are common and rarely tested: log out in one tab and check the other tab stops showing private data, add to the cart in two tabs and check the count, and change the language in one tab.</div>
''', qa=['Playwright'], qa_why='Playwright can open several pages in one context, which is how multi tab behaviour is tested.',
        kw=['MessageChannel', 'BroadcastChannel', 'tabs in sync', 'cross tab logout', 'iframe messaging', 'postMessage targetOrigin']),
    part('rooms', '💬', 'WebSockets in production: rooms and heartbeats', '''
<p>{{Ch:js-http-node}} opened a first WebSocket. Real chat and live score servers add two things. <b>Rooms</b> send a message only to the people who joined that match or that group. <b>Heartbeats</b> find dead connections: a phone that walked into a lift never says goodbye, so the server sends a ping every 30 seconds and closes sockets that did not answer the last one.</p>
[[rooms]]
<p>Load balancers and mobile networks often cut connections that are silent for a minute or two, which is another reason heartbeats exist.</p>
''', qa=True, qa_why='Live features need tests for rooms, dropped clients and messages that go to the wrong people.',
        kw=['WebSocket server', 'ws library', 'rooms', 'channels', 'broadcast to room', 'heartbeat', 'ping pong', 'dead connections', 'idle timeout']),
    part('reconnect', '🔁', 'Reconnecting without a stampede', '''
<p>Connections will drop. When a server restarts, every client tries to reconnect. If all of them retry every second, the fresh server is flattened again, a <b>thundering herd</b>. The fix is <b>exponential backoff</b> (wait 0.5 s, then 1 s, 2 s, 4 s, up to a ceiling) with <b>jitter</b>, a random part, so the retries spread out.</p>
<div class="viz" data-viz="jsbackoff"></div>
[[backoff]]
<p>Server-Sent Events have reconnecting built in. Each event carries an <code>id</code>, and on reconnect the browser sends the last one in a <code>Last-Event-ID</code> header, so the server sends only what was missed.</p>
[[resume]]
''', kw=['reconnect', 'exponential backoff', 'jitter', 'full jitter', 'thundering herd', 'retry ceiling', 'Server-Sent Events', 'Last-Event-ID', 'retry field', 'EventSource']),
    part('scenario', '🎬', 'Real world scenario: live scores for a final', '''
<div class="scenario"><b>The situation</b>A sports app shows ball by ball scores of a cricket final to millions of fans. Scores flow one way, from the scorer to the fans, and every phone must catch up after a tunnel.</div>
<p>One way updates suit Server-Sent Events: plain HTTP, automatic reconnects and resume by id. The team keeps WebSockets for the chat beside the score. Many servers sit behind a load balancer, and a pub/sub channel makes sure a score update reaches fans on every server.</p>
[[scale]]
<div class="tw"><table class="jt"><tr><th>Need</th><th>Choice</th></tr>
<tr><td>Score updates, one way</td><td>SSE with event ids</td></tr>
<tr><td>Chat, both ways</td><td>WebSocket with rooms and heartbeats</td></tr>
<tr><td>Many servers</td><td>pub/sub (Redis, NATS or Kafka) behind the sockets</td></tr>
<tr><td>Server restarts</td><td>backoff with jitter on every client</td></tr>
<tr><td>Heavy stats on the server</td><td>a worker pool, so the event loop stays free</td></tr></table></div>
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
