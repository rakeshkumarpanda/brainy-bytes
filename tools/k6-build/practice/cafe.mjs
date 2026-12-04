// Bytes Cafe: the practice app every k6 example in this subject is run against when the pages are built.
// A tiny food ordering shop with a web page, a JSON API, a cookie login form, a WebSocket chat and a gRPC service.
// It has a kitchen with a fixed number of cooks (worker slots), so under heavy load requests wait in a queue and
// response times grow, exactly the way a real server slows down. assets/k6lab.js copies this behaviour in the browser.
//
//   node tools/k6-build/practice/cafe.mjs [port]        (default 3333, gRPC on port + 1)
//   HOST=0.0.0.0 node cafe.mjs                           (also reachable from a Docker container)
// WebSocket and gRPC need the packages from tools/k6-build/setup.sh (box/node_modules). A learner who downloads
// cafe.mjs, cafe.proto and package.json from the subject runs  npm install  then  node cafe.mjs  in that folder.
import http from 'node:http';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const here = createRequire(path.join(HERE, 'package.json')), box = createRequire(path.join(HERE, '..', 'box', 'package.json'));
const require = name => { try { return here(name); } catch (e) { return box(name); } };   // own node_modules first
const PORT = +(process.argv[2] || 3333);
const COOKS = 6;

export const MENU = [
  { id: 1, name: 'Masala Dosa', price: 120, veg: true },
  { id: 2, name: 'Paneer Wrap', price: 150, veg: true },
  { id: 3, name: 'Chicken Biryani', price: 220, veg: false },
  { id: 4, name: 'Veg Thali', price: 180, veg: true },
  { id: 5, name: 'Filter Coffee', price: 40, veg: true },
  { id: 6, name: 'Mango Lassi', price: 70, veg: true }
];
const USERS = { asha: 'pass123', ravi: 'pass123', meera: 'pass123', john: 'pass123', fatima: 'pass123' };
const tokens = new Map(), sessions = new Map(), orders = new Map();
let orderSeq = 1000, flaky = 0;

/* the kitchen: COOKS slots, FIFO queue. Each request holds one slot for its cooking time */
let busy = 0;
const queue = [];
function cook(ms) {
  return new Promise(done => {
    const start = () => { busy++; setTimeout(() => { busy--; done(); const n = queue.shift(); if (n) n(); }, ms); };
    if (busy < COOKS) start(); else queue.push(start);
  });
}

const PAGE = (title, body) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${title}</title>
<style>body{font-family:sans-serif;max-width:640px;margin:24px auto;padding:0 16px}li{margin:4px 0}button{padding:6px 12px}</style></head>
<body><h1>${title}</h1>${body}</body></html>`;

function send(res, code, body, type = 'application/json', extra = {}) {
  const data = typeof body === 'string' ? body : JSON.stringify(body);
  res.writeHead(code, { 'Content-Type': type, 'Content-Length': Buffer.byteLength(data), ...extra });
  res.end(data);
}
function readBody(req) {
  return new Promise(ok => { let b = ''; req.on('data', c => { b += c; }); req.on('end', () => ok(b)); });
}
function parseBody(req, raw) {
  const t = req.headers['content-type'] || '';
  if (t.includes('application/json')) { try { return JSON.parse(raw || '{}'); } catch (e) { return null; } }
  return Object.fromEntries(new URLSearchParams(raw));
}
const cookies = req => Object.fromEntries((req.headers.cookie || '').split(/;\s*/).filter(Boolean).map(c => c.split('=')));
const userOf = req => tokens.get((req.headers.authorization || '').replace(/^Bearer\s+/, ''));

async function api(req, res, url) {
  const p = url.pathname, m = req.method;
  const raw = ['POST', 'PUT', 'PATCH', 'QUERY'].includes(m) ? await readBody(req) : '';
  if (p === '/api/menu' && m === 'GET') {
    await cook(8);
    const veg = url.searchParams.get('veg');
    return send(res, 200, MENU.filter(x => veg === null || String(x.veg) === veg));
  }
  let r = p.match(/^\/api\/menu\/(\d+)$/);
  if (r && m === 'GET') {
    await cook(6);
    const it = MENU.find(x => x.id === +r[1]);
    return it ? send(res, 200, it) : send(res, 404, { error: 'no such item' });
  }
  if (p === '/api/search' && (m === 'GET' || m === 'QUERY')) {
    await cook(12);
    const q = (m === 'GET' ? url.searchParams.get('q') : (parseBody(req, raw) || {}).term || '').toLowerCase();
    return send(res, 200, MENU.filter(x => x.name.toLowerCase().includes(q)));
  }
  if (p === '/api/login' && m === 'POST') {
    await cook(25);
    const b = parseBody(req, raw);
    if (!b || !b.username) return send(res, 400, { error: 'username and password are needed' });
    if (USERS[b.username] !== b.password) return send(res, 401, { error: 'wrong username or password' });
    const t = crypto.randomBytes(12).toString('hex');
    tokens.set(t, b.username);
    return send(res, 200, { token: t, user: b.username });
  }
  if (p === '/api/me' && m === 'GET') {
    await cook(5);
    const u = userOf(req);
    return u ? send(res, 200, { user: u }) : send(res, 401, { error: 'log in first' });
  }
  if (p === '/api/orders' && m === 'POST') {
    await cook(30);
    const u = userOf(req);
    if (!u) return send(res, 401, { error: 'log in first' });
    const b = parseBody(req, raw);
    const it = b && MENU.find(x => x.id === +b.itemId);
    if (!it) return send(res, 400, { error: 'itemId must be one of 1 to 6' });
    const qty = Math.max(1, +b.qty || 1);
    const o = { id: ++orderSeq, user: u, item: it.name, qty, total: it.price * qty, status: 'cooking' };
    orders.set(o.id, o);
    return send(res, 201, o);
  }
  r = p.match(/^\/api\/orders\/(\d+)$/);
  if (r && (m === 'GET' || m === 'DELETE')) {
    await cook(6);
    const u = userOf(req), o = orders.get(+r[1]);
    if (!u) return send(res, 401, { error: 'log in first' });
    if (!o || o.user !== u) return send(res, 404, { error: 'no such order' });
    if (m === 'DELETE') { orders.delete(o.id); return send(res, 200, { deleted: o.id }); }
    return send(res, 200, o);
  }
  if (p === '/api/slow' && m === 'GET') {
    const ms = Math.min(5000, Math.max(0, +url.searchParams.get('ms') || 500));
    await new Promise(ok => setTimeout(ok, ms));
    return send(res, 200, { waited: ms });
  }
  if (p === '/api/heavy' && m === 'GET') {
    await cook(60);
    return send(res, 200, { done: true, cooks: COOKS });
  }
  if (p === '/api/flaky' && m === 'GET') {
    await cook(5);
    flaky++;
    return flaky % 10 === 0 ? send(res, 503, { error: 'kitchen busy, try again' }) : send(res, 200, { ok: true });
  }
  r = p.match(/^\/api\/status\/(\d{3})$/);
  if (r) return send(res, +r[1], { status: +r[1] });
  if (p === '/api/echo') {
    return send(res, 200, { method: m, headers: req.headers, query: Object.fromEntries(url.searchParams), body: raw });
  }
  if (p === '/api/health') return send(res, 200, { status: 'up', cooks: COOKS, busy, queued: queue.length });
  return send(res, 404, { error: 'not found' });
}

function pages(req, res, url) {
  const p = url.pathname;
  if (p === '/' || p === '/index.html') {
    return send(res, 200, PAGE('Bytes Cafe', `<p>Fresh food, fast. This is the practice shop for the k6 subject.</p>
<ul id="menu">${MENU.map(x => `<li class="item" data-id="${x.id}">${x.name} <b>Rs ${x.price}</b></li>`).join('')}</ul>
<p><a href="/login">Log in</a> to order.</p>
<button id="hello" onclick="document.getElementById('msg').textContent='Welcome to Bytes Cafe'">Say hello</button>
<p id="msg"></p>`), 'text/html');
  }
  if (p === '/login' && req.method === 'GET') {
    const csrf = crypto.randomBytes(8).toString('hex');
    sessions.set('csrf:' + csrf, true);
    return send(res, 200, PAGE('Log in', `<form method="POST" action="/login">
<input type="hidden" name="csrf" value="${csrf}">
<label>Username <input name="username" id="username"></label>
<label>Password <input name="password" id="password" type="password"></label>
<button type="submit" id="go">Log in</button></form>`), 'text/html');
  }
  if (p === '/login' && req.method === 'POST') {
    return readBody(req).then(raw => {
      const b = Object.fromEntries(new URLSearchParams(raw));
      if (!sessions.delete('csrf:' + b.csrf)) return send(res, 403, PAGE('Forbidden', '<p>The form token is missing or old. Load the form again.</p>'), 'text/html');
      if (USERS[b.username] !== b.password) return send(res, 401, PAGE('Log in failed', '<p>Wrong username or password.</p>'), 'text/html');
      const sid = crypto.randomBytes(10).toString('hex');
      sessions.set(sid, b.username);
      res.writeHead(303, { Location: '/account', 'Set-Cookie': `sid=${sid}; Path=/; HttpOnly` });
      res.end();
    });
  }
  if (p === '/account') {
    const u = sessions.get(cookies(req).sid);
    if (!u) { res.writeHead(303, { Location: '/login' }); return res.end(); }
    return send(res, 200, PAGE('Your account', `<p id="who">Signed in as ${u}</p>`), 'text/html');
  }
  return null;
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost');
  if (url.pathname.startsWith('/api/')) return api(req, res, url).catch(e => send(res, 500, { error: String(e) }));
  if (pages(req, res, url) === null) send(res, 404, PAGE('Not found', '<p>No such page.</p>'), 'text/html');
});

/* WebSocket chat room at /ws/chat: every text message is sent to every connected client */
try {
  const { WebSocketServer } = require('ws');
  const wss = new WebSocketServer({ server, path: '/ws/chat' });
  wss.on('connection', ws => {
    ws.send(JSON.stringify({ from: 'cafe', text: 'Welcome to the Bytes Cafe chat' }));
    ws.on('message', m => {
      const text = String(m);
      wss.clients.forEach(c => { if (c.readyState === 1) c.send(JSON.stringify({ from: 'guest', text })); });
    });
  });
} catch (e) { console.error('ws package missing, WebSocket chat is off (run npm install next to cafe.mjs)'); }

/* gRPC: cafe.Kitchen/GetItem and cafe.Kitchen/PlaceOrder on PORT + 1, from practice/cafe.proto */
try {
  const grpc = require('@grpc/grpc-js');
  const loader = require('@grpc/proto-loader');
  const def = loader.loadSync(path.join(HERE, 'cafe.proto'), { keepCase: true });
  const pkg = grpc.loadPackageDefinition(def).cafe;
  const g = new grpc.Server();
  g.addService(pkg.Kitchen.service, {
    GetItem(call, cb) {
      const it = MENU.find(x => x.id === call.request.id);
      if (!it) return cb({ code: grpc.status.NOT_FOUND, details: 'no such item' });
      cook(6).then(() => cb(null, it));
    },
    PlaceOrder(call, cb) {
      const it = MENU.find(x => x.id === call.request.item_id);
      if (!it) return cb({ code: grpc.status.INVALID_ARGUMENT, details: 'item_id must be 1 to 6' });
      const qty = Math.max(1, call.request.qty || 1);
      cook(30).then(() => cb(null, { id: ++orderSeq, item: it.name, qty, total: it.price * qty }));
    }
  });
  g.bindAsync((process.env.HOST || '127.0.0.1') + ':' + (PORT + 1), grpc.ServerCredentials.createInsecure(), err => { if (err) console.error(err); });
} catch (e) { console.error('grpc packages missing, gRPC is off (run npm install next to cafe.mjs)'); }

server.listen(PORT, process.env.HOST || '127.0.0.1', () => console.log(`Bytes Cafe on http://localhost:${PORT} (gRPC on ${PORT + 1})`));
