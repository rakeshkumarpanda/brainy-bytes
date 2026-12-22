# Chapter: offline web apps. Where browsers keep data, IndexedDB with versions, indexes and transactions, the Cache API,
# service workers and their lifecycle, caching strategies, a real Playwright test that pulls the network cable, PWA
# manifests and updates, and an offline order queue that syncs when the connection returns.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🔬', 'JavaScript in depth', 'js-depth', 'How the engine really works, errors and debugging, regular expressions, functional programming, metaprogramming and Node.js internals.')

PW = [(r' \(\d+(\.\d+)?m?s\)', ''), (r'(passed|failed) \([\d.]+m?s\)', r'\1 (1.2s)'), (r'\n\s+at .*\n', '\n')]

SERVER = '''
import http from "node:http";
import { readFile } from "node:fs/promises";

// A tiny static server for the demo app
const types = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json" };
http.createServer(async (req, res) => {
  const path = req.url === "/" ? "/index.html" : req.url.split("?")[0];
  try {
    const body = await readFile("public" + path);
    res.writeHead(200, { "Content-Type": types[path.slice(path.lastIndexOf("."))] ?? "text/plain" });
    res.end(body);
  } catch {
    res.writeHead(404).end("not found");
  }
}).listen(process.env.PORT)
'''

INDEX = '''
<!doctype html>
<html>
<head><meta charset="utf-8"><title>Tiffin menu</title><link rel="manifest" href="/manifest.json"></head>
<body>
  <h1>Today's tiffin menu</h1>
  <ul id="menu"></ul>
  <p id="status"></p>
  <script src="/app.js"></script>
</body>
</html>
'''

APP = '''
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js");

async function load() {
  const res = await fetch("/menu.json");
  const { items, from } = await res.json();
  document.querySelector("#menu").innerHTML = items.map(i => `<li>${i}</li>`).join("");
  document.querySelector("#status").textContent = from;
}
load();
'''

SW = '''
const CACHE = "tiffin-v1";                 // change the name to ship a new version
const SHELL = ["/", "/app.js"];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)));   // save the app shell
  self.skipWaiting();
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) if (name !== CACHE) await caches.delete(name);   // drop old versions
    await self.clients.claim();                                                              // control open pages now
  })());
});

self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  if (url.pathname === "/menu.json") {
    // network first: fresh data when online, the last saved copy when offline
    event.respondWith(
      fetch(event.request)
        .then(res => { const copy = res.clone(); caches.open(CACHE).then(c => c.put(event.request, copy)); return res; })
        .catch(async () => {
          const saved = await caches.match(event.request);
          const data = await saved.json();
          return Response.json({ ...data, from: "saved copy, you are offline" });
        })
    );
  } else {
    // cache first for the app shell
    event.respondWith(caches.match(event.request).then(hit => hit ?? fetch(event.request)));
  }
});
'''

PWCONF = '''
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests",
  reporter: "list",
  use: { baseURL: "http://localhost:4471" },
  webServer: { command: "node server.mjs", url: "http://localhost:4471", env: { PORT: "4471" } },
});
'''

SPEC = '''
import { test, expect } from "@playwright/test";

test("the menu still opens with no network", async ({ page, context }) => {
  await page.goto("/");
  await expect(page.locator("#status")).toHaveText("fresh from the server");
  await page.evaluate(() => navigator.serviceWorker.ready);          // installed and caching
  await page.reload();                                               // now the worker controls the page
  await expect(page.locator("#menu li")).toHaveCount(3);

  await context.setOffline(true);                                    // pull the cable
  await page.reload();
  await expect(page.locator("h1")).toHaveText("Today's tiffin menu");
  await expect(page.locator("#status")).toHaveText("saved copy, you are offline");

  const cached = await page.evaluate(async () =>
    (await (await caches.open("tiffin-v1")).keys()).map(r => new URL(r.url).pathname));
  console.log("cached:", cached.join(", "));
});
'''

CODES = {
    'estimate': show('''
// How much may this site store, and how much does it use?
const { usage, quota } = await navigator.storage.estimate();
console.log(`using ${(usage / 1e6).toFixed(1)} MB of ${(quota / 1e9).toFixed(1)} GB`);

// Ask the browser not to clear this site's data when the disk is nearly full
const kept = await navigator.storage.persist();
console.log(kept ? "data is persistent" : "data may be cleared under storage pressure");
''', 'Storage quota and persistence', note='Browser code, shown here', result='Prints how much the site uses and its quota, and asks for persistent storage.'),
    'idb': run('''
import "fake-indexeddb/auto";       // Node has no IndexedDB, so this loads a full implementation of the standard

// A small promise helper: IndexedDB itself uses events
const ask = req => new Promise((ok, fail) => { req.onsuccess = () => ok(req.result); req.onerror = () => fail(req.error); });

const open = indexedDB.open("shop", 1);
open.onupgradeneeded = () => {                       // runs when the database is new or the version goes up
  const db = open.result;
  const orders = db.createObjectStore("orders", { keyPath: "id" });
  orders.createIndex("byStatus", "status");          // look orders up by status later
};
const db = await ask(open);

// Every read and write happens inside a transaction
const tx = db.transaction("orders", "readwrite");
const store = tx.objectStore("orders");
store.put({ id: "A-101", status: "paid", total: 450, placed: new Date("2026-12-15T09:30:00Z") });
store.put({ id: "A-102", status: "pending", total: 1200, items: new Map([["pen", 2]]) });
store.put({ id: "A-103", status: "paid", total: 80 });
await new Promise(done => (tx.oncomplete = done));

const read = db.transaction("orders").objectStore("orders");
const one = await ask(read.get("A-101"));
console.log(one.id, one.total, one.placed instanceof Date);     // a real Date came back, not a string
const paid = await ask(read.index("byStatus").getAll("paid"));
console.log("paid orders:", paid.map(o => o.id));
console.log("count:", await ask(read.count()));
const pending = await ask(read.get("A-102"));
console.log("a Map survives too:", pending.items.get("pen"));
''', 'IndexedDB: stores, indexes and transactions', play=False),
    'upgrade': run('''
import "fake-indexeddb/auto";

const ask = req => new Promise((ok, fail) => { req.onsuccess = () => ok(req.result); req.onerror = () => fail(req.error); });

// One step per version. A step runs once, in order, so any old copy can catch up.
const steps = {
  1: (db) => db.createObjectStore("orders", { keyPath: "id" }),
  2: (db, tx) => tx.objectStore("orders").createIndex("byStatus", "status"),
  3: (db) => db.createObjectStore("outbox", { autoIncrement: true }),
};

function openShop(version) {
  const req = indexedDB.open("shop", version);
  req.onupgradeneeded = event => {
    console.log(`upgrade from version ${event.oldVersion} to ${event.newVersion}`);
    for (let v = event.oldVersion + 1; v <= event.newVersion; v++) {
      steps[v](req.result, req.transaction);
      console.log("  ran step", v);
    }
  };
  return ask(req);
}

let db = await openShop(1);       // what the first release shipped
console.log("stores:", [...db.objectStoreNames]);
db.close();
db = await openShop(3);           // a user who skipped version 2 gets both steps
console.log("stores:", [...db.objectStoreNames], "indexes:", [...db.transaction("orders").objectStore("orders").indexNames]);
''', 'Database versions: upgrade any old copy step by step', play=False),
    'cacheapi': run('''
// The Cache API stores Request and Response pairs. Browsers and service workers have it as "caches".
// Node has the same Request and Response classes, so this tiny Map based cache shows the idea.
const cache = new Map();
const put = async (url, res) => cache.set(url, res.clone());
const match = async url => cache.get(url)?.clone();

await put("/menu.json", Response.json({ items: ["Idli", "Poha"] }, { headers: { "Date": "Mon, 15 Dec 2026 08:00:00 GMT" } }));

const hit = await match("/menu.json");
console.log(hit.status, hit.headers.get("content-type"));
console.log(await hit.json());
console.log("missing gives:", await match("/prices.json"));

// A Response body can be read only once, which is why caches and workers call clone()
const r = Response.json({ ok: true });
await r.text();
try { await r.text(); } catch (e) { console.log("second read:", e.name); }
''', 'Request and Response pairs, and why clone() matters'),
    'offline': test({'package.json': pkg('tiffin', 'module'), 'playwright.config.js': PWCONF, 'server.mjs': SERVER, 'public/index.html': INDEX,
                     'public/app.js': APP, 'public/sw.js': SW, 'public/menu.json': '{ "items": ["Idli", "Poha", "Upma"], "from": "fresh from the server" }',
                     'public/manifest.json': '{ "name": "Tiffin" }', 'tests/offline.spec.js': SPEC},
                    'PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS=1 npx playwright test 2>&1 | grep -vE "ExperimentalWarning|DeprecationWarning|NO_COLOR|trace-warnings|trace-deprecation"',
                    'A real offline test: install the service worker, go offline, reload', show=['public/sw.js', 'tests/offline.spec.js'],
                    shown_cmd='PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS=1 npx playwright test', replace=PW),
    'manifest': show('''
{
  "name": "Tiffin Menu",
  "short_name": "Tiffin",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#fff7ed",
  "theme_color": "#ea580c",
  "icons": [
    { "src": "/icons/192.png", "sizes": "192x192", "type": "image/png" },
    { "src": "/icons/512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
  ]
}
''', 'manifest.json: what makes the site installable', lang='json', result='With a manifest, HTTPS and a service worker, browsers offer to install the site as an app with its own icon and window.'),
    'update': show('''
// In the page: tell the user when a new version of the app is waiting
const reg = await navigator.serviceWorker.register("/sw.js");
reg.addEventListener("updatefound", () => {
  const next = reg.installing;
  next.addEventListener("statechange", () => {
    if (next.state === "installed" && navigator.serviceWorker.controller) {
      showBanner("A new version is ready", () => next.postMessage("skip-waiting"));
    }
  });
});
navigator.serviceWorker.addEventListener("controllerchange", () => location.reload());

// In sw.js: switch only when the user agrees, so a half filled form is never lost
self.addEventListener("message", e => { if (e.data === "skip-waiting") self.skipWaiting(); });
''', 'Shipping an update without breaking open tabs', note='Browser code, shown here', result='A new worker waits until the user clicks the banner, then takes over and the page reloads once.'),
    'outbox': run('''
import "fake-indexeddb/auto";

const ask = req => new Promise((ok, fail) => { req.onsuccess = () => ok(req.result); req.onerror = () => fail(req.error); });
const open = indexedDB.open("field-sales", 1);
open.onupgradeneeded = () => open.result.createObjectStore("outbox", { autoIncrement: true });
const db = await ask(open);

let online = false;
const server = [];
async function send(order) {                  // stands in for fetch("/api/orders", { method: "POST", ... })
  if (!online) throw new TypeError("Failed to fetch");
  server.push(order);
}

async function placeOrder(order) {
  try {
    await send(order);
    console.log("sent now:", order.shop);
  } catch {
    const tx = db.transaction("outbox", "readwrite");
    tx.objectStore("outbox").add({ ...order, savedAt: "offline" });
    await new Promise(done => (tx.oncomplete = done));
    console.log("saved for later:", order.shop);
  }
}

async function flush() {                      // call this on the "online" event or from Background Sync
  const keys = await ask(db.transaction("outbox").objectStore("outbox").getAllKeys());
  for (const key of keys) {
    const store = db.transaction("outbox", "readwrite").objectStore("outbox");
    const order = await ask(store.get(key));
    await send(order);
    await ask(db.transaction("outbox", "readwrite").objectStore("outbox").delete(key));   // delete only after success
    console.log("synced:", order.shop);
  }
}

await placeOrder({ shop: "Sharma Stores", qty: 12 });
await placeOrder({ shop: "Lakshmi Traders", qty: 5 });
online = true;                                 // the van leaves the tunnel
await flush();
await placeOrder({ shop: "Patel Mart", qty: 8 });
console.log("server has", server.length, "orders, outbox has", await ask(db.transaction("outbox").objectStore("outbox").count()));
''', 'An offline outbox that syncs when the network returns', play=False),
}

DG = {
    'swlife': {'t': 'The life of a service worker', 'w': 900, 'h': 300, 'mw': 640,
        'n': [['reg', 20, 120, 170, 60, 'register()', {'c': 5, 'sub': 'from the page'}],
              ['inst', 230, 30, 180, 60, 'install', {'c': 1, 'sub': 'cache the app shell'}],
              ['wait', 230, 210, 180, 60, 'waiting', {'c': 3, 'sub': 'old worker still in charge'}],
              ['act', 460, 120, 180, 60, 'activate', {'c': 2, 'sub': 'delete old caches'}],
              ['fetch', 690, 120, 190, 60, 'fetch events', {'c': 4, 'sub': 'every request of the page'}]],
        'e': [['reg', 'inst', {'id': 'a'}], ['inst', 'wait', {'id': 'b', 't': 'an old worker exists'}], ['inst', 'act', {'id': 'c', 't': 'first time'}], ['wait', 'act', {'id': 'd', 't': 'skipWaiting or tabs closed'}], ['act', 'fetch', {'id': 'e'}]],
        'st': [[['reg'], 'The page registers a script file. The browser downloads it and starts it on its own thread, apart from the page.'],
               [['inst', 'a'], 'install runs once per version. It is the moment to download and cache the files the app needs to start.'],
               [['act', 'c'], 'The very first worker activates straight away. activate is where old cache versions are deleted.'],
               [['wait', 'b'], 'An updated worker waits while tabs still use the old one, so a page never mixes two versions of the app.'],
               [['act', 'd'], 'It takes over when all old tabs close, or earlier if it calls skipWaiting.'],
               [['fetch', 'e'], 'Now every request from the page goes through the worker first. It can answer from the cache, from the network, or build a response itself.']]},
}

PARTS = [
    part('why', '📶', 'Why offline matters', '''
<p>Phones lose the network all the time: in a metro tunnel, a lift, a village with weak signal, or a crowded stadium. A normal website then shows the browser's "No internet" page and everything typed is lost. An <b>offline first</b> app keeps working. It shows the last data it saved, lets people keep entering orders, and quietly sends them when the network returns.</p>
<p>Starbucks built its ordering site as a progressive web app so customers can browse the menu and build an order without a connection, and many field sales, delivery and banking apps in India work the same way because rural coverage comes and goes.</p>
<div class="tw"><table class="jt"><tr><th>Store</th><th>Holds</th><th>Size</th><th>Good for</th></tr>
<tr><td>Cookies</td><td>small strings, sent to the server</td><td>about 4 KB each</td><td>login sessions</td></tr>
<tr><td>localStorage</td><td>strings, synchronous</td><td>about 5 MB</td><td>small settings</td></tr>
<tr><td><b>IndexedDB</b></td><td>objects, Dates, Maps, Blobs, with indexes</td><td>a large share of free disk</td><td>app data, offline queues</td></tr>
<tr><td><b>Cache API</b></td><td>Request and Response pairs</td><td>same quota</td><td>files and API answers</td></tr>
<tr><td>Origin Private File System</td><td>real files, fast access in workers</td><td>same quota</td><td>editors, SQLite in the browser</td></tr></table></div>
<p>Cookies and localStorage are covered in {{ch:js-dom-browser}}. This chapter is about the big three for offline apps: IndexedDB, the Cache API and the service worker that ties them together.</p>
[[estimate]]
''', qa=['Playwright'], qa_why='Offline behaviour is a feature, so it needs tests for losing and regaining the network.',
        kw=['offline first', 'progressive web app', 'PWA', 'storage options', 'IndexedDB', 'Cache API', 'OPFS', 'Origin Private File System', 'storage quota', 'navigator.storage.estimate', 'persist']),
    part('idb', '🗄️', 'IndexedDB: a database inside the browser', '''
<p><b>IndexedDB</b> is a real database in every browser. Data lives in <b>object stores</b> (like tables), each record has a <b>key</b>, and <b>indexes</b> let you look records up by another field, such as all paid orders. Every read and write happens inside a <b>transaction</b>, so a half finished write never leaves broken data behind.</p>
[[idb]]
<p>Values are saved with the structured clone algorithm, so Dates, Maps, Sets, typed arrays and Blobs come back as real objects, unlike JSON. The API is old and event based, which is why most projects add a small promise helper like <code>ask</code> above, or the tiny <code>idb</code> library.</p>
''', qa=True, qa_why='Tests often need to seed or inspect IndexedDB, for example to check that an offline order really was saved.',
        kw=['IndexedDB', 'indexedDB.open', 'object store', 'keyPath', 'createIndex', 'transaction', 'readwrite', 'getAll', 'structured clone', 'onupgradeneeded', 'fake-indexeddb', 'idb library']),
    part('versions', '🔢', 'Versions and migrations', '''
<p>Your app changes, and so does the shape of its data. IndexedDB has a version number. When the page opens a higher version, <code>onupgradeneeded</code> runs and you change the stores. A user might come back after skipping several releases, so keep one step per version and run every step from the old version plus one up to the new one. Every old copy then catches up in order.</p>
[[upgrade]]
<div class="warn">A tab that still has the old version open blocks the upgrade. Listen for <code>onversionchange</code> in old tabs and close the database there, or the new tab waits forever.</div>
''', kw=['database version', 'migration', 'oldVersion', 'newVersion', 'schema upgrade', 'onversionchange', 'blocked upgrade']),
    part('sw', '🛰️', 'Service workers and the Cache API', '''
<p>A <b>service worker</b> is a script that sits between your page and the network, like a receptionist who answers some questions from the files in the drawer and passes the rest on. It runs on its own thread, can only be used on HTTPS (or localhost), and keeps working after the page closes.</p>
<div class="viz" data-viz="flow" data-k="swlife"></div>
<p>The <b>Cache API</b> stores pairs of Request and Response. The worker fills it during <code>install</code> and answers from it in <code>fetch</code>. A Response body can be read only once, so put a <code>clone()</code> in the cache and give the original to the page.</p>
[[cacheapi]]
<p>Which answer wins, the cache or the network, is called the <b>caching strategy</b>. Try them below with the network on and off.</p>
<div class="viz" data-viz="jsswcache"></div>
<div class="tw"><table class="jt"><tr><th>Strategy</th><th>How</th><th>Use for</th></tr>
<tr><td>Cache first</td><td>cache, and the network only if missing</td><td>app shell, fonts, versioned files</td></tr>
<tr><td>Network first</td><td>network, and the cache if it fails</td><td>menus, prices, news</td></tr>
<tr><td>Stale while revalidate</td><td>cache now, update it in the background</td><td>avatars, product images</td></tr>
<tr><td>Network only</td><td>never cached</td><td>payments, logins, POST requests</td></tr></table></div>
''', qa=['Playwright'], qa_why='Service workers change what the network sees, so tests must know which requests the worker answers.',
        kw=['service worker', 'register', 'install event', 'activate event', 'fetch event', 'respondWith', 'Cache API', 'caches.open', 'cache.addAll', 'caches.match', 'Response.clone', 'cache first', 'network first', 'stale while revalidate', 'HTTPS only']),
    part('test', '🧪', 'Testing offline for real', '''
<p>This small app has a menu page, an app shell cached on install and a network first rule for <code>menu.json</code>. The Playwright test loads it, waits for the worker, reloads so the worker is in control, then switches the browser offline and reloads again.</p>
[[offline]]
<p>The test passed: the page and its last menu came from the cache, and the status line says the data is a saved copy. By default Playwright's offline switch does not reach requests a service worker makes, so the command sets <code>PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS=1</code>, which routes them through the same network layer.</p>
<div class="qa-box">Offline test ideas: open the app offline after the first visit, submit a form offline and check it is queued, go back online and check it is sent exactly once, ship a new version and check the old cache is deleted, and fill the storage close to its quota.</div>
''', qa=['Playwright'], qa_why='Playwright can switch a browser offline, watch service worker traffic and read caches from the page.',
        kw=['offline test', 'context.setOffline', 'Playwright', 'service worker test', 'PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS', 'navigator.serviceWorker.ready', 'cache inspection']),
    part('pwa', '📱', 'Installable apps and safe updates', '''
<p>A <b>progressive web app</b> (PWA) is a website that can be installed like an app. Browsers offer the install button when the site is served over HTTPS, has a service worker, and links a <b>web app manifest</b> with a name, icons and a start page.</p>
[[manifest]]
<p>Updates need care. Change one byte in <code>sw.js</code> and browsers install the new worker, which then waits. Forcing it in while someone fills a form can break their page, so good apps show a "new version ready" banner and switch only when the user agrees.</p>
[[update]]
<div class="warn">Two classic mistakes: caching <code>sw.js</code> itself with a long HTTP cache time, so updates arrive late, and caching API answers that hold personal data on shared computers. Version your cache names and delete old ones in <code>activate</code>.</div>
''', kw=['web app manifest', 'manifest.json', 'installable', 'display standalone', 'icons', 'maskable', 'service worker update', 'skipWaiting', 'controllerchange', 'update banner', 'cache versioning']),
    part('scenario', '🎬', 'Real world scenario: a field sales app in low signal areas', '''
<div class="scenario"><b>The situation</b>Sales staff visit small shops in towns and villages and take orders on their phones. The signal drops between shops, and no order may ever be lost or sent twice.</div>
<p>The app saves each order to an <b>outbox</b> in IndexedDB when sending fails, and flushes the outbox when the browser fires the <code>online</code> event, or through Background Sync where the browser supports it. Each order is deleted from the outbox only after the server confirms it.</p>
<div class="viz" data-viz="jsoutbox"></div>
[[outbox]]
<p>For "exactly once", give every order an id made on the phone, such as <code>crypto.randomUUID()</code>, and let the server ignore an id it has already stored. Then a retry after a timeout can never create a second order.</p>
''', qa=True, qa_why='Offline queues need tests for retries, duplicates and ordering, which are the bugs users notice most.',
        kw=['offline queue', 'outbox pattern', 'online event', 'Background Sync', 'retry', 'idempotency key', 'exactly once', 'randomUUID', 'field sales app']),
]

INFO = {'title': 'Apps that survive a tunnel', 'panels': [
    panel([['e', '🗄️'], ['t', 'indexedDB.open("shop", 3)', {'b': 1, 'size': 10}]], 'IndexedDB', 'A database in the browser.', 'Versions upgrade old copies.'),
    panel([['e', '🛰️'], ['t', 'respondWith(caches.match(req))', {'b': 1, 'size': 9}]], 'Service worker', 'Sits between page and network.', 'Answers from the cache when offline.'),
    panel([['e', '🧪'], ['t', 'context.setOffline(true)', {'b': 1, 'size': 10}]], 'Test it', 'Pull the cable in the test.', 'Reload and check the page.'),
    panel([['e', '📤'], ['t', 'outbox.add(order)', {'b': 1}]], 'Outbox', 'Save now, send later.', 'Delete only after success.')],
    'remember': 'Keep data in IndexedDB, files and API answers in the Cache API, and let a service worker choose cache or network for each request. Version your database and caches, test offline for real, and queue writes in an outbox with ids so they are sent exactly once.'}

REAL = [
    ['☕', 'A coffee chain', 'Built its ordering site as a progressive web app, so customers can browse the menu and build an order even without a connection.'],
    ['🚚', 'A delivery company', 'Lets riders mark parcels as delivered with no signal. The updates wait in IndexedDB and sync when the phone reconnects.'],
    ['📰', 'A news site', 'Caches the latest articles with stale while revalidate, so the home page opens instantly on a slow train connection.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to offline web apps. We will store data in IndexedDB, cache files with a service worker and test the app with the network switched off.',
        'Offline web apps में स्वागत है। हम IndexedDB में data रखेंगे, service worker से files cache करेंगे और network बंद करके app test करेंगे।',
        'Offline web app ಗಳಿಗೆ ಸ್ವಾಗತ. IndexedDB, service worker ಮತ್ತು offline test ಕಲಿಯೋಣ.',
        'Offline web app କୁ ସ୍ୱାଗତ। IndexedDB, service worker ଏବଂ offline test ଶିଖିବା।',
        'مرحبًا بك في تطبيقات الويب دون اتصال، سنخزن البيانات في IndexedDB ونخبّئ الملفات بعامل الخدمة ونختبر التطبيق والشبكة مطفأة.',
        'Willkommen zu Offline-Web-Apps. Wir speichern Daten in IndexedDB, cachen Dateien mit einem Service Worker und testen ohne Netz.'),
    say('why', 'Why offline', 'Phones lose signal in tunnels, lifts and villages. Offline first apps show saved data and queue new work until the network returns.',
        'Phones tunnels, lifts और गाँवों में signal खो देते हैं। Offline first apps saved data दिखाते हैं और network लौटने तक नया काम कतार में रखते हैं।',
        'Offline first app ಉಳಿಸಿದ data ತೋರಿಸುತ್ತದೆ.',
        'Offline first app ସଞ୍ଚିତ data ଦେଖାଏ।',
        'تفقد الهواتف الإشارة في الأنفاق والمصاعد والقرى، وتعرض تطبيقات العمل دون اتصال البيانات المحفوظة وتؤجل الأعمال الجديدة حتى تعود الشبكة.',
        'Handys verlieren im Tunnel, Aufzug oder Dorf das Netz. Offline-First-Apps zeigen gespeicherte Daten und reihen neue Arbeit ein, bis das Netz zurück ist.'),
    say('idb', 'IndexedDB', 'IndexedDB is a database in the browser with object stores, keys, indexes and transactions. Dates and Maps come back as real objects.',
        'IndexedDB browser में एक database है जिसमें object stores, keys, indexes और transactions होते हैं। Dates और Maps असली objects के रूप में लौटते हैं।',
        'IndexedDB browser ನಲ್ಲಿರುವ database.',
        'IndexedDB browser ଭିତରେ database।',
        'IndexedDB قاعدة بيانات داخل المتصفح فيها مخازن كائنات ومفاتيح وفهارس ومعاملات، وتعود التواريخ والخرائط ككائنات حقيقية.',
        'IndexedDB ist eine Datenbank im Browser mit Object Stores, Schlüsseln, Indizes und Transaktionen. Dates und Maps kommen als echte Objekte zurück.'),
    say('versions', 'Versions', 'Raise the version to change stores. Keep one step per version and run every missing step in order, so any old copy catches up.',
        'Stores बदलने के लिए version बढ़ाएँ। हर version का एक step रखें और छूटे हुए सभी steps क्रम से चलाएँ, ताकि हर पुरानी copy आगे बढ़ जाए।',
        'Version ಹೆಚ್ಚಿಸಿ, ಹಂತ ಹಂತವಾಗಿ upgrade ಮಾಡಿ.',
        'Version ବଢ଼ାନ୍ତୁ, ପର୍ଯ୍ୟାୟକ୍ରମେ upgrade କରନ୍ତୁ।',
        'ارفع الإصدار لتغيير المخازن، واكتب خطوة لكل إصدار وشغّل كل الخطوات الناقصة بالترتيب، فتلحق كل نسخة قديمة.',
        'Erhöhe die Version, um Stores zu ändern. Schreibe einen Schritt pro Version und führe alle fehlenden der Reihe nach aus, dann holt jede alte Kopie auf.'),
    say('sw', 'Service workers', 'A service worker sits between the page and the network. It caches files on install and answers requests from the cache or the network.',
        'Service worker page और network के बीच बैठता है। Install पर files cache करता है और requests का जवाब cache या network से देता है।',
        'Service worker page ಮತ್ತು network ನಡುವೆ ಇರುತ್ತದೆ.',
        'Service worker page ଓ network ମଝିରେ ରହେ।',
        'يقع عامل الخدمة بين الصفحة والشبكة، فيخبّئ الملفات عند التثبيت ويجيب الطلبات من الذاكرة المؤقتة أو من الشبكة.',
        'Ein Service Worker sitzt zwischen Seite und Netz. Er cacht Dateien beim Installieren und beantwortet Anfragen aus Cache oder Netz.'),
    say('test', 'Testing offline', 'The Playwright test loads the app, waits for the worker, switches the browser offline and reloads. The menu still appears from the cache.',
        'Playwright test app खोलता है, worker का इंतज़ार करता है, browser को offline करता है और reload करता है। Menu cache से फिर भी दिखता है।',
        'Playwright test offline ಮಾಡಿ reload ಮಾಡುತ್ತದೆ.',
        'Playwright test offline କରି reload କରେ।',
        'يفتح اختبار Playwright التطبيق وينتظر العامل ثم يقطع الشبكة ويعيد التحميل، فتظهر القائمة من الذاكرة المؤقتة.',
        'Der Playwright-Test lädt die App, wartet auf den Worker, schaltet offline und lädt neu. Das Menü kommt weiter aus dem Cache.'),
    say('pwa', 'PWA', 'With HTTPS, a service worker and a manifest, a site can be installed like an app. Ship updates with a banner so open forms are never lost.',
        'HTTPS, service worker और manifest के साथ site app की तरह install हो सकती है। Updates banner के साथ भेजें ताकि खुले forms न खोएँ।',
        'Manifest ಇದ್ದರೆ site install ಆಗುತ್ತದೆ.',
        'Manifest ଥିଲେ site install ହୁଏ।',
        'مع HTTPS وعامل خدمة وملف بيان يمكن تثبيت الموقع كتطبيق، وانشر التحديثات مع شريط تنبيه حتى لا تضيع النماذج المفتوحة.',
        'Mit HTTPS, Service Worker und Manifest lässt sich eine Seite wie eine App installieren. Updates kommen mit Banner, damit offene Formulare nicht verloren gehen.'),
    say('scenario', 'Scenario', 'A field sales app saves orders to an outbox when offline and sends them when the network returns, deleting each one only after the server confirms it.',
        'Field sales app offline होने पर orders outbox में रखता है और network लौटने पर भेजता है, और server की पुष्टि के बाद ही हर order हटाता है।',
        'Outbox ನಲ್ಲಿ order ಉಳಿಸಿ ನಂತರ ಕಳುಹಿಸುತ್ತದೆ.',
        'Outbox ରେ order ରଖି ପରେ ପଠାଏ।',
        'يحفظ تطبيق المبيعات الطلبات في صندوق صادر عند انقطاع الشبكة ويرسلها عند عودتها، ولا يحذف أي طلب إلا بعد تأكيد الخادم.',
        'Eine Außendienst-App legt Bestellungen offline in einen Postausgang und sendet sie später. Gelöscht wird erst nach Bestätigung des Servers.'),
    say('practice', 'Hands-on', 'Practise choosing a cache answer, planning database upgrades, flushing an outbox and formatting storage sizes.',
        'Cache का जवाब चुनना, database upgrades की योजना, outbox खाली करना और storage size लिखना अभ्यास करें।',
        'Cache, upgrade, outbox ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Cache, upgrade, outbox ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرّب على اختيار إجابة الذاكرة المؤقتة وتخطيط ترقيات قاعدة البيانات وتفريغ الصندوق الصادر وتنسيق أحجام التخزين.',
        'Übe die Wahl einer Cache-Antwort, das Planen von Datenbank-Upgrades, das Leeren eines Postausgangs und das Formatieren von Speichergrößen.'),
]

QUIZ = [
    quiz('e', 'Which browser store fits thousands of order objects with an index by status?', ['IndexedDB', 'localStorage', 'A cookie', 'sessionStorage'], 0, 'A real database.', 'localStorage holds only strings and has no indexes.'),
    quiz('e', 'Where does a service worker sit?', ['Between the page and the network', 'Inside the HTML file', 'On the database server', 'In the CSS'], 0, 'Like a receptionist.', 'Every request of a controlled page passes through its fetch event.'),
    quiz('e', 'Which strategy suits a payment request?', ['Network only', 'Cache first', 'Stale while revalidate', 'Cache only'], 0, 'Never replay money.', 'Payments must always reach the server and must never be answered from a cache.'),
    quiz('m', 'Why does a service worker call <code>res.clone()</code> before caching?', ['A Response body can be read only once', 'To make it smaller', 'Clones load faster', 'The cache needs JSON'], 0, 'One reader per body.', 'One copy goes to the cache and the original goes to the page.'),
    quiz('m', 'When does <code>onupgradeneeded</code> run?', ['When the database is new or opened with a higher version', 'On every page load', 'After every write', 'When the quota is full'], 0, 'Versions.', 'It is the only place where stores and indexes can be created or removed.'),
    quiz('m', 'An updated service worker is installed but not active. Why?', ['It waits while open tabs still use the old worker', 'It failed', 'HTTPS is missing', 'The cache is full'], 0, 'The waiting state.', 'It takes over when old tabs close, or when skipWaiting is called.'),
    quiz('m', 'What comes back from IndexedDB after storing a Date?', ['A real Date object', 'A string', 'A number', 'null'], 0, 'Structured clone.', 'JSON would turn it into a string.'),
    quiz('h', 'What makes sending an offline order "exactly once" safe after a timeout?', ['An id made on the phone that the server stores and ignores when repeated', 'Sending it twice', 'A longer timeout', 'localStorage'], 0, 'Idempotency.', 'The retry carries the same id, so the server knows it already has the order.'),
    quiz('h', 'Why should <code>sw.js</code> not be cached with a long HTTP cache time?', ['Browsers would see updates late', 'It would run twice', 'It would stop working offline', 'Service workers cannot be cached'], 0, 'Update checks.', 'Browsers check sw.js for byte changes, and a long cache time delays that.'),
    quiz('h', 'Which strategy shows a cached image at once and refreshes it in the background?', ['Stale while revalidate', 'Network first', 'Cache only', 'Network only'], 0, 'Fast now, fresh next time.', 'The next visit sees the refreshed copy.'),
]

CALC = [
    calc('e', 'An app shell has 6 files of 40 KB each. How many KB does install cache?', '240', 'Multiply.', ['<span class="eq">6 × 40 = 240 KB</span>']),
    calc('e', 'The outbox holds 3 orders. Two are synced and deleted. How many are left?', '1', 'Subtract.', ['<span class="eq">3 − 2 = 1</span>']),
    calc('m', 'A site uses 120 MB of a 6 GB quota. What percent is used?', '2', 'Same units first.', ['<span class="eq">6 GB = 6000 MB</span>', '<span class="eq">120 ÷ 6000 × 100 = 2%</span>']),
    calc('m', 'A user had database version 1 and the app now opens version 4. How many upgrade steps run?', '3', 'Steps 2, 3 and 4.', ['<span class="eq">4 − 1 = 3</span>']),
    calc('m', 'The network takes 800 ms and the cache 20 ms. How many ms does cache first save on a hit?', '780', 'Difference.', ['<span class="eq">800 − 20 = 780 ms</span>']),
    calc('h', 'A page loads 30 files. Cache first answers 24 from the cache. What is the cache hit rate in percent?', '80', 'Hits over all.', ['<span class="eq">24 ÷ 30 × 100 = 80%</span>']),
    calc('h', 'Without a service worker, 30 files at 800 ms with 6 in parallel. With 24 cached at 20 ms and 6 from the network at 800 ms, all parallel, the page waits for the slowest. How many ms does the page wait in the cached case?', '800', 'The slowest file decides.', ['The 6 network files take 800 ms and run together, the cached ones finish earlier.', 'So the page waits 800 ms, compared with 5 rounds of 800 ms = 4000 ms before.']),
    calc('x', 'A rider makes 40 deliveries a day and 25 percent happen with no signal. How many updates wait in the outbox on a day when the signal never returns?', '10', 'A quarter of 40.', ['<span class="eq">40 × 25 ÷ 100 = 10</span>']),
]

EX = [
    ex('strategy', 'e', 'Pick the caching strategy', '<p>Write <code>strategyFor(method, path)</code> that returns <code>"network-only"</code> for any method other than <code>GET</code> or any path starting with <code>/api/pay</code>, <code>"cache-first"</code> for paths ending in <code>.js</code>, <code>.css</code> or <code>.woff2</code>, and <code>"network-first"</code> for everything else.</p>',
       'function strategyFor(method, path) {\n  \n}\n',
       [('strategyFor("GET", "/app.js")', 'cache-first'), ('strategyFor("POST", "/api/orders")', 'network-only'), ('strategyFor("GET", "/api/pay/42")', 'network-only'),
        ('strategyFor("GET", "/menu.json")', 'network-first'), ('strategyFor("GET", "/fonts/a.woff2")', 'cache-first')],
       'function strategyFor(method, path) {\n  if (method !== "GET" || path.startsWith("/api/pay")) return "network-only";\n  if (/\\.(js|css|woff2)$/.test(path)) return "cache-first";\n  return "network-first";\n}',
       hint='Check the risky cases first, then the file endings.', why='Order matters: a payment URL that happens to end in .js must still never be cached.'),
    ex('steps', 'm', 'Plan database upgrade steps', '<p>Write <code>upgradeSteps(oldVersion, newVersion)</code> that returns the list of step numbers to run, from <code>oldVersion + 1</code> up to <code>newVersion</code>. Return an empty list when nothing changes.</p>',
       'function upgradeSteps(oldVersion, newVersion) {\n  \n}\n',
       [('upgradeSteps(0, 3)', [1, 2, 3]), ('upgradeSteps(1, 4)', [2, 3, 4]), ('upgradeSteps(3, 3)', [])],
       'function upgradeSteps(oldVersion, newVersion) {\n  const steps = [];\n  for (let v = oldVersion + 1; v <= newVersion; v++) steps.push(v);\n  return steps;\n}',
       hint='A loop from oldVersion + 1 to newVersion.', why='A brand new user has oldVersion 0 and runs every step.'),
    ex('flush', 'h', 'Flush an outbox safely', '<p>Write <code>async flush(outbox, send)</code>. <code>outbox</code> is an array of orders. Call <code>await send(order)</code> for each in order. Remove an order from the array only when send succeeds. Stop at the first failure and return how many were sent.</p>',
       'async function flush(outbox, send) {\n  \n}\n',
       [('(async () => { const box = [1, 2, 3]; const n = await flush(box, async () => {}); return [n, box]; })()', [3, []]),
        ('(async () => { const box = [1, 2, 3]; const n = await flush(box, async o => { if (o === 2) throw new Error("offline"); }); return [n, box]; })()', [1, [2, 3]])],
       'async function flush(outbox, send) {\n  let sent = 0;\n  while (outbox.length) {\n    try {\n      await send(outbox[0]);\n    } catch {\n      break;\n    }\n    outbox.shift();\n    sent++;\n  }\n  return sent;\n}',
       hint='Always look at the first order, and shift it only after send resolves.', why='Stopping at the first failure keeps orders in the order they were taken.'),
    ex('bytes', 'x', 'Show storage sizes', '<p>Write <code>formatBytes(n)</code> that returns <code>"512 B"</code> below 1000, then KB, MB and GB using 1000 as the step, with one decimal place, for example <code>"1.5 MB"</code>.</p>',
       'function formatBytes(n) {\n  \n}\n',
       [('formatBytes(512)', '512 B'), ('formatBytes(1500)', '1.5 KB'), ('formatBytes(1500000)', '1.5 MB'), ('formatBytes(6e9)', '6.0 GB')],
       'function formatBytes(n) {\n  if (n < 1000) return n + " B";\n  const units = ["KB", "MB", "GB"];\n  let i = -1;\n  do { n /= 1000; i++; } while (n >= 1000 && i < units.length - 1);\n  return n.toFixed(1) + " " + units[i];\n}',
       hint='Divide by 1000 until the number is below 1000.', why='navigator.storage.estimate gives bytes, and people read MB and GB.'),
]

T = {
    'slug': 'js-offline', 'title': 'Offline web apps: IndexedDB, service workers and PWAs', 'short': 'Offline apps and storage', 'emoji': '📴', 'module': MODULE, 'minutes': 25,
    'lead': 'A good web app keeps working in a tunnel. This chapter shows where browsers keep data, how IndexedDB stores real objects with versions and indexes, how a service worker answers requests from a cache, how to test it with the network switched off, how a site becomes an installable app, and how an offline outbox sends every order exactly once.',
    'desc': 'Offline web apps: storage options and quotas, IndexedDB with object stores, indexes, transactions and version upgrades, the Cache API, service worker lifecycle and caching strategies, a real Playwright offline test, web app manifests and safe updates, and an offline outbox with Background Sync and idempotency keys.',
    'summary': 'Why offline matters and where browsers store data, IndexedDB stores, indexes and transactions, database versions and migrations, the service worker lifecycle and Cache API with caching strategies, a real offline test in Playwright, installable PWAs and safe updates, and an offline order outbox.',
    'keywords': ['offline', 'IndexedDB', 'service worker', 'Cache API', 'PWA', 'progressive web app', 'manifest', 'cache first', 'network first', 'stale while revalidate', 'storage quota', 'Background Sync', 'outbox', 'offline testing'],
    'qa_intro': 'Testers check what happens when the network goes away: the app must open, keep the data it showed, queue new work and send it exactly once later.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
