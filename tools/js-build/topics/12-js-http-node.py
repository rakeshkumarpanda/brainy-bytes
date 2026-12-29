# Chapter 12: HTTP, fetch, URLs, auth, a Node.js and Express server, the Node.js core modules, and a mock API for tests.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('⏳', 'Async and the platform', 'js-platform', 'Promises and the event loop, the browser DOM, and HTTP from both sides: everything a UI or API test waits for.')

PORT = [(r'127\.0\.0\.1:\d+', '127.0.0.1:41234'), (r'localhost:\d+', 'localhost:41234'), (r'port \d+', 'port 41234'),
        (r'[Dd]ate: .*', 'Date: Tue, 20 Oct 2026 09:00:00 GMT'), (r"'date' => '[^']*'", "'date' => 'Mon, 20 Oct 2026 09:00:00 GMT'"), (r'"date":"[^"]*"', '"date":"Mon, 20 Oct 2026 09:00:00 GMT"')]

CODES = {
    'cors': run('''
import http from "node:http";

// An API that allows only the shop's own front end to call it from a browser
const ALLOWED = "https://shop.example";
const server = http.createServer((req, res) => {
  const origin = req.headers.origin;
  if (origin === ALLOWED) {
    res.setHeader("Access-Control-Allow-Origin", origin);
    res.setHeader("Vary", "Origin");
  }
  if (req.method === "OPTIONS") {                       // the preflight
    if (origin === ALLOWED) {
      res.setHeader("Access-Control-Allow-Methods", "GET, POST, DELETE");
      res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization");
      res.setHeader("Access-Control-Max-Age", "600");
    }
    res.writeHead(204).end();
    return;
  }
  res.writeHead(200, { "Content-Type": "application/json" }).end('{"orders":3}');
}).listen(0);
const api = `http://localhost:${server.address().port}/orders`;

// What a browser does before a DELETE with a token from another origin
async function browserCall(origin, method) {
  const pre = await fetch(api, { method: "OPTIONS", headers: { Origin: origin, "Access-Control-Request-Method": method, "Access-Control-Request-Headers": "authorization" } });
  const allowedOrigin = pre.headers.get("access-control-allow-origin");
  const allowedMethods = pre.headers.get("access-control-allow-methods") ?? "";
  const ok = allowedOrigin === origin && allowedMethods.includes(method);
  console.log(`${origin.padEnd(26)} ${method.padEnd(6)} preflight ${pre.status}, allow-origin: ${allowedOrigin ?? "(none)"} -> ${ok ? "browser sends the real request" : "browser blocks it: CORS error in the console"}`);
}
await browserCall("https://shop.example", "DELETE");
await browserCall("https://evil.example", "DELETE");
await browserCall("https://shop.example", "PUT");

// Outside a browser there is no CORS check at all: a script or a test tool gets the data
const direct = await fetch(api, { headers: { Origin: "https://evil.example" } });
console.log("Node.js fetch from any origin:", direct.status, await direct.text());
server.close();
''', 'A CORS preflight, checked the way a browser checks it', play=False),
    'realtime': run('''
import http from "node:http";
import { WebSocketServer } from "ws";     // the ws library for the server side

// 1. Server-Sent Events: one long HTTP response, the server pushes "data:" lines
const sse = http.createServer((req, res) => {
  res.writeHead(200, { "Content-Type": "text/event-stream", "Cache-Control": "no-cache" });
  let n = 0;
  const timer = setInterval(() => {
    n++;
    res.write(`event: status\\ndata: {"order":42,"step":${n}}\\n\\n`);
    if (n === 3) { clearInterval(timer); res.end(); }
  }, 20);
}).listen(0);

const res = await fetch(`http://localhost:${sse.address().port}/orders/42/events`);
console.log("SSE content type:", res.headers.get("content-type"));
let buffer = "";
for await (const chunk of res.body.pipeThrough(new TextDecoderStream())) {
  buffer += chunk;
  let end;
  while ((end = buffer.indexOf("\\n\\n")) !== -1) {
    const event = buffer.slice(0, end);
    buffer = buffer.slice(end + 2);
    const data = JSON.parse(event.split("\\n").find(l => l.startsWith("data: ")).slice(6));
    console.log("SSE  server pushed step", data.step);
  }
}
sse.close();

// 2. WebSocket: one connection, messages both ways at any time
const wss = new WebSocketServer({ port: 0 });
wss.on("connection", socket => {
  socket.on("message", msg => socket.send(`echo: ${msg}`));
  socket.send("welcome");
});
const ws = new WebSocket(`ws://localhost:${wss.address().port}`);   // the WebSocket client is built into Node.js
const got = [];
await new Promise(resolve => {
  ws.onmessage = e => { got.push(e.data); if (got.length === 1) ws.send("ping"); else { ws.close(); resolve(); } };
});
console.log("WS  ", got);
wss.close();
''', 'Server-Sent Events and a WebSocket, both for real', play=False),
    'pw-realtime': show('''
// Playwright can watch and fake real time traffic too
page.on("websocket", ws => {
  ws.on("framereceived", f => console.log("server sent", f.payload));
});

// Replace the real server with a scripted one (Playwright 1.48 and later)
await page.routeWebSocket("wss://shop.example/live", ws => {
  ws.onMessage(msg => { if (msg === "subscribe:42") ws.send(JSON.stringify({ order: 42, step: "shipped" })); });
});
await expect(page.getByText("Shipped")).toBeVisible();
''', 'Testing live updates with Playwright', note='Playwright spec, shown here'),
    'raw': run('''
import http from "node:http";
import net from "node:net";

// A tiny server, so we can see a real request and response
const server = http.createServer((req, res) => {
  const body = JSON.stringify({ id: 7, name: "Gel pen" });
  res.writeHead(201, { "Content-Type": "application/json", "Content-Length": body.length, "X-Request-Id": "abc-123" });
  res.end(body);
});
await new Promise(r => server.listen(0, "127.0.0.1", r));
const { port } = server.address();

// Send a request by hand over a raw socket and print the exact text that comes back
const socket = net.connect(port, "127.0.0.1");
socket.write(
  "POST /api/products HTTP/1.1\\r\\n" +
  `Host: 127.0.0.1:${port}\\r\\n` +
  "Content-Type: application/json\\r\\n" +
  "Content-Length: 18\\r\\n" +
  "Connection: close\\r\\n\\r\\n" +
  '{"name":"Gel pen"}'
);
let text = "";
for await (const chunk of socket) text += chunk;
console.log(text.replaceAll("\\r\\n", "\\n"));
server.close();
''', 'What a request and a response really look like', play=False, replace=PORT),
    'fetch': run('''
import http from "node:http";

// A small fake API to talk to
const products = [{ id: 1, name: "Gel pen", price: 20 }];
const server = http.createServer(async (req, res) => {
  const send = (status, body) => {
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(JSON.stringify(body));
  };
  if (req.method === "GET" && req.url === "/api/products") return send(200, products);
  if (req.method === "POST" && req.url === "/api/products") {
    let raw = "";
    for await (const chunk of req) raw += chunk;
    const item = { id: products.length + 1, ...JSON.parse(raw) };
    products.push(item);
    return send(201, item);
  }
  send(404, { error: "Not found" });
});
await new Promise(r => server.listen(0, r));
const base = `http://localhost:${server.address().port}`;

// GET and read JSON
const res = await fetch(`${base}/api/products`);
console.log(res.status, res.ok, res.headers.get("content-type"));
console.log(await res.json());

// POST with a JSON body
const created = await fetch(`${base}/api/products`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ name: "Coffee mug", price: 199 }),
});
console.log(created.status, await created.json());

// fetch does NOT reject on 404 or 500. Only network failures reject.
const missing = await fetch(`${base}/api/nothing`);
console.log(missing.status, missing.ok, await missing.json());

server.close();

// Only a missing response rejects, for example when nothing listens on the port
const gone = http.createServer();
await new Promise(r => gone.listen(0, r));
const deadUrl = `http://localhost:${gone.address().port}/`;
await new Promise(r => gone.close(r));
try {
  await fetch(deadUrl);
} catch (e) {
  console.log("rejected:", e.name, e.message, e.cause?.code);
}
''', 'fetch: GET, POST and errors', play=False, replace=PORT),
    'url': run('''
const url = new URL("https://shop.example:8443/api/products?q=gel+pen&page=2#reviews");
console.log(url.protocol, url.hostname, url.port, url.pathname);
console.log(url.searchParams.get("q"), url.searchParams.get("page"), url.hash);

const search = new URL("/api/search", "https://shop.example");
search.searchParams.set("q", "pens & pencils");
search.searchParams.append("tag", "office");
search.searchParams.append("tag", "school");
console.log(search.href);
console.log(search.searchParams.getAll("tag"));

console.log(encodeURIComponent("a/b c&d"), decodeURIComponent("a%2Fb%20c%26d"));
console.log(URL.canParse("not a url"), URL.parse("https://x.example/a")?.pathname);
''', 'Building and reading URLs'),
    'auth': run('''
import http from "node:http";

const USERS = { "asha@shop.example": { password: "s3cret", role: "customer" }, "admin@shop.example": { password: "adm1n", role: "admin" } };
const tokens = new Map();

const server = http.createServer(async (req, res) => {
  const send = (status, body) => { res.writeHead(status, { "Content-Type": "application/json" }); res.end(JSON.stringify(body)); };
  if (req.url === "/login" && req.method === "POST") {
    let raw = ""; for await (const c of req) raw += c;
    const { email, password } = JSON.parse(raw);
    if (USERS[email]?.password !== password) return send(401, { error: "Invalid credentials" });
    const token = "tok_" + tokens.size;
    tokens.set(token, { email, role: USERS[email].role });
    return send(200, { token });
  }
  const user = tokens.get(req.headers.authorization?.replace(/^Bearer /, ""));
  if (!user) return send(401, { error: "Log in first" });                 // who are you?
  if (req.url === "/admin/reports" && user.role !== "admin") return send(403, { error: "Admins only" });  // not allowed
  send(200, { ok: true, user: user.email });
});
await new Promise(r => server.listen(0, r));
const base = `http://localhost:${server.address().port}`;

async function login(email, password) {
  const res = await fetch(`${base}/login`, { method: "POST", body: JSON.stringify({ email, password }) });
  return (await res.json()).token;
}
const get = (path, token) => fetch(base + path, { headers: token ? { Authorization: `Bearer ${token}` } : {} }).then(r => r.status);

const customer = await login("asha@shop.example", "s3cret");
const admin = await login("admin@shop.example", "adm1n");
console.log("wrong password:", await fetch(`${base}/login`, { method: "POST", body: '{"email":"asha@shop.example","password":"x"}' }).then(r => r.status));
console.log("no token:      ", await get("/orders"));
console.log("customer:      ", await get("/orders", customer), await get("/admin/reports", customer));
console.log("admin:         ", await get("/orders", admin), await get("/admin/reports", admin));
server.close();
''', 'Logging in and sending a Bearer token', play=False),
    'express': run('''
import express from "express";

const app = express();
app.use(express.json());                         // parse JSON bodies

const db = new Map([[1, { id: 1, name: "Gel pen", price: 20 }]]);
let nextId = 2;

app.get("/api/products", (req, res) => {
  const max = Number(req.query.maxPrice ?? Infinity);
  res.json([...db.values()].filter(p => p.price <= max));
});
app.get("/api/products/:id", (req, res) => {
  const p = db.get(Number(req.params.id));
  p ? res.json(p) : res.status(404).json({ error: "Product not found" });
});
app.post("/api/products", (req, res) => {
  const { name, price } = req.body ?? {};
  if (!name || !(price > 0)) return res.status(400).json({ error: "name and a positive price are required" });
  const p = { id: nextId++, name, price };
  db.set(p.id, p);
  res.status(201).location(`/api/products/${p.id}`).json(p);
});
app.delete("/api/products/:id", (req, res) => {
  db.delete(Number(req.params.id)) ? res.status(204).end() : res.status(404).json({ error: "Product not found" });
});

const server = app.listen(0);
await new Promise(r => server.once("listening", r));
const base = `http://localhost:${server.address().port}/api/products`;
const call = async (method, path = "", body) => {
  const res = await fetch(base + path, { method, headers: { "Content-Type": "application/json" }, body: body && JSON.stringify(body) });
  const text = await res.text();
  console.log(method.padEnd(6), ("/api/products" + path).padEnd(28), res.status, text);
};

await call("GET");
await call("POST", "", { name: "Coffee mug", price: 199 });
await call("POST", "", { name: "Free thing", price: 0 });
await call("GET", "?maxPrice=100");
await call("GET", "/2");
await call("DELETE", "/2");
await call("GET", "/2");
server.close();
''', 'A REST API with Express', play=False),
    'node-core': run('''
import { readFile, writeFile, mkdir, readdir } from "node:fs/promises";
import path from "node:path";
import os from "node:os";

// Test data in a CSV file
await writeFile("users.csv", "email,role,active\\nasha@shop.example,admin,true\\nravi@shop.example,customer,false\\n");

const [header, ...lines] = (await readFile("users.csv", "utf8")).trim().split("\\n");
const keys = header.split(",");
const users = lines.map(l => Object.fromEntries(l.split(",").map((v, i) => [keys[i], v])));
console.log(users);

// Write a JSON report into a folder, creating it if needed
const outDir = path.join("reports", "2026-10-20");
await mkdir(outDir, { recursive: true });
const file = path.join(outDir, "summary.json");
await writeFile(file, JSON.stringify({ total: users.length, active: users.filter(u => u.active === "true").length }, null, 2));
console.log(file, "->", await readFile(file, "utf8"));
console.log(await readdir("reports", { recursive: true }));

console.log(path.extname(file), path.basename(file, ".json"), typeof os.cpus().length);
console.log(process.argv.length >= 2, process.platform.length > 0);
''', 'Files, folders and paths in Node.js', play=False),
    'child': run('''
import { execFile } from "node:child_process";
import { promisify } from "node:util";
const run = promisify(execFile);

// Run another program and read its output, like a CI script would
const { stdout } = await run(process.execPath, ["-e", "console.log(JSON.stringify({ node: process.versions.node.split('.')[0] }))"]);
console.log("child said:", JSON.parse(stdout));

try {
  await run(process.execPath, ["-e", "console.error('2 tests failed'); process.exit(1)"]);
} catch (e) {
  console.log("exit code:", e.code, "| stderr:", e.stderr.trim());
}
''', 'Running other programs', play=False),
    'scenario': run('''
import express from "express";

// A mock API that UI tests can start in a second, with data each test controls
export function createMockApi() {
  const app = express();
  app.use(express.json());
  let state = { products: [], failNext: null, delayMs: 0 };

  app.use(async (req, res, next) => {                       // slow network, on demand
    if (state.delayMs) await new Promise(r => setTimeout(r, state.delayMs));
    next();
  });
  app.post("/__test/reset", (req, res) => { state = { products: [], failNext: null, delayMs: 0, ...req.body }; res.sendStatus(204); });
  app.post("/__test/fail-next", (req, res) => { state.failNext = req.body.status; res.sendStatus(204); });
  app.get("/health", (req, res) => res.json({ status: "up" }));
  app.get("/api/products", (req, res) => {
    if (state.failNext) { const s = state.failNext; state.failNext = null; return res.status(s).json({ error: "Injected failure" }); }
    res.json(state.products);
  });
  return app;
}

const server = createMockApi().listen(0);
await new Promise(r => server.once("listening", r));
const base = `http://localhost:${server.address().port}`;
const post = (p, body) => fetch(base + p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const show = async label => { const r = await fetch(`${base}/api/products`); console.log(label.padEnd(24), r.status, await r.text()); };

console.log("health:", await (await fetch(`${base}/health`)).json());
await show("empty catalogue:");
await post("/__test/reset", { products: [{ id: 1, name: "Gel pen" }] });
await show("one product:");
await post("/__test/fail-next", { status: 503 });
await show("server error injected:");
await show("next call recovers:");

await post("/__test/reset", { delayMs: 300 });
const t = performance.now();
await show("slow network:");
console.log("took about", Math.round((performance.now() - t) / 100) * 100, "ms");
server.close();
''', 'A controllable mock API for UI tests', play=False),
}

PARTS = [
    part('http', '📨', 'How HTTP works', '''
<h3>A letter to the hotel</h3>
<p>You write to a small hotel on Gozo. On the envelope stands the address. In the letter it says what you want: &ldquo;I would like to see the rooms for May&rdquo; or &ldquo;I would like to book&rdquo;. Perhaps you enclose a sheet with your details. The hotel writes back. At the very top stands a short note, &ldquo;confirmed&rdquo; or &ldquo;unfortunately fully booked&rdquo;, and below it the details.</p>
<p><b>HTTP</b> is this kind of correspondence between programs. The letter that goes out is called a <b>request</b>. It has a method, which says what you want, a path, which says what it is about, <b>headers</b> with additional information, and sometimes a <b>body</b> with contents. What comes back is the <b>response</b>, with a number at the top, headers and usually a body as well.</p>
<div class="viz" data-viz="flow" data-k="request"></div>
<p>Before the letter can travel, a few things happen that you never notice. The name of the shop is turned into a number, its <b>IP address</b>. A connection is opened. Both sides agree on a secret language, so that nobody on the way can read along. Only then does the request go off. In the animation you can take each of these steps by itself. Usually all of it takes less time than it takes to blink.</p>
[[raw]]
<p>This program writes a letter by hand, letter for letter, and prints the answer exactly as it comes. The first line contains the number: 201 Created. Then come the headers. Then an empty line. Then the contents. Nothing here is secret or complicated. It is text.</p>
<p class="key">HTTP is a conversation of request and response. The method says what you want, the status code says how it went, and headers and body carry the details.</p>
<h3>What the request wants</h3>
<div class="tw"><table class="jt"><tr><th>Method</th><th>Meaning</th><th>Safe to repeat</th></tr>
<tr><td>GET</td><td>read</td><td>yes</td></tr>
<tr><td>POST</td><td>create, or run an action</td><td>no</td></tr>
<tr><td>PUT</td><td>replace completely</td><td>yes</td></tr>
<tr><td>PATCH</td><td>change some fields</td><td>usually not</td></tr>
<tr><td>DELETE</td><td>remove</td><td>yes</td></tr>
</table></div>
<p>The last column of this table is worth more than it seems. Suppose the network breaks off, and you do not know whether your request has arrived. You may repeat a <code>GET</code> without a second thought. A <code>DELETE</code> as well, since something that is gone cannot disappear twice. A <code>POST</code> you may not simply repeat, because then you might have ordered two bicycles.</p>
<h3>What the answer means</h3>
<div class="tw"><table class="jt"><tr><th>Status</th><th>Group</th><th>Ones you see every day</th></tr>
<tr><td>1xx</td><td>information</td><td>101 Switching Protocols (WebSockets)</td></tr>
<tr><td>2xx</td><td>success</td><td>200 OK, 201 Created, 204 No Content</td></tr>
<tr><td>3xx</td><td>redirect</td><td>301 Moved Permanently, 302 Found, 304 Not Modified</td></tr>
<tr><td>4xx</td><td>the client got it wrong</td><td>400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 409 Conflict, 422 Unprocessable, 429 Too Many Requests</td></tr>
<tr><td>5xx</td><td>the server failed</td><td>500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable, 504 Gateway Timeout</td></tr>
</table></div>
<p>The first digit tells you nearly everything. 2 means it worked. 3 means please go to another address. 4 means you have made a mistake. 5 means we have made one. If you see a 4, look at your own request. If you see a 5, look at the server.</p>
''', qa=True, qa_why='Every API test checks a method, a status code, headers and a body.',
        kw=['HTTP', 'request', 'response', 'method', 'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'status code', 'headers', 'body', 'idempotent', '200', '201', '404', '500']),
    part('fetch', '📡', 'fetch and URLs', '''
<h3>Sending the messenger</h3>
<p><code>fetch</code> is the messenger built into the language. You give him the address and, if necessary, the letter. He runs off, and you get a promise that he will return.</p>
[[fetch]]
<p>The first call fetches the list of products. <code>res.status</code> is 200, and <code>res.ok</code> is a short form for &ldquo;the number begins with 2&rdquo;. The contents come only with <code>await res.json()</code>. That is a second step, because the envelope arrives before the whole letter does.</p>
<p>The second call sends something along. Three things are needed for it: the method, a header that says that the contents are JSON, and the contents themselves as text. The server answers 201 and shows the new entry with its number.</p>
<p>The third call asks for an address that does not exist. And now comes the thing that everybody overlooks once. The answer is 404, and the program goes on as if nothing had happened. No error, no <code>catch</code>.</p>
<div class="warn"><code>fetch</code> only rejects when there is no response at all: a refused connection, a DNS error or an abort. A 404 or 500 still fulfils, so always check <code>res.ok</code> or <code>res.status</code>.</div>
<p>Think of the messenger. He comes back with a note saying &ldquo;address unknown&rdquo;. For him the errand has succeeded. He was there and brings an answer. Only if the bridge is closed and he cannot get through at all does he report a failure. That is why <code>if (!res.ok)</code> belongs behind nearly every <code>fetch</code>.</p>
<p class="key">fetch fails only when no answer comes at all. A 404 or a 500 is an answer, so check res.ok before you read the contents.</p>
<h3>Addresses with awkward characters</h3>
<p>If somebody searches for &ldquo;pens & pencils&rdquo; and you simply glue this into an address, the server sees two things. In an address the & sign separates one piece of information from the next.</p>
[[url]]
<p>The <code>URL</code> class takes addresses apart and puts them together. In the first half you see the pieces: protocol, name, port, path, the search word without the plus sign. In the second half the program sets a search word with an & in it, and the class turns it into <code>%26</code>. You do not have to know this. You only have to leave the building of addresses to this class.</p>
''', qa=['Playwright', 'Jest', 'Cypress'], qa_why='API tests send requests and read responses with fetch or a wrapper around it, such as Playwright request or Cypress cy.request.',
        kw=['fetch', 'Response', 'res.ok', 'res.status', 'res.json', 'headers', 'POST body', 'Content-Type', 'URL', 'URLSearchParams', 'encodeURIComponent', 'query string']),
    part('auth', '🔑', 'Authentication: 401 against 403', '''
<h3>The wristband at the festival</h3>
<p>At the entrance to a festival you show your ticket once and get a wristband. From then on nobody asks for your ticket any more. You hold up your arm. With a yellow band you may go to the meadow. Only with a red one can you go behind the stage. If you come with a yellow band to the stage door, the man knows exactly who you are, and he still does not let you in.</p>
<p>With interfaces it is the same. You log in once with your password and get a <b>token</b>, a long secret text. You send it along with every request in the header <code>Authorization</code>.</p>
[[auth]]
<p>Go through the output line by line. Wrong password: 401. No token: 401. The customer may see her orders, 200, and not the reports of the management, 403. The administrator may do both.</p>
<div class="vs"><div><b>401 Unauthorized</b>The server does not know who you are: no token, a wrong one or an expired one. Log in again.</div><div><b>403 Forbidden</b>The server knows exactly who you are, and you are not allowed to do this. Logging in again will not help.</div></div>
<p>The two numbers are mixed up constantly, even by experienced people. Remember the festival. 401 means: I do not see a wristband. 403 means: I see it, and it is the wrong colour. In the first case logging in again helps, in the second it does not.</p>
<p class="key">Log in once, receive a token and send it with each request. 401 means the server does not know who you are, 403 means it knows you and says no.</p>
<div class="qa-box">Every protected endpoint deserves at least four tests: no token (401), a broken or expired token (401), a valid token without permission (403) and a valid token with permission (2xx). Checking that a customer cannot read another customer's order by changing an id is one of the most valuable security tests you can write.</div>
<p>The last sentence in the box describes one of the most frequent holes in real systems. Asha is logged in and looks at order 7. She changes the 7 in the address to an 8 and sees somebody else&rsquo;s order. The wristband was right. Nobody had checked whether the order belonged to her as well.</p>
<p>One remark on the example. It keeps passwords in readable form, so that it stays short. A real system never does that. It stores only a fingerprint that cannot be turned back.</p>
''', qa=True, qa_why='Authorisation bugs are among the most serious and the easiest to test at the API level.',
        kw=['authentication', 'authorization', 'token', 'Bearer', 'Authorization header', '401', '403', 'JWT', 'session', 'roles', 'access control']),
    part('server', '🖥️', 'Writing a server with Express', '''
<h3>Now we are the hotel</h3>
<p>So far you have been writing letters. Now you open the post yourself. A <b>server</b> is a program that waits, reads every request and answers it. In Node.js people like to use <b>Express</b> for this, a small library that sorts the post.</p>
<p>You say: if somebody asks with <code>GET</code> for the products, do this. If somebody sends a new one with <code>POST</code>, do that. Each such rule is called a <b>route</b>. The colon in <code>/api/products/:id</code> marks a gap in which any number may stand.</p>
[[express]]
<p><code>express.json()</code> at the top is a helper that looks at every letter before the routes do and unpacks the contents. Such helpers are called <b>middleware</b>. You can line up several of them: one checks the token, one writes a log.</p>
<p>Then follow four routes: list, single product, create, delete. Look at the check in the third. Without a name or with a price of zero the answer is 400 and a sentence that says what was wrong.</p>
<p>In the output the program talks to itself. The mug is created and gets number 2. The free thing is refused. The search with a maximum price shows only the pen. The mug is deleted, 204, and afterwards it can no longer be found, 404.</p>
<p class="key">A server matches method and path to a route, checks what came in, and answers with a fitting status code and a helpful message.</p>
<div class="dev-box">Return the right status code and a helpful error body. Clients and tests rely on 201 with a <code>Location</code> header for created items, 204 with no body for deletes, 400 for bad input and 404 for missing items.</div>
<div class="qa-box">Knowing how routes and status codes are written makes API bugs easier to explain: "POST with price 0 returns 400, as it should, but PUT with price 0 returns 200 and saves it" points straight at the missing check.</div>
<p>A good error message is a kindness towards somebody you will never meet. &ldquo;Bad request&rdquo; makes them search. &ldquo;name and a positive price are required&rdquo; lets them carry on.</p>
<p>This was a small server. How to build large ones, with tidy layers and a database, is shown in {{ch:js-express}} and the chapters after it.</p>
''', qa=['supertest'], qa_why='API test suites start a server like this one, and {{ch:js-api-testing}} tests this exact app with supertest.',
        kw=['Express', 'server', 'route', 'middleware', 'req.params', 'req.query', 'req.body', 'res.status', 'res.json', 'REST', 'CRUD', '201', '204', '400']),
    part('cors', '🛂', 'CORS and the same origin policy', '''
<h3>The doorman who protects the residents</h3>
<p>In an apartment building lives an elderly man who lets everybody in who rings. The doorman therefore has a rule. A visitor from another house may drop a letter in the box. But he may not come back down with letters from the flats, unless the resident has written on a list: &ldquo;This one may.&rdquo;</p>
<p>The browser is such a doorman. While you are looking at one page, you are also logged in at your bank and at your mail provider. If any page could read there in your name, that would be terrible. So the rule is: code from one <b>origin</b> may not read the answers from a different one. The origin consists of scheme, name and port together. This is called the <b>same origin policy</b>.</p>
<p>Sometimes it should be allowed after all. The shop runs on <code>shop.example</code>, its interface on <code>api.shop.example</code>. Then the server hands the doorman the list. This list is called <b>CORS</b>.</p>
<div class="viz" data-viz="flow" data-k="cors"></div>
<p>With requests that change something, the doorman even asks in advance. He sends an <code>OPTIONS</code> request: &ldquo;Somebody from shop.example would like to delete here, is that all right?&rdquo; This is the <b>preflight</b>. Only if the answer is yes does the real request go off.</p>
[[cors]]
<p>The shop may delete. The foreign page may not, because the header is missing in the answer. And the shop may not use <code>PUT</code>, since only three methods stand on the list. Then comes the last line. A program without a browser asks from any origin whatsoever and gets the data without any trouble.</p>
<p>This surprises many people, and it is entirely logical. The doorman stands in the browser. Whoever does not come through this building does not meet him. CORS protects the visitor of a page. It does not protect your data. For that you need the wristband.</p>
<div class="tw"><table class="jt"><tr><th>Console message</th><th>What it usually means</th></tr>
<tr><td>No 'Access-Control-Allow-Origin' header is present</td><td>The server did not list your origin, or the request failed before CORS headers were added (often a 500 or a proxy error)</td></tr>
<tr><td>Response to preflight request does not pass access control check</td><td>The OPTIONS answer is missing the method or a header your request uses</td></tr>
<tr><td>The value of the 'Access-Control-Allow-Origin' header must not be the wildcard '*' when the credentials mode is 'include'</td><td>Requests that send cookies need the exact origin, never <code>*</code></td></tr></table></div>
<p class="key">The browser stops code of one origin from reading answers of another. With CORS headers a server allows exceptions, and outside the browser there is no such check.</p>
<div class="qa-box">Test CORS in a real browser or by sending the same headers yourself: an allowed origin, an unknown origin, every method the UI uses, and requests with credentials. A "works in Postman, fails in the browser" bug report is almost always CORS, and the browser console message tells you which header is missing.</div>
''', qa=['Playwright', 'API testing'], qa_why='"Works in Postman, fails in the browser" is a classic bug report, and CORS settings need their own test cases.',
        kw=['CORS', 'same origin policy', 'origin', 'preflight', 'OPTIONS', 'Access-Control-Allow-Origin', 'Access-Control-Allow-Methods', 'Access-Control-Allow-Headers', 'credentials', 'Vary Origin', 'works in Postman fails in browser']),
    part('realtime', '📶', 'Real time: Server-Sent Events and WebSockets', '''
<h3>Asking all the time, or being told</h3>
<p>On a long car journey a child asks: &ldquo;Are we there yet?&rdquo; After two minutes again. The parents answer the same thing thirty times. It would be easier to say: &ldquo;We will tell you when we can see the sea.&rdquo;</p>
<p>Normal HTTP is the asking child. It can only ask and get an answer. If you want to follow a parcel, your page would have to ask every few seconds. There are two better ways.</p>
<div class="vs"><div><b>Server-Sent Events (SSE)</b>One long HTTP response that never ends. The server writes <code>data:</code> lines whenever something happens. One direction only, from server to page. Browsers reconnect automatically with <code>EventSource</code>. Good for notifications, progress bars and live order status.</div><div><b>WebSocket</b>The connection starts as HTTP, switches protocol (status 101) and becomes a two way channel. Either side can send a message at any time. Good for chat, collaborative editing and games.</div></div>
<p><b>Server-Sent Events</b> are like the radio. You switch on, and from then on somebody speaks. You cannot say anything back, and mostly you do not need to. A <b>WebSocket</b> is a telephone call. The line remains open, and both can speak whenever they want.</p>
[[realtime]]
<p>In the first half the server keeps the answer open and writes three times. The page receives each step as soon as it is there. In the second half the server greets with &ldquo;welcome&rdquo;, the client says &ldquo;ping&rdquo;, and the server repeats it. Both messages went over the same open line.</p>
<p class="key">Server-Sent Events let the server push messages in one direction. A WebSocket keeps a line open on which both sides can speak at any time.</p>
<p>Choose the simplest one that is enough. For a progress bar or news the radio will do. For a chat or a game you need the telephone. And if something changes only every five minutes, asking is perfectly all right.</p>
[[pw-realtime]]
<div class="qa-box">Live features need tests for the unhappy paths: the connection drops and comes back, messages arrive out of order or twice, the user opens two tabs, and the server sends an update for an order the page is not showing. Faking the server side, as above, makes each case repeatable.</div>
<p>An open line has a problem that a letter does not have. It can break off, and nobody says so. The train goes into a tunnel, and afterwards the page shows an old state and looks quite healthy. So always think about what happens after the tunnel.</p>
''', qa=['Playwright'], qa_why='Live updates are hard to test without controlling the server, and Playwright can watch and fake WebSocket traffic.',
        kw=['real time', 'Server-Sent Events', 'SSE', 'EventSource', 'text/event-stream', 'WebSocket', 'ws', '101 Switching Protocols', 'polling', 'push', 'routeWebSocket', 'live updates']),
    part('node', '🧰', 'Node.js core modules', '''
<h3>What the workshop has on its shelves</h3>
<p>In the browser JavaScript may not touch your files, and that is a good thing. In Node.js it may. Here there are ready-made modules for it that belong to the installation.</p>
[[node-core]]
<p>The program writes a small table into a file, in a format called <b>CSV</b>, in which commas separate the columns. Then it reads it again. The first line provides the headings, and each further line becomes an object. After that it creates a folder and puts a report in it.</p>
<p><code>path.join</code> deserves attention. On Windows the pieces of a path are separated by a backslash, elsewhere by a slash. If you put them together yourself, it works on your computer and not on that of your colleague. <code>path.join</code> knows where it is.</p>
<p>And look at the active users: <code>active: 'true'</code>, with quotation marks. A CSV file contains only text. If you wrote <code>if (user.active)</code> here, everybody would be active, even with &rsquo;false&rsquo;.</p>
[[child]]
<p>Here the program starts a second program and reads what it says. Every program leaves a number behind when it ends, the <b>exit code</b>. 0 means all is well, everything else means trouble. Every automatic pipeline works with this number. If a script reports failures and still ends with 0, nobody notices the red text.</p>
<div class="tw"><table class="jt"><tr><th>Module</th><th>Used for</th></tr>
<tr><td><code>node:fs/promises</code></td><td>read and write files and folders</td></tr>
<tr><td><code>node:path</code></td><td>join and split file paths the same way on Windows, macOS and Linux</td></tr>
<tr><td><code>node:child_process</code></td><td>run other programs</td></tr>
<tr><td><code>node:crypto</code></td><td>random ids (<code>randomUUID</code>) and hashes</td></tr>
<tr><td><code>node:test</code>, <code>node:assert</code></td><td>the built in test runner ({{ch:js-unit-testing}})</td></tr>
</table></div>
<p class="key">Node.js brings modules for files, paths and other programs. Build paths with path.join, and remember that programs report success or failure with an exit code.</p>
''', qa=True, qa_why='Data driven tests read CSV and JSON files, and custom reports are written with fs and path.',
        kw=['fs', 'fs/promises', 'readFile', 'writeFile', 'mkdir', 'path', 'path.join', 'os', 'process.argv', 'child_process', 'execFile', 'CSV', 'test data']),
    part('scenario', '🎬', 'Real world scenario: a mock API for UI tests', '''
<h3>The stand-in for the bad-tempered colleague</h3>
<p>A theatre group rehearses a scene with a landlord who is sometimes friendly, sometimes late and sometimes in a rage. The real actor is on tour. So somebody from the group stands in for him. The advantage is that you can say to the stand-in: &ldquo;Now please be late. Now be furious.&rdquo; With the real one you would have to wait until he happens to be.</p>
<div class="scenario"><b>The situation</b>The real backend is shared, slow and its data changes all the time, so UI tests fail for reasons that have nothing to do with the UI. You need an API that each test can reset, fill with data, slow down and make fail on purpose.</div>
<p>A <b>mock</b> is such a stand-in for a server.</p>
[[scenario]]
<p>The normal route delivers the products. In addition there are two routes that begin with <code>/__test</code> and exist only here. With one the test sets the state, with the other it says: &ldquo;At the next question answer with 503.&rdquo;</p>
<p>In the output you see the stand-in in all his moods. Empty catalogue. One product. An injected error. Then normal again. And at the end a slow answer that took about 300 milliseconds. For each of these cases you can now look at what the page does. Does it show a friendly sentence, or a white area. Does something turn while you wait, or do people press the button six times.</p>
<div class="tip">Playwright can do the same without a server by intercepting requests with <code>page.route()</code>, and Cypress with <code>cy.intercept()</code>. A mock server is still useful when mobile apps or several services need the same fake.</div>
<h3>A second example: the boat hire at Bled</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Neža runs a boat hire at the lake in Bled, with a page on which you see how many boats are free. Her brother Matic has built it. Every two seconds the page asks the server. On a sunny Sunday 900 people have the page open on their phones, and that makes 450 requests per second. The server gives up at half past eleven.</p>
<p>In the evening they sit together. &ldquo;How often does the number change?&rdquo; asks Neža. Matic looks: about every three minutes. So of ninety questions eighty-nine were answered with &ldquo;nothing new&rdquo;. He changes to Server-Sent Events. Now the page is told when a boat leaves or returns.</p>
<p>The following Sunday the server is bored. But around noon a woman calls. On her phone it has said &ldquo;4 free&rdquo; for an hour, and there are none left. She had been in a tunnel, the connection had broken off, and the page had not noticed anything. Matic finds the cause: he had written the receiving part himself and forgotten the reconnecting. With the <code>EventSource</code> of the browser that comes for free. In addition a small line now stands below the number: &ldquo;as of 12:04&rdquo;. Neža thinks this line is the best thing about the whole page.</p>
<h3>A wrong belief: a mock proves that everything works</h3>
<p>The stand-in says what you have told him to. If the real landlord changes his text, the rehearsal still goes well, and the premiere goes wrong. A mock proves that your page can deal with certain answers. Whether the real server gives these answers is a different question. So keep a few tests that talk to the real one.</p>
<p class="key">A mock server gives each test its own data, errors and delays on command. Keep a few tests against the real server, because a mock only says what you taught it.</p>
<h3>What you should take with you</h3>
<p>Everything on the network is letters. The method says what you want, the number says how it went, and the first digit tells you whose turn it is to look. <code>fetch</code> brings every answer, including the unpleasant ones, so look at it. The wristband says who you are, the doorman in the browser protects your visitors, and neither replaces the other. And whoever wants to know how a page behaves when things go wrong needs a stand-in that can be bad-tempered on command.</p>
<p>Something for today: open a page you like, press F12 and choose the Network tab. Reload. Look for one request with 200, one with 304 or 301, and if you find one, a 404. For each of them say in one sentence what the letter wanted and what the hotel answered.</p>
''', qa=['Playwright', 'Cypress'], kw=['mock API', 'mock server', 'test double', 'fault injection', 'reset state', 'health check', 'page.route', 'cy.intercept', 'Express']),
]

INFO = {'title': 'A request goes out, a response comes back', 'panels': [
    panel([['e', '📨'], ['t', 'POST /api/products', {'b': 1}]], 'Request', 'A method, a path, headers and a body.', 'GET reads, POST creates, PUT and PATCH change, DELETE removes.'),
    panel([['e', '🔢'], ['t', '201 Created', {'b': 1}]], 'Status', 'Three digits that say how it went.', '2xx good, 4xx your mistake, 5xx the server failed.'),
    panel([['e', '🔑'], ['t', 'Authorization: Bearer …', {'b': 1, 'size': 11}]], 'Auth', 'Prove who you are on every call.', '401: who are you. 403: not allowed.'),
    panel([['e', '🖥️'], ['t', 'app.get("/api/…")', {'b': 1}]], 'Server', 'Routes turn requests into responses.', 'Mock servers give tests full control.')],
    'remember': 'Check the status, the headers and the body. fetch does not throw on a 404.'}

REAL = [
    ['📱', 'One API, many clients', 'The same REST API serves the website, the Android app and the iPhone app, so one API test suite protects all three.'],
    ['🔐', 'A broken access check', 'An API test changed the order id in /orders/1042 to another customer\'s order and got 200. The bug was fixed before release.'],
    ['🧪', 'A mock payment provider', 'The checkout tests point at a small Express server that pretends to be the bank, including declined cards and timeouts.'],
]

DG = {
    'request': {'t': 'The life of one HTTPS request', 'w': 960, 'h': 240,
                'n': [['br', 20, 90, 120, 60, 'browser or test', {'c': 2, 'sh': 'screen'}],
                      ['dns', 190, 20, 130, 50, 'DNS lookup', {'c': 3, 'sub': 'name to IP address', 'i': 'shop.example is turned into an IP address. Results are cached, so this is often skipped.'}],
                      ['tcp', 190, 90, 130, 50, 'TCP connect', {'c': 3, 'sub': 'three way handshake', 'i': 'SYN, SYN-ACK, ACK. Kept open and reused for later requests.'}],
                      ['tls', 190, 160, 130, 50, 'TLS handshake', {'c': 3, 'sub': 'certificate, keys', 'i': 'The browser checks the certificate and both sides agree on keys. After this everything is encrypted.'}],
                      ['req', 380, 90, 140, 60, 'HTTP request', {'c': 0, 'sub': 'method, path, headers, body'}],
                      ['lb', 565, 90, 130, 60, 'load balancer\nor CDN', {'c': 1, 'i': 'Picks a server, may answer from a cache, may add headers.'}],
                      ['srv', 740, 20, 190, 60, 'server: middleware, route', {'c': 4, 'i': 'Parses JSON, checks the token, runs the route handler, queries the database.'}],
                      ['res', 740, 160, 190, 60, 'HTTP response', {'c': 1, 'sub': 'status, headers, body'}]],
                'e': [['br', 'dns'], ['dns', 'tcp'], ['tcp', 'tls'], ['tls', 'req', {'fs': 'r', 'ts': 'b'}], ['req', 'lb'], ['lb', 'srv'], ['srv', 'res'], ['res', 'br', {'t': 'back to the caller', 'fs': 'b', 'ts': 'b', 'via': [[835, 232], [80, 232]]}]],
                'st': [[['br', 'dns', 'br>dns'], 'The name shop.example is looked up in DNS to find the server\'s IP address.'],
                       [['tcp', 'dns>tcp'], 'A TCP connection is opened with a three way handshake.'],
                       [['tls', 'tcp>tls'], 'For https, TLS checks the certificate and sets up encryption. A wrong or expired certificate stops the request here.'],
                       [['req', 'tls>req'], 'Now the HTTP request itself is sent: method, path, headers and body.'],
                       [['lb', 'req>lb'], 'A load balancer or CDN picks a server, or answers from its cache.'],
                       [['srv', 'lb>srv'], 'The server runs its middleware and the route handler, which may call a database.'],
                       [['res', 'srv>res', 'res>br'], 'The response comes back with a status code, headers and a body. Later requests reuse the same connection and skip the first three steps.']]},
    'cors': {'t': 'A cross origin DELETE with a preflight', 'w': 940, 'h': 230,
             'n': [['page', 20, 80, 160, 60, 'page on shop.example', {'c': 2, 'sh': 'screen'}],
                   ['brw', 260, 80, 160, 60, 'browser checks', {'c': 5, 'sh': 'diamond'}],
                   ['pre', 500, 20, 180, 50, 'OPTIONS /orders', {'c': 3, 'sub': 'Origin, Request-Method'}],
                   ['api', 760, 80, 160, 60, 'api.shop.example', {'c': 1}],
                   ['real', 500, 160, 180, 50, 'DELETE /orders/7', {'c': 0, 'sub': 'only if allowed'}],
                   ['blk', 260, 175, 160, 44, 'CORS error in console', {'c': 6, 'sh': 'pill'}]],
             'e': [['page', 'brw', {'t': 'fetch'}], ['brw', 'pre', {'fs': 't', 'ts': 'l'}], ['pre', 'api', {'ts': 't'}], ['api', 'brw', {'t': 'Allow-Origin, Allow-Methods', 'd': 1}], ['brw', 'real', {'fs': 'b', 'ts': 'l', 't': 'allowed'}], ['real', 'api', {'ts': 'b'}], ['brw', 'blk', {'t': 'not allowed'}]],
             'st': [[['page', 'brw', 'page>brw'], 'The page calls fetch with method DELETE and an Authorization header to another origin.'],
                    [['pre', 'brw>pre', 'pre>api'], 'Before sending it, the browser asks first with an OPTIONS preflight that names the origin, the method and the headers.'],
                    [['api', 'api>brw'], 'The server answers with Access-Control-Allow headers, or without them.'],
                    [['real', 'brw>real', 'real>api'], 'If the origin, method and headers are all allowed, the real DELETE is sent and the page can read the answer.'],
                    [['blk', 'brw>blk'], 'If not, the browser stops and prints a CORS error. The server never sees the DELETE.']]},
}

SAY = [
    say('top', 'Welcome', 'This chapter covers HTTP, fetch, URLs, logging in with tokens, an Express server, the Node core modules and a mock API for tests.',
        'यह अध्याय HTTP, fetch, URLs, tokens से login, Express server, Node core modules और tests के लिए mock API सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ HTTP, fetch, URLs, tokens ಮೂಲಕ login, Express server, Node core modules ಮತ್ತು tests ಗಾಗಿ mock API ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ HTTP, fetch, URLs, tokens ରେ login, Express server, Node core modules ଓ tests ପାଇଁ mock API ଶିଖାଏ।',
        'يتناول هذا الفصل HTTP وfetch والروابط وتسجيل الدخول بالرموز وخادم Express ووحدات Node الأساسية وواجهة وهمية للاختبارات.',
        'Dieses Kapitel behandelt HTTP, fetch, URLs, Login mit Tokens, einen Express-Server, Node-Kernmodule und eine Mock-API für Tests.'),
    say('http', 'HTTP', 'A request has a method, a path, headers and a body. A response has a status code, headers and a body. The first digit of the status tells you the group.',
        'Request में method, path, headers और body होते हैं। Response में status code, headers और body। Status का पहला अंक group बताता है।',
        'Request ನಲ್ಲಿ method, path, headers ಮತ್ತು body. Response ನಲ್ಲಿ status code, headers ಮತ್ತು body. Status ನ ಮೊದಲ ಅಂಕಿ group ಹೇಳುತ್ತದೆ.',
        'Request ରେ method, path, headers ଓ body। Response ରେ status code, headers ଓ body। Status ର ପ୍ରଥମ ଅଙ୍କ group କହେ।',
        'للطلب طريقة ومسار وترويسات وجسم. وللاستجابة رمز حالة وترويسات وجسم. يخبرك الرقم الأول من الحالة بالمجموعة.',
        'Eine Anfrage hat Methode, Pfad, Header und Body. Eine Antwort hat Statuscode, Header und Body. Die erste Ziffer nennt die Gruppe.'),
    say('fetch', 'fetch', 'fetch returns a promise for the response. It does not reject on 404 or 500, so always check res ok. Build URLs with the URL class.',
        'fetch response का promise लौटाता है। यह 404 या 500 पर reject नहीं करता, इसलिए हमेशा res.ok जांचें।',
        'fetch response ನ promise ಕೊಡುತ್ತದೆ. 404 ಅಥವಾ 500 ಗೆ reject ಆಗುವುದಿಲ್ಲ, ಆದ್ದರಿಂದ ಯಾವಾಗಲೂ res.ok ನೋಡಿ.',
        'fetch response ର promise ଫେରାଏ। 404 କିମ୍ବା 500 ରେ reject କରେ ନାହିଁ, ତେଣୁ ସର୍ବଦା res.ok ଯାଞ୍ଚ କରନ୍ତୁ।',
        'تعيد fetch وعدًا بالاستجابة. لا ترفض عند 404 أو 500، لذا افحص res.ok دائمًا. وابن الروابط بصنف URL.',
        'fetch liefert ein Promise für die Antwort. Bei 404 oder 500 wird nicht abgelehnt, prüfe also immer res.ok.'),
    say('auth', 'Auth', 'Send the token in the Authorization header. 401 means the server does not know you. 403 means it knows you and says no.',
        'Token को Authorization header में भेजें। 401 का मतलब server आपको नहीं जानता। 403 का मतलब वह जानता है और मना करता है।',
        'Token ಅನ್ನು Authorization header ನಲ್ಲಿ ಕಳುಹಿಸಿ. 401 ಎಂದರೆ server ನಿಮ್ಮನ್ನು ಅರಿಯದು. 403 ಎಂದರೆ ಅರಿತು ನಿರಾಕರಿಸುತ್ತದೆ.',
        'Token କୁ Authorization header ରେ ପଠାନ୍ତୁ। 401 ମାନେ server ଆପଣଙ୍କୁ ଜାଣେ ନାହିଁ। 403 ମାନେ ଜାଣେ ଏବଂ ମନା କରେ।',
        'أرسل الرمز في ترويسة Authorization. يعني 401 أن الخادم لا يعرفك، ويعني 403 أنه يعرفك ويرفض.',
        'Sende das Token im Authorization-Header. 401 heißt, der Server kennt dich nicht. 403 heißt, er kennt dich und sagt nein.'),
    say('server', 'Express', 'Express maps a method and a path to a handler. Middleware runs first. Good APIs return precise status codes and clear error bodies.',
        'Express method और path को handler से जोड़ता है। Middleware पहले चलता है। अच्छी APIs सही status codes और साफ error देती हैं।',
        'Express method ಮತ್ತು path ಅನ್ನು handler ಗೆ ಜೋಡಿಸುತ್ತದೆ. Middleware ಮೊದಲು ಓಡುತ್ತದೆ. ಒಳ್ಳೆಯ APIs ಸರಿಯಾದ status codes ಕೊಡುತ್ತವೆ.',
        'Express method ଓ path କୁ handler ସହ ଯୋଡ଼େ। Middleware ପ୍ରଥମେ ଚାଲେ। ଭଲ APIs ଠିକ୍ status codes ଦିଅନ୍ତି।',
        'يربط Express الطريقة والمسار بمعالج. تعمل الوسائط أولًا. وتعيد الواجهات الجيدة رموز حالة دقيقة ورسائل خطأ واضحة.',
        'Express ordnet Methode und Pfad einem Handler zu. Middleware läuft zuerst. Gute APIs liefern genaue Statuscodes und klare Fehler.'),
    say('node', 'Node core', 'fs reads and writes files, path joins paths safely, and child process runs other programs. Tests use them for data and reports.',
        'fs files पढ़ता और लिखता है, path paths सुरक्षित जोड़ता है, और child_process दूसरे programs चलाता है।',
        'fs files ಓದಿ ಬರೆಯುತ್ತದೆ, path paths ಸುರಕ್ಷಿತವಾಗಿ ಜೋಡಿಸುತ್ತದೆ, child_process ಬೇರೆ programs ಓಡಿಸುತ್ತದೆ.',
        'fs files ପଢ଼େ ଓ ଲେଖେ, path paths ସୁରକ୍ଷିତ ଭାବେ ଯୋଡ଼େ, ଏବଂ child_process ଅନ୍ୟ programs ଚଲାଏ।',
        'تقرأ fs الملفات وتكتبها، وتجمع path المسارات بأمان، وتشغل child_process برامج أخرى.',
        'fs liest und schreibt Dateien, path verbindet Pfade sicher, child_process startet andere Programme.'),
    say('cors', 'CORS', 'Browsers only let a page read answers from another origin when the server allows it with CORS headers. A preflight OPTIONS request asks first. Tools outside the browser ignore CORS.',
        'Browser किसी दूसरे origin का जवाब तभी पढ़ने देता है जब server CORS headers से अनुमति दे। Preflight OPTIONS request पहले पूछती है। Browser के बाहर के tools CORS नहीं मानते।',
        'Server CORS headers ಮೂಲಕ ಅನುಮತಿಸಿದಾಗ ಮಾತ್ರ browser ಬೇರೆ origin ಉತ್ತರ ಓದಲು ಬಿಡುತ್ತದೆ. Preflight OPTIONS ಮೊದಲು ಕೇಳುತ್ತದೆ.',
        'Server CORS headers ରେ ଅନୁମତି ଦେଲେ ହିଁ browser ଅନ୍ୟ origin ର ଉତ୍ତର ପଢ଼ିବାକୁ ଦିଏ। Preflight OPTIONS ପ୍ରଥମେ ପଚାରେ।',
        'لا يسمح المتصفح للصفحة بقراءة ردود أصل آخر إلا إذا سمح الخادم بذلك عبر ترويسات CORS، ويسأل طلب OPTIONS التمهيدي أولًا. الأدوات خارج المتصفح تتجاهل CORS.',
        'Browser lassen eine Seite Antworten fremder Origins nur lesen, wenn der Server es per CORS erlaubt. Ein OPTIONS-Preflight fragt vorher. Werkzeuge außerhalb des Browsers ignorieren CORS.'),
    say('realtime', 'Real time', 'Server-Sent Events keep one HTTP response open so the server can push updates. A WebSocket is a two way channel where both sides send messages at any time.',
        'Server-Sent Events एक HTTP response खुला रखते हैं ताकि server updates भेज सके। WebSocket दोनों तरफ का channel है जहाँ कोई भी कभी भी message भेज सकता है।',
        'Server-Sent Events ಒಂದು HTTP response ತೆರೆದಿಡುತ್ತವೆ. WebSocket ಎರಡೂ ಕಡೆಯ channel, ಯಾರೂ ಯಾವಾಗ ಬೇಕಾದರೂ message ಕಳುಹಿಸಬಹುದು.',
        'Server-Sent Events ଗୋଟିଏ HTTP response ଖୋଲା ରଖେ। WebSocket ଦୁଇ ପାର୍ଶ୍ୱ channel, ଯେକେହି ଯେକୌଣସି ସମୟରେ message ପଠାଇପାରେ।',
        'تبقي أحداث الخادم استجابة HTTP واحدة مفتوحة ليدفع الخادم التحديثات، أما WebSocket فقناة باتجاهين يرسل فيها الطرفان الرسائل في أي وقت.',
        'Server-Sent Events halten eine HTTP-Antwort offen, damit der Server Neuigkeiten schickt. Ein WebSocket ist ein Kanal in beide Richtungen.'),
    say('scenario', 'Scenario', 'A mock API lets each test reset data, slow the network down and inject failures, so UI tests stop failing for backend reasons.',
        'Mock API हर test को data reset करने, network धीमा करने और failures डालने देता है।',
        'Mock API ಪ್ರತಿ test ಗೆ data reset, network ನಿಧಾನ ಮತ್ತು failures ಸೇರಿಸಲು ಅವಕಾಶ ಕೊಡುತ್ತದೆ.',
        'Mock API ପ୍ରତ୍ୟେକ test କୁ data reset, network ଧୀର ଓ failures ଯୋଡ଼ିବାକୁ ଦିଏ।',
        'تتيح الواجهة الوهمية لكل اختبار إعادة البيانات وإبطاء الشبكة وحقن الأعطال، فتتوقف اختبارات الواجهة عن الفشل لأسباب خلفية.',
        'Eine Mock-API lässt jeden Test Daten zurücksetzen, das Netz bremsen und Fehler einspielen.'),
    say('practice', 'Hands-on', 'Practise grouping status codes, building URLs, reading a Link header and matching routes with parameters.',
        'Status codes को group करना, URLs बनाना, Link header पढ़ना और parameters वाले routes match करने का अभ्यास करें।',
        'Status codes group, URLs ರಚನೆ, Link header ಓದುವುದು ಮತ್ತು parameters ಇರುವ routes match ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Status codes group, URLs ତିଆରି, Link header ପଢ଼ିବା ଓ parameters ଥିବା routes match ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على تصنيف رموز الحالة وبناء الروابط وقراءة ترويسة Link ومطابقة المسارات ذات المعاملات.',
        'Übe Statuscodes gruppieren, URLs bauen, einen Link-Header lesen und Routen mit Parametern abgleichen.'),
]

QUIZ = [
    quiz('m', 'An API call works in Postman but fails in the browser with a message about Access-Control-Allow-Origin. What is the likely cause?', ['The server does not allow the page\'s origin with CORS headers', 'The token expired', 'The server is down', 'JSON is invalid'], 0, 'Postman ignores CORS.', 'Only browsers enforce CORS, so the same request succeeds from tools outside the browser.'),
    quiz('h', 'Which real time option sends messages in both directions over one connection?', ['WebSocket', 'Server-Sent Events', 'Polling with fetch', 'A 304 response'], 0, 'SSE is server to client only.', 'A WebSocket upgrades an HTTP connection (status 101) into a two way channel.'),
    quiz('e', 'Which status code means a new item was created?', ['201', '200', '204', '301'], 0, 'Created.', '201 Created, usually with a Location header pointing at the new item.'),
    quiz('e', 'Which method should only read data?', ['GET', 'POST', 'DELETE', 'PATCH'], 0, 'Safe and repeatable.', 'GET must not change anything on the server.'),
    quiz('e', 'What group is status 503 in?', ['Server error', 'Client error', 'Success', 'Redirect'], 0, 'First digit 5.', '5xx means the server failed. 503 says it is unavailable right now.'),
    quiz('m', 'fetch gets a 404 response. What happens?', ['The promise fulfils with res.ok false', 'The promise rejects', 'It retries', 'It throws a TypeError'], 0, 'fetch only rejects without a response.', 'Any HTTP response fulfils. Check res.ok or res.status yourself.'),
    quiz('m', 'A logged in customer calls an admin only endpoint. Which status is right?', ['403', '401', '404', '500'], 0, 'The server knows who it is.', '403 Forbidden: authenticated, but not allowed.'),
    quiz('m', 'Which builds a correctly encoded query string for q = "pens & pencils"?', ['url.searchParams.set("q", "pens & pencils")', '"?q=" + "pens & pencils"', 'url.query = "pens & pencils"', 'JSON.stringify'], 0, 'Let the URL class encode.', 'searchParams encodes the & and spaces, which plain joining would break.'),
    quiz('h', 'Which status should DELETE return when it succeeds with nothing to send back?', ['204 No Content', '200 with an empty object', '201', '202'], 0, 'No body.', '204 says it worked and there is no body to read.'),
    quiz('h', 'What does express.json() middleware do?', ['Parses JSON request bodies into req.body', 'Sends JSON responses', 'Validates JSON Schema', 'Logs requests'], 0, 'It runs before the routes.', 'Without it, req.body would be undefined for JSON posts.'),
    quiz('h', 'Why join paths with path.join instead of "+"?', ['It uses the right separator and removes doubled slashes on every system', 'It is faster', 'It checks the file exists', 'It encodes spaces'], 0, 'Windows uses backslashes.', 'path.join builds correct paths on Windows, macOS and Linux.'),
    quiz('x', 'Which test is most likely to find an access control bug?', ['Request another user\'s order id with your own token', 'Request your own order twice', 'Send a GET without a body', 'Check the Content-Type header'], 0, 'Change the id, keep the token.', 'This is the classic insecure direct object reference check.'),
    quiz('x', 'Which method is not idempotent, so repeating it can create duplicates?', ['POST', 'PUT', 'DELETE', 'GET'], 0, 'Think of a double click on Pay.', 'Two identical POSTs can create two orders. That is why payment APIs use idempotency keys.'),
    quiz('x', 'In the mock API, why are the /__test routes useful?', ['Each test can set the exact data and failures it needs', 'They make the API faster', 'They replace HTTPS', 'Browsers need them'], 0, 'Control.', 'Tests become independent of shared, changing backend data.'),
]

CALC = [
    calc('e', 'A response has status 404. What is the first digit that tells you its group?', '4', 'Look at the first digit.', ['4xx is a client error.']),
    calc('e', 'An API allows 100 requests per minute. How many requests per second is that on average? Give one decimal.', '1.7', 'Divide by 60.', ['<span class="eq">100 ÷ 60 ≈ 1.67</span>', 'Rounded to one decimal: 1.7.'], alt=['1.67']),
    calc('m', 'A protected endpoint gets 4 auth tests per role, and there are 3 roles. How many tests?', '12', 'Multiply.', ['<span class="eq">4 × 3 = 12</span>']),
    calc('m', 'An endpoint takes 120 ms. A test makes 25 calls one after another. How many seconds is that?', '3', 'Total ms, then divide by 1000.', ['<span class="eq">25 × 120 = 3000</span> ms', '<span class="eq">3000 ÷ 1000 = 3</span> s']),
    calc('h', 'Content-Length for the body {"name":"Gel pen"} is how many bytes?', '18', 'Count every character.', ['{"name":"Gel pen"} has 18 characters, all of them one byte.']),
    calc('h', 'The products list has 230 items, 25 per page. How many pages?', '10', 'Round up.', ['<span class="eq">230 ÷ 25 = 9.2</span>', 'The last page holds 5 items, so 10 pages.']),
    calc('x', 'An API returns 429 with Retry-After: 30. A test retries 3 times, waiting as told. At least how many seconds pass?', '90', 'Three waits.', ['<span class="eq">3 × 30 = 90</span>']),
    calc('x', 'Out of 400 API calls in a run, 6 return 5xx. What percentage is that?', '1.5', 'Part over total, times 100.', ['<span class="eq">6 ÷ 400 × 100 = 1.5</span>']),
]

EX = [
    ex('status', 'e', 'Group a status code', '<p>Write <code>statusGroup(code)</code> that returns <code>"info"</code>, <code>"success"</code>, <code>"redirect"</code>, <code>"client error"</code> or <code>"server error"</code> for codes from 100 to 599, and <code>"unknown"</code> for anything else.</p>',
       'function statusGroup(code) {\n  \n}\n',
       [('statusGroup(201)', 'success'), ('statusGroup(404)', 'client error'), ('statusGroup(503)', 'server error'), ('statusGroup(302)', 'redirect'), ('statusGroup(101)', 'info'), ('statusGroup(700)', 'unknown')],
       'function statusGroup(code) {\n  const groups = ["info", "success", "redirect", "client error", "server error"];\n  const first = Math.floor(code / 100);\n  return groups[first - 1] ?? "unknown";\n}',
       hint='<code>Math.floor(code / 100)</code> gives the first digit.', why='Grouping by the first digit is how API dashboards count errors.'),
    ex('build-url', 'm', 'Build a request URL', '<p>Write <code>buildUrl(base, path, query)</code> using the <code>URL</code> class. Skip query values that are <code>null</code> or <code>undefined</code>. Arrays become repeated keys.</p>',
       'function buildUrl(base, path, query = {}) {\n  \n}\n',
       [('buildUrl("https://shop.example", "/api/search", { q: "pens & pencils", page: 2, sort: null })', 'https://shop.example/api/search?q=pens+%26+pencils&page=2'),
        ('buildUrl("https://shop.example", "/api/items", { tag: ["a", "b"] })', 'https://shop.example/api/items?tag=a&tag=b'),
        ('buildUrl("https://shop.example/v2/", "orders")', 'https://shop.example/v2/orders')],
       'function buildUrl(base, path, query = {}) {\n  const url = new URL(path, base);\n  for (const [key, value] of Object.entries(query)) {\n    if (value == null) continue;\n    for (const v of [value].flat()) url.searchParams.append(key, v);\n  }\n  return url.href;\n}',
       hint='<code>new URL(path, base)</code>, then <code>searchParams.append</code> for each value.', why='Note the last test: a relative path is resolved against the base folder, the same rule as links in HTML.'),
    ex('link', 'h', 'Read a Link header', '<p>Paginated APIs often send <code>Link: &lt;url&gt;; rel="next", &lt;url&gt;; rel="last"</code>. Write <code>parseLink(header)</code> that returns an object from each rel to its URL. An empty header gives <code>{}</code>.</p>',
       'function parseLink(header) {\n  \n}\n',
       [('parseLink(\'<https://api.example/items?page=2>; rel="next", <https://api.example/items?page=9>; rel="last"\')', {'next': 'https://api.example/items?page=2', 'last': 'https://api.example/items?page=9'}),
        ('parseLink("")', {})],
       'function parseLink(header) {\n  const out = {};\n  for (const m of header.matchAll(/<([^>]+)>;\\s*rel="([^"]+)"/g)) {\n    out[m[2]] = m[1];\n  }\n  return out;\n}',
       hint='A regular expression with two groups and <code>matchAll</code>.', why='The GitHub API paginates this way, and a test that walks every page follows <code>next</code> until it is missing.'),
    ex('route', 'x', 'Match a route with parameters', '<p>Write <code>matchRoute(pattern, path)</code>. Patterns look like <code>"/users/:id/orders/:orderId"</code>. Return an object of the parameters when the path matches, or <code>null</code> when it does not. Both must have the same number of segments.</p>',
       'function matchRoute(pattern, path) {\n  \n}\n',
       [('matchRoute("/users/:id/orders/:orderId", "/users/7/orders/1042")', {'id': '7', 'orderId': '1042'}), ('matchRoute("/users/:id", "/products/7")', None),
        ('matchRoute("/users/:id", "/users/7/extra")', None), ('matchRoute("/health", "/health")', {})],
       'function matchRoute(pattern, path) {\n  const a = pattern.split("/"), b = path.split("/");\n  if (a.length !== b.length) return null;\n  const params = {};\n  for (let i = 0; i < a.length; i++) {\n    if (a[i].startsWith(":")) params[a[i].slice(1)] = b[i];\n    else if (a[i] !== b[i]) return null;\n  }\n  return params;\n}',
       hint='Split both on <code>/</code> and compare piece by piece.', why='This is what Express does for <code>req.params</code>, and what Playwright and Cypress do when you intercept <code>/api/users/*</code>.'),
]

T = {
    'slug': 'js-http-node', 'title': 'HTTP, fetch and Node.js Servers', 'short': 'HTTP and Node.js', 'emoji': '📡', 'module': MODULE, 'minutes': 24,
    'lead': 'What a request and a response look like, fetch and URLs, logging in with tokens and the difference between 401 and 403, writing a REST API with Express, CORS and preflight requests, real time updates with Server-Sent Events and WebSockets, the Node.js core modules, and a mock API that UI tests can control.',
    'desc': 'HTTP methods and status codes, fetch, URL and URLSearchParams, Bearer tokens, 401 against 403, Express routes and middleware, CORS, preflight, Server-Sent Events, WebSocket, fs, path, child_process and a mock API server.',
    'summary': 'A raw HTTP exchange, methods and status codes, fetch with GET and POST and why it does not reject on 404, building URLs with the URL class, token login and access checks, an Express REST API with proper status codes, CORS checked the way a browser does it, Server-Sent Events and WebSockets, reading CSV test data and writing reports, running other programs, and a mock API with reset, fault injection and delays.',
    'keywords': ['HTTP', 'status code', 'fetch', 'URL', 'URLSearchParams', 'Bearer token', '401', '403', 'Express', 'REST', 'middleware', 'CORS', 'preflight', 'SSE', 'WebSocket', 'fs', 'path', 'child_process', 'mock server', 'fault injection'],
    'qa_intro': 'API testing is HTTP. Methods, status codes, headers, auth and a server you control are the foundations for {{ch:js-api-testing}}.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
