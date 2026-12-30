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
<h3>The guide in the mountain hut</h3>
<p>Two walkers set out in the morning. The first has the route on a website and nothing else. Behind the second bend there is a rock wall, the signal is gone, and the screen says that there is no internet connection. The second has folded a paper map into her jacket. It was printed last year, and one path on it no longer exists. But she knows where she is, and she writes on the edge of the map how long each stretch took.</p>
<p>A normal web app is the first walker. Without a connection it has nothing to show, and whatever was typed into a form is lost. An app that has been built <b>offline first</b> is the second. It shows the data it saved last. It lets people go on working. And as soon as there is signal again, it sends what has collected in the meantime.</p>
<p>Signal is lost more often than developers think, for they usually sit at a desk with a cable. It is gone in the lift, in the underground car park, on the train between two towns, in a full stadium where everybody is filming at the same time. Starbucks built its ordering page in such a way that people can look at the menu and put an order together without a connection. For people who sell in villages or deliver parcels, it is not a convenience but the condition for being able to work at all.</p>
<p>A browser has several places for keeping things, and they are very different in size and purpose.</p>
<div class="tw"><table class="jt"><tr><th>Store</th><th>Holds</th><th>Size</th><th>Good for</th></tr>
<tr><td>Cookies</td><td>small strings, sent to the server</td><td>about 4 KB each</td><td>login sessions</td></tr>
<tr><td>localStorage</td><td>strings, synchronous</td><td>about 5 MB</td><td>small settings</td></tr>
<tr><td><b>IndexedDB</b></td><td>objects, Dates, Maps, Blobs, with indexes</td><td>a large share of free disk</td><td>app data, offline queues</td></tr>
<tr><td><b>Cache API</b></td><td>Request and Response pairs</td><td>same quota</td><td>files and API answers</td></tr>
<tr><td>Origin Private File System</td><td>real files, fast access in workers</td><td>same quota</td><td>editors, SQLite in the browser</td></tr></table></div>
<p>Read the table like a house. Cookies are a note that you carry with you on every visit to the authority, tiny, and shown each time. <code>localStorage</code> is a pinboard in the hall: quickly done, only text, and while someone is pinning something up nobody gets past. IndexedDB is the storeroom with shelves. The Cache API is a rack for complete answers from the network. And the last one is a room for real files, for example for a video editor.</p>
<p>You know the first two from {{ch:js-dom-browser}}. This chapter is about the storeroom, the rack, and the service worker who runs between them.</p>
[[estimate]]
<p><code>estimate()</code> tells you how much space your site has used and how much it may use. The values are rough on purpose, so that nobody can recognise a person by them.</p>
<p>The second call is just as important. Normally the browser may throw your data away if the disk is getting full, like a landlord who clears out a cellar. With <code>persist()</code> you ask him to leave yours alone. He may say no. That is why nothing that exists nowhere else should lie only in the browser for long.</p>
<p class="key">Offline first means: show saved data, let people go on working, and send later. For this the browser has a real store, not only cookies and localStorage.</p>
''', qa=['Playwright'], qa_why='Offline behaviour is a feature, so it needs tests for losing and regaining the network.',
        kw=['offline first', 'progressive web app', 'PWA', 'storage options', 'IndexedDB', 'Cache API', 'OPFS', 'Origin Private File System', 'storage quota', 'navigator.storage.estimate', 'persist']),
    part('idb', '🗄️', 'IndexedDB: a database inside the browser', '''
<h3>The cloakroom with numbered hooks</h3>
<p>Behind the counter of a cloakroom there are hooks, each with a number. If you give the number, you get your coat at once. But sometimes somebody asks for all the blue umbrellas. Without help the attendant would have to go past every hook. So she keeps a second list, sorted by colour, with the numbers of the hooks beside each one.</p>
<p><b>IndexedDB</b> is built like that. An <b>object store</b> is the row of hooks. Each record has a <b>key</b>, the number. And an <b>index</b> is the second list, with which you can search by another property.</p>
<p>Then there is the <b>transaction</b>. When you hand in a coat and a bag, either both are hung up and entered or neither. If the light goes out in the middle, there is no coat without a number. In a transaction all steps belong together. Either every one counts or none.</p>
[[idb]]
<p>The first line loads a replica, since Node.js has no IndexedDB. In the browser you leave it out, and the rest stays the same.</p>
<p><code>onupgradeneeded</code> runs when the database is new. Only here may you create stores and indexes. The key of an order is its <code>id</code>, and the index <code>byStatus</code> makes it possible to search by status.</p>
<p>Three orders are saved. Notice what is inside them: a real <code>Date</code> and a <code>Map</code>. JSON would have turned the date into text and the map into an empty object. IndexedDB uses the <b>structured clone</b>, a way of copying that knows such things. The output confirms it: the date is still a date, and the map still knows its two pens.</p>
<p>The search for &ldquo;paid&rdquo; goes through the index and finds two orders. The database does not look at the third one at all.</p>
<p>The interface itself is old. It reports with events, <code>onsuccess</code> and <code>onerror</code>, from a time before promises. The little helper <code>ask</code> at the top turns each request into a promise, and then <code>await</code> works. Many projects use the tiny library idb for this.</p>
<p>There is one rule that nearly everybody trips over at the beginning. A transaction closes by itself as soon as it has nothing left to do. If you wait for a network answer with <code>await fetch(…)</code> in the middle of it, it is closed when you come back. So fetch first and then open the transaction.</p>
<p class="key">IndexedDB stores real objects under a key, finds them through indexes and bundles steps into transactions. Do not wait for the network inside a transaction.</p>
''', qa=True, qa_why='Tests often need to seed or inspect IndexedDB, for example to check that an offline order really was saved.',
        kw=['IndexedDB', 'indexedDB.open', 'object store', 'keyPath', 'createIndex', 'transaction', 'readwrite', 'getAll', 'structured clone', 'onupgradeneeded', 'fake-indexeddb', 'idb library']),
    part('versions', '🔢', 'Versions and migrations', '''
<h3>The recipe folder with supplements</h3>
<p>A cooking school sends its pupils a folder. Every few months there is a supplement with instructions: &ldquo;Supplement 2: put a register at the front. Supplement 3: add a section for bread.&rdquo; Some pupils put in each supplement as it comes. Others are travelling and find three envelopes at once when they get home. They open them in order, 2, then 3, then 4. At the end all folders look the same.</p>
<p>An app has the same problem with its store. In January you publish the first version. In March you add an index, in June a second store. In September somebody opens your app who was last there in February. On her phone lies the store of version 1, with her data in it. You cannot reach that phone. Your program has to bring the store up to date by itself, without losing anything.</p>
[[upgrade]]
<p>For this IndexedDB has a <b>version number</b>. If the page asks for a higher one than exists, <code>onupgradeneeded</code> runs and says from where to where. In the program the envelopes lie in <code>steps</code>: 1, 2 and 3. The loop starts at the old version plus one and goes to the new one.</p>
<p>In the first call the database is new. The step from 0 to 1 is made. In the second call somebody jumps from 1 straight to 3, and the output shows that both missing steps run, in the right order. At the end there are two stores and an index.</p>
<p>The most important rule is not in the code: never change an envelope that has already been sent. If you improve step 2 afterwards, those who already have it will never run it again. Improvements go into a new step.</p>
<div class="warn">A tab that still has the old version open blocks the upgrade. Listen for <code>onversionchange</code> in old tabs and close the database there, or the new tab waits forever.</div>
<p>The warning is about people who leave tabs open for weeks. The old tab holds the store in its old form, and the new one cannot rebuild it as long as somebody is standing inside. So the old one has to listen for the request and let go.</p>
<p class="key">One step for each version, never changed afterwards, and all the missing steps in order. Then every old copy catches up, however long the user has been away.</p>
<p>For testers this is a rewarding field. Hardly anyone tests the jump from an old version, because developers always have a fresh browser. Keep a filled database from each release and open it with the new one.</p>
''', kw=['database version', 'migration', 'oldVersion', 'newVersion', 'schema upgrade', 'onversionchange', 'blocked upgrade']),
    part('sw', '🛰️', 'Service workers and the Cache API', '''
<h3>The porter in the lodge</h3>
<p>At the entrance of a big house sits a porter. Whoever wants something comes past him. If a visitor asks for the opening hours, he takes the sheet from his drawer and nobody has to go upstairs. If someone wants today&rsquo;s room plan, he telephones the office. If nobody answers, he says: &ldquo;I still have yesterday&rsquo;s here.&rdquo;</p>
<p>A <b>service worker</b> is this porter. He is a script of his own that sits between your page and the network. Every request of the page passes him, and he decides: from the drawer, from the network, or first one and then the other. He runs separately from the page and may be called on even when the page is closed. Because he sees everything, he is allowed only on secure connections with HTTPS, and on your own computer.</p>
<div class="viz" data-viz="flow" data-k="swlife"></div>
<p>The animation shows his career. The page registers him. In <code>install</code> he fills his drawer with everything that the app needs to start. Then he may have to wait, for as long as the old porter is still on duty, he does not simply push him out of the chair. In <code>activate</code> he takes over and clears out what his predecessor left behind. Only then does he answer requests, in <code>fetch</code>.</p>
<p>This waiting is the reason for a sentence that every web developer has said at some time: &ldquo;I have changed it, but I still see the old one.&rdquo;</p>
<h3>What is in the drawer</h3>
<p>The drawer is called the <b>Cache API</b>. It keeps pairs: this request, this answer.</p>
[[cacheapi]]
<p>The program rebuilds the idea with a <code>Map</code>. The interesting part is <code>clone()</code>. The body of an answer is like an apple. Once eaten, it is gone. If the porter gives the apple to the visitor, he has none for the drawer. So he makes a second one first. The last line shows what happens otherwise: the second reading fails with a <code>TypeError</code>.</p>
<h3>Which comes first</h3>
<p>Now the porter needs a rule for each kind of question. These rules are called <b>caching strategies</b>.</p>
<div class="viz" data-viz="jsswcache"></div>
<p>In this animation you choose one of the four strategies, decide whether the cache already has the file, and switch the network on or off. Then you follow one request. Try &ldquo;Network first&rdquo; with &ldquo;Offline&rdquo; and &ldquo;Cache has it&rdquo;: the way leads to the network, comes back empty and then goes to the cache. Then set it to &ldquo;Cache is empty&rdquo;, and you will see the case in which nothing helps any more. &ldquo;Network only&rdquo; with &ldquo;Offline&rdquo; gives an error page, and that is right. A payment must never be answered from a drawer.</p>
<div class="tw"><table class="jt"><tr><th>Strategy</th><th>How</th><th>Use for</th></tr>
<tr><td>Cache first</td><td>cache, and the network only if missing</td><td>app shell, fonts, versioned files</td></tr>
<tr><td>Network first</td><td>network, and the cache if it fails</td><td>menus, prices, news</td></tr>
<tr><td>Stale while revalidate</td><td>cache now, update it in the background</td><td>avatars, product images</td></tr>
<tr><td>Network only</td><td>never cached</td><td>payments, logins, POST requests</td></tr></table></div>
<p>The table says which one suits what. Ask yourself with each kind of data: how bad is it if somebody sees an old version. With a font it does not matter. With a product picture hardly. With a price it does. With an account balance it is unacceptable, unless it says beside it how old it is.</p>
<p class="key">The service worker answers each request from the cache or from the network. Choose the strategy for each kind of data by asking how much harm an old answer would do.</p>
''', qa=['Playwright'], qa_why='Service workers change what the network sees, so tests must know which requests the worker answers.',
        kw=['service worker', 'register', 'install event', 'activate event', 'fetch event', 'respondWith', 'Cache API', 'caches.open', 'cache.addAll', 'caches.match', 'Response.clone', 'cache first', 'network first', 'stale while revalidate', 'HTTPS only']),
    part('test', '🧪', 'Testing offline for real', '''
<h3>Pulling the plug</h3>
<p>A hospital has an emergency generator. That it is standing in the cellar says little. That is why somebody switches off the mains once a month and looks at whether the lights stay on. Only then do you know.</p>
<p>It is the same with offline mode. Everything can look right in the code, and still the page stays white, because one file was forgotten in the drawer.</p>
[[offline]]
<p>The app consists of a page and a list of three dishes. The worker puts <code>/</code> and <code>/app.js</code> into the drawer during <code>install</code>. For <code>/menu.json</code> he goes to the network first, and lays a copy aside each time. If the network fails, he takes the copy and adds a note that it is a saved one. For everything else he looks in the drawer first.</p>
<p>The test then goes step by step. Open the page. Wait until the worker is ready. Load again, because only now does he sit in the lodge. On the very first visit the page had already been let in before he arrived. Then the plug is pulled with <code>setOffline(true)</code>, and the page is loaded once more. The heading must be there, and the line of text must say honestly that this is a saved copy.</p>
<p>At the end the test prints what is in the drawer: three entries. <code>/menu.json</code> is one of them, although nobody put it there during the installation. It came in with the second visit.</p>
<p>A small technical detail is in the command. Playwright&rsquo;s switch normally reaches only the page and not the worker. The long variable in front makes sure that the worker is cut off as well. Without it the test would pass for the wrong reason, as the worker would happily fetch fresh data. You see how important it is to ask whether a test could fail at all.</p>
<div class="qa-box">Offline test ideas: open the app offline after the first visit, submit a form offline and check it is queued, go back online and check it is sent exactly once, ship a new version and check the old cache is deleted, and fill the storage close to its quota.</div>
<p class="key">Test offline for real: visit once, let the worker take over, cut the connection, load again. Check that the page says honestly that it is showing saved data.</p>
''', qa=['Playwright'], qa_why='Playwright can switch a browser offline, watch service worker traffic and read caches from the page.',
        kw=['offline test', 'context.setOffline', 'Playwright', 'service worker test', 'PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS', 'navigator.serviceWorker.ready', 'cache inspection']),
    part('pwa', '📱', 'Installable apps and safe updates', '''
<h3>A sign on your own door</h3>
<p>A tailor has been working in the back room of another shop. Customers find him if they know that he is there. One day he gets a sign, a bell and a door of his own to the street. He does the same work as before. But now people go directly to him.</p>
<p>A website can get such a door. A <b>progressive web app</b>, PWA for short, is a site that can be installed. It then has an icon among the other apps and opens in its own window without the address bar. No shop for apps is needed for this.</p>
[[manifest]]
<p>The file <code>manifest.json</code> is the sign. It says what the app is called, which short name goes under the icon, which page it starts with and which colours it has. <code>"standalone"</code> means its own window. The icon with <code>"maskable"</code> has enough margin so that the phone can cut it round or square. In addition the site has to come over HTTPS. A service worker is what makes it useful without a network, and some browsers have made it a condition for installing.</p>
<h3>The new edition is at the door</h3>
<p>Now for the most delicate part. You publish a new version. The browser notices as soon as a single byte in <code>sw.js</code> is different, and it fetches the new porter. He waits. If you push him into the chair by force while somebody is filling in a long form, the page may suddenly be made up half of old files and half of new ones.</p>
[[update]]
<p>The better way is a polite one. The page listens for whether a new worker is ready. Then it shows a bar: &ldquo;A new version is ready.&rdquo; Only when the person clicks does the page send the message &ldquo;skip-waiting&rdquo; to the worker. He takes over, the page notices the change and loads once.</p>
<p>The condition with <code>controller</code> has a purpose. On the very first visit there is no old worker, and it would be silly to talk about a new version there.</p>
<div class="warn">Two classic mistakes: caching <code>sw.js</code> itself with a long HTTP cache time, so updates arrive late, and caching API answers that hold personal data on shared computers. Version your cache names and delete old ones in <code>activate</code>.</div>
<p class="key">With HTTPS, a manifest and icons a site can be installed. Let new versions wait until the user agrees, and give each version of the cache its own name.</p>
<p>The second warning deserves some thought. In a library, a school or an internet café many people use the same browser. Whatever is lying in the drawer is still there after the first one has gone home. Personal data does not belong there, or it must be cleared when logging out.</p>
''', kw=['web app manifest', 'manifest.json', 'installable', 'display standalone', 'icons', 'maskable', 'service worker update', 'skipWaiting', 'controllerchange', 'update banner', 'cache versioning']),
    part('scenario', '🎬', 'Real world scenario: a field sales app in low signal areas', '''
<h3>The letter tray in the ship&rsquo;s cabin</h3>
<p>On a ship that is at sea for weeks, the crew write letters home. They put them into a tray in the captain&rsquo;s cabin. In the next harbour the captain takes them out, one after the other, and hands them in at the post office. A letter leaves the tray only when the post office has accepted it. If the counter closes in the middle, the rest stay in the tray for the next harbour.</p>
<div class="scenario"><b>The situation</b>Sales staff visit small shops in towns and villages and take orders on their phones. The signal drops between shops, and no order may ever be lost or sent twice.</div>
<p>This tray is called an <b>outbox</b>. Everything that is to go to the server lies there first, safely stored in IndexedDB. Not in a variable, because that would be gone if the phone&rsquo;s battery died.</p>
<div class="viz" data-viz="jsoutbox"></div>
<p>In the animation you write one event on each line. A name is an order, and the words <code>offline</code>, <code>online</code> and <code>fail</code> change the connection. Press Play and watch the two columns, the outbox and the server. With <code>fail</code> the next attempt to send goes wrong, as happens with a weak signal. The order then stays where it is. Write <code>fail</code> directly before <code>online</code> and see how the emptying stops at the first order, so that the sequence is kept.</p>
[[outbox]]
<p><code>placeOrder</code> first tries to send. If that fails, the order goes into the outbox. <code>flush</code> is called when the signal is back. It fetches the list of all keys and takes one order after the other: read, send, and delete only after that. You see that three separate transactions are opened. That is on purpose, since in between there is the network, and no transaction waits that long.</p>
<p>The order of sending and deleting is the heart of it. If you deleted first and the sending then failed, the order would be lost. The other way round it may be sent twice, for example if the answer from the server gets lost on the way. This is the lesser evil, for something can be done about it. Every order gets a number on the phone, with <code>crypto.randomUUID()</code>. If the server receives a number it already has, it nods and does nothing.</p>
<h3>A second example: the vaccination round in the Pamir</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zarina and Daler travel from village to village in the Pamir mountains with a cool box. In every village they vaccinate children and enter each one: name, year of birth, vaccine, batch. There is no signal in most of the valleys, sometimes for three days.</p>
<p>The first app they were given is a normal website. In the second village it shows nothing but the message that there is no connection. They write everything on paper and type it in at the weekend, 212 entries. Eleven have two digits of the batch number the wrong way round.</p>
<p>The next version keeps a tray. Each entry gets its own number on the phone and goes into IndexedDB. At the top of the screen there is now always one line: &ldquo;38 entries waiting, last sent on Tuesday at 14:10.&rdquo; Daler had insisted on it. He wants to see what is safe and what is not.</p>
<p>On the pass there is signal for five minutes. The app starts sending. At entry 21 the connection breaks off. Twenty have gone, the 21st has arrived at the server, but the confirmation did not come back. The app does not know this. It keeps it. In the evening it sends it again, and the server recognises the number. In the register there are 38 children, not 39.</p>
<p>In the third week a new version of the app appears. It would have loaded by itself in the middle of an entry. Instead there is a bar at the bottom: &ldquo;New version ready.&rdquo; Zarina finishes with the child, closes the box and taps on it.</p>
<h3>A wrong belief: offline is a special case for later</h3>
<p>It is tempting to build the app first and to add offline at the end. That rarely works well. Whether an entry goes straight to the server or first to a tray decides how the whole app is built: who gives out the numbers, what the screen shows, how conflicts are solved. Those who start with the tray get more than just offline. The app also feels faster, for it no longer waits for an answer after each click.</p>
<p class="key">Save first, then send, and delete only after confirmation. Give each entry its own number, so that sending it twice does no harm.</p>
<h3>What you should take with you</h3>
<p>A folded map in the jacket is worth more than the best website without a signal. IndexedDB is the store, with numbered hooks and second lists. Version steps bring old copies up to date. The service worker is the porter who decides between drawer and telephone. New porters wait politely. What has to go out lies in a tray until it has been confirmed. And the screen says honestly how old something is.</p>
<p>Something for today: open an app you use every day, switch your phone to flight mode and write down what still works, what is lost and what the app tells you about it. Then do the same with a form in one of your own projects.</p>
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
