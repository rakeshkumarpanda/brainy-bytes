# Chapter: Express 5 done properly. It starts where js-http-node stopped (one small Express app) and goes to the level a
# senior engineer needs: middleware order and next(), routers and the Express 5 path syntax, native async errors,
# zod validation, one error handler that speaks RFC 9457 problem details, a real lab, and two real advisories.
# Every server below is started at build time on a real port, real requests are sent, and the real output is shown.
from kit import part, run, show, say, quiz, calc, ex, panel, srv

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

PKG = '{\n  "type": "module",\n  "dependencies": { "express": "5.3.0", "zod": "4.6.7" }\n}'

CALL = r'''
// A tiny client: send one request, print the status and the body on one line
export async function call(method, path, { body, headers = {} } = {}) {
  const res = await fetch(process.env.BASE + path, {
    method,
    headers: body === undefined ? headers : { "content-type": "application/json", ...headers },
    body: body === undefined ? undefined : typeof body === "string" ? body : JSON.stringify(body),
  });
  const text = await res.text();
  console.log(`${method} ${path}`.padEnd(34), res.status, text);
  return res;
}
'''

CODES = {
    'order': srv({'package.json': PKG, 'http.mjs': CALL, 'server.mjs': r'''
import express from "express";

const app = express();

// 1. Runs for every request, because it is registered first
app.use((req, res, next) => {
  console.log("logger  ", req.method, req.url);
  res.on("finish", () => console.log("finished", res.statusCode, req.method, req.url));
  next();                                   // hand the request to the next station
});

// 2. A public route registered BEFORE the key check, so the check never sees it
app.get("/menu", (req, res) => {
  console.log("handler  /menu");
  res.json(["dosa", "idli", "vada"]);
});

// 3. A middleware that can stop the chain
function requireKey(req, res, next) {
  if (req.get("x-api-key") !== "kitchen-key") {
    console.log("auth     stop: no key");
    return res.status(401).json({ error: "missing or wrong API key" });   // no next(): the chain ends here
  }
  console.log("auth     ok");
  next();
}
app.use("/orders", requireKey);             // only paths that start with /orders

app.post("/orders", express.json(), (req, res) => {
  console.log("handler  POST /orders", req.body);
  res.status(201).json({ id: 1, ...req.body });
});

app.listen(Number(process.env.PORT ?? 3000), () => console.log("listening"));
''', 'client.mjs': r'''
import { call } from "./http.mjs";

await call("GET", "/menu");
await call("POST", "/orders", { body: { dish: "dosa" } });
await call("POST", "/orders", { body: { dish: "dosa" }, headers: { "x-api-key": "kitchen-key" } });
'''}, 'Middleware runs in the order it is registered', start='node server.mjs', client='node client.mjs', log=True,
        show=['server.mjs', 'client.mjs', 'http.mjs']),

    'routers': srv({'package.json': PKG, 'http.mjs': CALL, 'menu.mjs': r'''
import { Router } from "express";

// A router is a small app with its own middleware and routes, mounted under a path
export const menu = Router();
const dishes = [{ id: 1, name: "Masala dosa", veg: true }, { id: 2, name: "Chicken 65", veg: false }];

menu.get("/", (req, res) => {
  const veg = req.query.veg === "true";
  res.json(veg ? dishes.filter(d => d.veg) : dishes);
});
menu.get("/:id", (req, res) => {
  const dish = dishes.find(d => d.id === Number(req.params.id));
  dish ? res.json(dish) : res.status(404).json({ error: "no such dish" });
});
''', 'orders.mjs': r'''
import { Router } from "express";

// mergeParams lets this router read :table from the path it is mounted on
export const orders = Router({ mergeParams: true });
orders.get("/", (req, res) => res.json({ table: req.params.table, orders: ["dosa", "coffee"] }));
''', 'server.mjs': r'''
import express from "express";
import { menu } from "./menu.mjs";
import { orders } from "./orders.mjs";

const app = express();
app.use("/api/menu", menu);
app.use("/api/tables/:table/orders", orders);

// Express 5 path syntax (path-to-regexp 8): a wildcard needs a name, braces make a part optional
app.get("/files/*filepath", (req, res) => res.json({ filepath: req.params.filepath }));
app.get("/report{.:format}", (req, res) => res.json({ format: req.params.format ?? "html" }));

// The Express 4 forms are rejected the moment the route is added
for (const old of ["/old/*", "/user/:id?"]) {
  try { app.get(old, (req, res) => res.end()); }
  catch (e) { console.log(`${old} -> ${e.constructor.name}: ${e.message.split(";")[0]}`); }
}

app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
import { call } from "./http.mjs";

await call("GET", "/api/menu?veg=true");
await call("GET", "/api/menu/2");
await call("GET", "/api/menu/9");
await call("GET", "/api/tables/7/orders");
await call("GET", "/files/2026/december/bill.pdf");
await call("GET", "/report.csv");
await call("GET", "/report");
'''}, 'Routers, mergeParams and the Express 5 path syntax', start='node server.mjs', client='node client.mjs', log=True,
        show=['menu.mjs', 'orders.mjs', 'server.mjs', 'client.mjs']),

    'async': srv({'package.json': PKG, 'http.mjs': CALL, 'server.mjs': r'''
import express from "express";

const app = express();
const users = new Map([["7", { id: "7", name: "Asha" }]]);
const findUser = async id => {                       // pretend this is a database call
  await new Promise(r => setTimeout(r, 5));
  if (id === "boom") throw new Error("database connection lost");
  return users.get(id);
};

// An async handler. In Express 5 a rejected promise goes to the error handler by itself.
app.get("/users/:id", async (req, res) => {
  const user = await findUser(req.params.id);
  if (!user) return res.status(404).json({ error: "no such user" });
  res.json(user);
});

// Callback style code still has to call next(err) by hand
app.get("/legacy", (req, res, next) => {
  setTimeout(() => next(new Error("timer failed")), 5);
});

// Error handlers have four arguments and come last
app.use((err, req, res, next) => {
  console.log("error handler caught:", err.message);
  res.status(500).json({ error: "something went wrong" });
});

app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
import { call } from "./http.mjs";

await call("GET", "/users/7");
await call("GET", "/users/8");
await call("GET", "/users/boom");
await call("GET", "/legacy");
await call("GET", "/users/7");     // the server is still alive
'''}, 'Async handlers: a rejected promise reaches the error handler', start='node server.mjs', client='node client.mjs', log=True,
        show=['server.mjs', 'client.mjs']),

    'validate': srv({'package.json': PKG, 'http.mjs': CALL, 'validate.mjs': r'''
import { z } from "zod";

// One middleware factory for body, query and params. Valid data lands in req.valid.
export const validate = schemas => (req, res, next) => {
  req.valid = {};
  const issues = [];
  for (const [part, schema] of Object.entries(schemas)) {
    const result = schema.safeParse(req[part] ?? {});
    if (result.success) req.valid[part] = result.data;
    else for (const i of result.error.issues) issues.push({ in: part, path: i.path.join("."), message: i.message });
  }
  if (issues.length) return res.status(400).json({ error: "invalid request", issues });
  next();
};
''', 'server.mjs': r'''
import express from "express";
import { z } from "zod";
import { validate } from "./validate.mjs";

const app = express();
app.use(express.json({ limit: "10kb" }));        // bodies bigger than 10 kB get 413

const NewOrder = z.object({
  dish: z.string().trim().min(2).max(40),
  qty: z.number().int().min(1).max(20),
  note: z.string().max(100).optional(),
}).strict();                                     // unknown fields are an error, not silently kept
const Paging = z.object({ page: z.coerce.number().int().min(1).default(1) });

app.post("/orders", validate({ body: NewOrder }), (req, res) => res.status(201).json(req.valid.body));
app.get("/orders", validate({ query: Paging }), (req, res) => res.json({ page: req.valid.query.page }));

app.get("/try-assign", (req, res) => {
  try { req.query = { page: 1 }; res.json({ ok: true }); }
  catch (e) { res.json({ error: e.message }); }  // Express 5 made req.query a getter
});

app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
import { call } from "./http.mjs";

await call("POST", "/orders", { body: { dish: "  Dosa ", qty: 2 } });
await call("POST", "/orders", { body: { dish: "D", qty: 0, admin: true } });
await call("GET", "/orders?page=3");
await call("GET", "/orders?page=-1");
await call("GET", "/orders");
await call("GET", "/try-assign");
await call("POST", "/orders", { body: "x".repeat(20000) });
'''}, 'Validation with zod at the edge of the app', start='node server.mjs', client='node client.mjs',
        show=['validate.mjs', 'server.mjs', 'client.mjs']),

    'errors': srv({'package.json': PKG, 'http.mjs': CALL, 'errors.mjs': r'''
// Errors that know their HTTP status. Anything else is a bug and becomes a 500.
export class HttpError extends Error {
  constructor(status, title, detail) { super(detail ?? title); this.status = status; this.title = title; }
}
export const notFound = what => new HttpError(404, "Not Found", `${what} was not found`);

// RFC 9457 problem details: one shape for every error the API returns
export function problemHandler(err, req, res, next) {
  if (res.headersSent) return next(err);                       // too late to change the response
  const known = err instanceof HttpError;
  const parse = err.type === "entity.parse.failed";             // bad JSON from express.json()
  const status = known ? err.status : parse ? 400 : 500;
  if (status >= 500) console.log(`[${req.id}] ${err.stack.split("\n").slice(0, 2).join(" | ")}`);
  res.status(status).type("application/problem+json").json({
    type: "about:blank",
    title: known ? err.title : parse ? "Bad Request" : "Internal Server Error",
    status,
    detail: known ? err.message : parse ? "The body is not valid JSON" : "Something went wrong. Quote the request id.",
    instance: req.originalUrl,
    requestId: req.id,
  });
}
''', 'server.mjs': r'''
import express from "express";
import { randomUUID } from "node:crypto";
import { notFound, problemHandler } from "./errors.mjs";

const app = express();
let n = 0;
app.use((req, res, next) => { req.id = req.get("x-request-id") ?? `req-${++n}`; res.set("x-request-id", req.id); next(); });
app.use(express.json());

app.get("/orders/:id", async (req, res) => {
  if (req.params.id !== "1") throw notFound(`Order ${req.params.id}`);
  res.json({ id: 1, dish: "dosa" });
});
app.post("/orders", (req, res) => res.status(201).json(req.body));
app.get("/bug", () => { const order = undefined; return order.total; });   // a real programming error

app.use((req, res, next) => next(notFound(`Route ${req.method} ${req.path}`)));   // 404 for every unknown path
app.use(problemHandler);                                                          // always the very last app.use

app.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
import { call } from "./http.mjs";

await call("GET", "/orders/1");
const r = await call("GET", "/orders/42");
console.log("content-type:", r.headers.get("content-type"));
await call("POST", "/orders", { body: '{"dish": "dosa",}' });
await call("GET", "/bug");
await call("DELETE", "/nothing-here");
'''}, 'One error handler for the whole API', start='node server.mjs', client='node client.mjs', log=True,
        show=['errors.mjs', 'server.mjs', 'client.mjs']),

    'lab': srv({'package.json': PKG, 'http.mjs': CALL, 'app.mjs': r'''
import express, { Router } from "express";
import { z } from "zod";

// The lab: a notes API. createApp() builds the app without listening, so tests can start it on any port.
export function createApp() {
  const app = express();
  const notes = new Map();
  let next = 1;
  app.use(express.json({ limit: "10kb" }));

  const Note = z.object({ title: z.string().trim().min(1).max(80), body: z.string().max(2000).default("") }).strict();
  const api = Router();
  api.get("/notes", (req, res) => res.json([...notes.values()]));
  api.post("/notes", (req, res) => {
    const parsed = Note.safeParse(req.body ?? {});
    if (!parsed.success) return res.status(400).json({ issues: parsed.error.issues.map(i => i.path.join(".") + ": " + i.message) });
    const note = { id: next++, ...parsed.data };
    notes.set(note.id, note);
    res.status(201).location(`/api/notes/${note.id}`).json(note);
  });
  api.get("/notes/:id", (req, res) => {
    const note = notes.get(Number(req.params.id));
    if (!note) throw Object.assign(new Error("note not found"), { status: 404 });
    res.json(note);
  });
  api.delete("/notes/:id", (req, res) => (notes.delete(Number(req.params.id)) ? res.sendStatus(204) : res.sendStatus(404)));
  app.use("/api", api);

  app.use((req, res) => res.status(404).json({ error: `no route ${req.method} ${req.path}` }));
  app.use((err, req, res, next) => res.status(err.status ?? 500).json({ error: err.status ? err.message : "internal error" }));
  return app;
}
''', 'server.mjs': r'''
import { createApp } from "./app.mjs";
createApp().listen(Number(process.env.PORT ?? 3000));
''', 'notes.test.mjs': r'''
import { test } from "node:test";
import assert from "node:assert/strict";

const url = path => process.env.BASE + path;
const post = body => fetch(url("/api/notes"), { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

test("creates a note and reads it back", async () => {
  const res = await post({ title: "  Buy milk  " });
  assert.equal(res.status, 201);
  const note = await res.json();
  assert.deepEqual(note, { id: 1, title: "Buy milk", body: "" });
  assert.equal(res.headers.get("location"), "/api/notes/1");
  assert.deepEqual(await (await fetch(url("/api/notes/1"))).json(), note);
});

test("rejects an empty title and unknown fields", async () => {
  const res = await post({ title: "", colour: "red" });
  assert.equal(res.status, 400);
  assert.equal((await res.json()).issues.length, 2);
});

test("unknown note and unknown route give 404 JSON", async () => {
  assert.equal((await fetch(url("/api/notes/99"))).status, 404);
  const res = await fetch(url("/api/nope"));
  assert.equal(res.status, 404);
  assert.match((await res.json()).error, /no route GET/);
});

test("delete is 204 once, then 404", async () => {
  assert.equal((await fetch(url("/api/notes/1"), { method: "DELETE" })).status, 204);
  assert.equal((await fetch(url("/api/notes/1"), { method: "DELETE" })).status, 404);
});
'''}, 'The lab, checked by real tests against the running server', start='node server.mjs', client='node --test --test-reporter=spec notes.test.mjs',
        show=['app.mjs', 'server.mjs', 'notes.test.mjs'], replace=[(r'\(\d+(\.\d+)?ms\)', '(… ms)'), (r'duration_ms [\d.]+', 'duration_ms …')]),

    'v4': show(r'''
// Express 4 code that changes in Express 5
app.get("/files/*", handler);              // Express 5: "/files/*filepath"
app.get("/user/:id?", handler);            // Express 5: "/user{/:id}"
app.del("/orders/:id", handler);           // Express 5: app.delete
res.json(order, 201);                      // Express 5: res.status(201).json(order)
res.send(404);                             // Express 5: res.sendStatus(404)
res.redirect("back");                      // Express 5: res.redirect(req.get("Referrer") || "/")
req.param("id");                           // Express 5: req.params.id, req.body.id or req.query.id
app.get("/u/:id", async (req, res) => {    // Express 4: a rejection here was never handled,
  res.json(await db.find(req.params.id));  //   the request hung until it timed out.
});                                        // Express 5: it reaches your error handler.
''', 'Express 4 habits and their Express 5 form', note='A migration checklist, not run here', result='Each line on the left stops working or changes meaning in Express 5. The comment shows the new form. The official migration guide lists every change, and the <code>@expressjs/codemod</code> package rewrites most of them for you.'),

    'setup': show(r'''
# Windows (PowerShell)
winget install Schniz.fnm
fnm install 26
# macOS
brew install fnm
fnm install 26
# Linux
curl -fsSL https://fnm.vercel.app/install | bash
fnm install 26

# every system, in a new folder
node -v                                   # v26 or newer (Express 5 needs 18 or newer)
npm init -y
npm pkg set type=module                   # use import and export in .js and .mjs files
npm install express@5.3.0 zod@4.6.7
node --watch server.mjs                   # restarts the server when you save a file
''', 'Install Node.js, Express 5 and zod', lang='bash', note='Commands to type on your own computer',
        result='fnm installs and switches Node.js versions on all three systems. The official installer from nodejs.org works too. After npm install, the folder has node_modules and a package-lock.json that pins every version.'),
}

LANES = {
    'async': {'t': 'One rejected promise in Express 4 and in Express 5',
              'code': 'app.get("/users/:id", async (req, res) => {\n  const user = await findUser(req.params.id);\n  res.json(user);\n});\napp.use((err, req, res, next) => {\n  res.status(500).json({ error: "something went wrong" });\n});',
              'lanes': ['Request', 'Promise', 'Express 4', 'Express 5'], 'tone': [1, 2, 5, 4],
              'steps': [
                  {'l': 1, 'v': [['GET /users/boom'], [], [], []], 'm': 'A request arrives. The async handler starts and returns a promise straight away.'},
                  {'l': 2, 'v': [['GET /users/boom'], ['pending'], [], []], 'm': 'The handler waits for the database. The promise is pending.'},
                  {'l': 2, 'v': [['GET /users/boom'], ['rejected: connection lost'], ['nobody listens'], ['router sees the rejection']], 'm': 'The database call fails and the promise rejects. Express 4 never looked at the promise. Express 5 attaches a catch to it.'},
                  {'l': 5, 'v': [['GET /users/boom'], ['rejected: connection lost'], ['request hangs', 'unhandledRejection'], ['next(err)', 'error handler runs']], 'm': 'Express 4 leaves the client waiting until a timeout, and Node.js reports an unhandled rejection. Express 5 calls next(err) for you.'},
                  {'l': 6, 'v': [['GET /users/boom'], ['done'], ['no response', 'process may exit'], ['500 JSON sent']], 'm': 'In Express 5 the client gets a clean 500 answer and the server keeps serving. In Express 4 you had to wrap every handler yourself.'}]},
}

DG = {
    'tree': {'t': 'How one Express app is put together', 'w': 900, 'h': 330, 'mw': 640,
             'n': [['app', 360, 20, 180, 56, 'app', {'c': 1, 'sub': 'express()'}],
                   ['mw', 40, 120, 220, 60, 'App middleware', {'c': 2, 'sub': 'request id, json, logger'}],
                   ['menu', 340, 120, 220, 60, 'Router /api/menu', {'c': 3, 'sub': 'GET /, GET /:id'}],
                   ['orders', 640, 120, 230, 60, 'Router /api/tables/:table', {'c': 3, 'sub': 'mergeParams: true'}],
                   ['nf', 190, 240, 220, 60, '404 handler', {'c': 5, 'sub': 'no route matched'}],
                   ['err', 490, 240, 230, 60, 'Error handler', {'c': 4, 'sub': '(err, req, res, next)'}]],
             'e': [['app', 'mw', {'id': 't1'}], ['app', 'menu', {'id': 't2'}], ['app', 'orders', {'id': 't3'}], ['menu', 'nf', {'id': 't4', 'd': 1}], ['menu', 'err', {'id': 't5', 'd': 1}], ['orders', 'err', {'id': 't6', 'd': 1}]],
             'st': [[['app'], 'The app is the front door. Everything below hangs from it in the order it was registered.'],
                    [['mw', 't1'], 'App wide middleware comes first: a request id, the JSON body parser, a logger. Every request passes through it.'],
                    [['menu', 't2'], 'Routers group related routes. The menu router knows nothing about the path it is mounted on.'],
                    [['orders', 't3'], 'A router mounted on a path with a parameter needs mergeParams to read :table.'],
                    [['nf', 't4'], 'When no route answered, the 404 middleware turns the request into a clean JSON error.'],
                    [['err', 't5', 't6'], 'Any error from any layer jumps over the normal middleware straight to the error handler, which is always last.']]},
}

PARTS = [
    part('beyond', '🍽️', 'From one small app to a real service', '''
<p>Think of a restaurant kitchen. An order ticket comes in. The person at the door checks the table number, a cook reads the ticket, another cook plates the food, and a waiter carries it out. Each station does one job and then passes the ticket on. If something burns, the ticket goes straight to the head chef, who decides what to tell the customer.</p>
<p><b>Express</b> works exactly like that. A request is the ticket. <b>Middleware</b> functions are the stations. The <b>route handler</b> cooks the answer. The <b>error handler</b> is the head chef. In {{ch:js-http-node}} you built one small Express app with a few routes. This chapter turns that into a service a team can trust: middleware in the right order, routers that keep big apps tidy, async code that cannot hang a request, input that is checked before it is used, and one error format for the whole API.</p>
<div class="viz" data-viz="flow" data-k="tree"></div>
<div class="tw"><table class="jt"><tr><th>Release</th><th>Date (npm)</th><th>What it meant</th></tr>
<tr><td>Express 5.0.0</td><td>10 September 2024</td><td>the first major version in ten years: async errors, a safer router, old APIs removed</td></tr>
<tr><td>Express 5.1.0</td><td>31 March 2025</td><td>Express 5 became the <code>latest</code> tag on npm, so <code>npm install express</code> gives version 5</td></tr>
<tr><td>Express 5.3.0</td><td>9 October 2026</td><td>the version this chapter runs, with fixes in <code>qs</code>, <code>body-parser</code> and <code>proxy-addr</code></td></tr></table></div>
<p>Express 5 needs Node.js 18 or newer. Every server on this page is started for real when the page is built, real HTTP requests are sent to it, and the output you see is what it printed.</p>
''', kw=['Express 5', 'Express', 'Node.js server', 'middleware', 'route handler', 'error handler', 'Express release history']),

    part('setup', '💻', 'Set up Express 5 on Windows, macOS and Linux', '''
<p>You need Node.js, a folder for the project and two packages. A version manager such as <b>fnm</b> lets you install the exact Node.js version a project needs, and switch back later.</p>
[[setup]]
<div class="note">Pin exact versions, as above, while you learn. A teammate who runs <code>npm ci</code> then gets the same Express as you, because <code>package-lock.json</code> records every package down the tree.</div>
''', kw=['install Express', 'npm install express', 'fnm', 'Node.js version', 'package-lock.json', 'node --watch', 'type module']),

    part('middleware', '🍳', 'Middleware and next(): the stations of the kitchen', '''
<p>A middleware is a function <code>(req, res, next)</code>. It can read or change the request, answer it, or call <code>next()</code> to pass it on. Express keeps one list of middleware and routes, in the exact order you register them, and walks down that list for every request.</p>
<p>Three rules follow from that list. A route registered <b>before</b> a middleware never meets it, so <code>/menu</code> below is public. A middleware that answers and does not call <code>next()</code> ends the chain, which is how the key check stops the first order. A path given to <code>app.use("/orders", fn)</code> limits the middleware to paths that start with <code>/orders</code>.</p>
[[order]]
<div class="viz" data-viz="jsmw"></div>
<p>Read the server log from top to bottom and you see the walk down the list. The <code>finish</code> event fires after the response has been sent, which is the right place for an access log line with the status code.</p>
<p>One line looks odd: <code>finished 401 POST /</code>. Inside <code>app.use("/orders", fn)</code> Express strips the mount path from <code>req.url</code>, and the key check answered while the path was still stripped. Access logs should print <code>req.originalUrl</code>, which never changes.</p>
<div class="note">Call <code>next()</code> once, or answer once. Doing both, or calling <code>next()</code> twice, gives the famous <code>ERR_HTTP_HEADERS_SENT</code> error, because two stations try to send the same plate.</div>
''', qa=True, qa_why='Testers who know the middleware order can predict which requests skip auth or logging, and can write a test that proves a route is protected.',
        kw=['middleware', 'next()', 'middleware order', 'app.use', 'res.on finish', 'ERR_HTTP_HEADERS_SENT', 'API key check', '401']),

    part('routers', '🗂️', 'Routers and the Express 5 path syntax', '''
<p>One file with fifty routes is hard to read. <code>express.Router()</code> makes a mini app with its own routes and middleware, and <code>app.use(path, router)</code> mounts it. The router does not know where it is mounted, so the same menu router could live under <code>/api/menu</code> or <code>/v2/menu</code>. A router mounted on a path with a parameter, such as <code>/api/tables/:table/orders</code>, needs <code>mergeParams: true</code> to see <code>:table</code>.</p>
<p>Express 5 moved to version 8 of <b>path-to-regexp</b>, the library that turns a path pattern into a matcher. The rules became stricter on purpose. A wildcard must have a name (<code>/*filepath</code>), and it gives you an array of the path segments. An optional part is written in braces (<code>{.:format}</code>). The old <code>?</code> and an unnamed <code>*</code> are rejected as soon as the route is added, so you find the problem at start up, not in production.</p>
[[routers]]
<p>The rejected patterns are a feature. Inline regular expressions inside paths are gone too, because they were the source of the slow pattern advisory described in the incidents part below.</p>
''', qa=True, qa_why='Path syntax decides which URLs a server answers. Tests for wildcard and optional paths catch routes that silently stopped matching after an upgrade.',
        kw=['express.Router', 'Router', 'mergeParams', 'route parameters', 'req.params', 'path-to-regexp 8', 'wildcard *splat', 'optional parameter braces', 'Express 5 routing']),

    part('async-errors', '⚡', 'Async handlers and native error handling', '''
<p>Most handlers wait for something: a database, a file, another API. With <code>async</code> functions the code reads top to bottom. The danger is a <b>rejected promise</b>. Express 4 called your handler and ignored the promise it returned. When the promise failed, nobody was listening, so the request hung until the client gave up, and Node.js printed an unhandled rejection that could stop the process.</p>
<p>Express 5 looks at the value your handler returns. If it is a promise that rejects, the router calls <code>next(err)</code> for you. That removes the need for wrappers such as <code>express-async-handler</code> or a <code>try</code> and <code>catch</code> in every route.</p>
[[async]]
<div class="viz" data-viz="lanes" data-k="async"></div>
<p>Two cases still need care. Callback code, such as a timer or an old library, runs after the handler has returned, so it must call <code>next(err)</code> itself, as <code>/legacy</code> does. A promise you start and do not <code>await</code> (fire and forget) is invisible to Express, so give it its own <code>.catch()</code>.</p>
''', kw=['async await', 'async handler', 'rejected promise', 'unhandled rejection', 'next(err)', 'Express 5 async errors', 'express-async-handler']),

    part('validate', '🛂', 'Validate every request with zod', '''
<p>A request is a letter from a stranger. Before your code trusts a field, check its type, its size and that nothing extra came along. <b>zod</b> describes the shape once, then <code>safeParse</code> either returns clean data or a list of issues. Cleaning matters as much as checking: <code>trim()</code> turns <code>"  Dosa "</code> into <code>"Dosa"</code>, and <code>z.coerce.number()</code> turns the text <code>"3"</code> from the query string into the number 3.</p>
[[validate]]
<p>Four details in that output are worth a second look. <code>.strict()</code> refuses the unknown <code>admin</code> field instead of quietly passing it to the database, which is how mass assignment bugs start. The default page of 1 comes from the schema. In Express 5 <code>req.query</code> is a getter, so assigning to it throws, and the clean values go into <code>req.valid</code> instead. The body limit turns a 20 kB body into a 413 before any of your code runs. That 413 came back as an HTML page from the built in Express error handler, because this app has no handler of its own yet. The next part fixes that.</p>
<div class="note">Validation belongs at the edge, in middleware, so handlers only ever see data that is already correct. The same zod schema can also give you a TypeScript type with <code>z.infer</code> and an OpenAPI description, which the NestJS chapters use.</div>
''', qa=True, qa_why='Boundary values, wrong types, unknown fields and oversized bodies are the first API tests to write. This part shows the exact answers to expect.',
        kw=['zod', 'validation', 'safeParse', 'z.coerce', 'strict schema', 'mass assignment', 'req.query getter', 'express.json limit', '413 Payload Too Large', '400 Bad Request']),

    part('errors', '🚑', 'One error handler and problem details', '''
<p>Clients should never guess what went wrong. <b>RFC 9457</b> (problem details for HTTP APIs) gives one JSON shape for every error: <code>type</code>, <code>title</code>, <code>status</code>, <code>detail</code> and <code>instance</code>, sent with the media type <code>application/problem+json</code>. One error handler at the end of the app produces it for every route.</p>
[[errors]]
<p>The handler sorts errors into two kinds. <b>Expected</b> errors, such as a missing order, carry their own status and a message that is safe to show. <b>Unexpected</b> errors, such as the <code>TypeError</code> from <code>/bug</code>, are bugs: the client gets a plain 500 with a request id, and only the server log holds the stack trace. Leaking a stack to the client tells an attacker your file layout and library versions.</p>
<ul><li>The 404 middleware comes after every route and before the error handler.</li>
<li><code>if (res.headersSent) return next(err)</code> hands over to Express when half a response is already on the wire, so the connection is closed instead of sending a second answer.</li>
<li>Bad JSON from <code>express.json()</code> arrives as an error with <code>type: "entity.parse.failed"</code> and status 400.</li></ul>
''', qa=True, qa_why='A single error shape lets API tests assert the same fields for every failure, and checking that no stack trace leaks is a standard security test.',
        kw=['error handler', 'RFC 9457', 'problem details', 'application/problem+json', '404 handler', 'headersSent', 'request id', 'stack trace leak', 'entity.parse.failed']),

    part('upgrade', '⬆️', 'Moving an Express 4 app to Express 5', '''
<p>Most Express 4 apps move in an afternoon. The big wins are async errors and the safer router. The changes that break old code are small and easy to search for.</p>
[[v4]]
<div class="tw"><table class="jt"><tr><th>Area</th><th>Express 4</th><th>Express 5</th></tr>
<tr><td>Body without a parser</td><td><code>req.body</code> was <code>{}</code></td><td><code>req.body</code> is <code>undefined</code></td></tr>
<tr><td>Query parser</td><td>extended (nested objects)</td><td>simple by default, <code>app.set("query parser", "extended")</code> to change</td></tr>
<tr><td>Status codes</td><td>any number was accepted</td><td><code>res.status()</code> throws for codes outside 100 to 999</td></tr>
<tr><td>URL encoded bodies</td><td><code>extended: true</code> by default</td><td><code>extended: false</code> by default</td></tr>
<tr><td>Node.js</td><td>0.10 and newer</td><td>18 and newer</td></tr></table></div>
<p>A safe order: upgrade on a branch, run the codemods, fix the path patterns that now throw at start up, then delete the async wrapper helpers one by one while the tests stay green.</p>
''', kw=['Express 4 to 5', 'migration', 'upgrade', 'codemod', 'app.del', 'res.sendStatus', 'req.param', 'query parser', 'breaking changes']),

    part('incidents', '📰', 'Real incidents: slow patterns and unsafe redirects', '''
<p>Both changes in this chapter came from real security reports.</p>
<div class="tw"><table class="jt"><tr><th>When</th><th>What happened</th><th>What changed</th></tr>
<tr><td>9 September 2024</td><td><a href="https://github.com/pillarjs/path-to-regexp/security/advisories/GHSA-9wv6-86v2-598j" target="_blank" rel="noopener">CVE-2024-45296</a>: path-to-regexp built backtracking regular expressions whenever two parameters sat in one segment with a separator other than a dot, such as <code>/:a-:b</code>. A crafted URL could keep the CPU busy and block every other request on the event loop.</td><td>Fixed versions add backtrack protection. Version 8, used by Express 5, removed the risky features, which is why the old patterns are rejected.</td></tr>
<tr><td>10 September 2024</td><td><a href="https://github.com/expressjs/express/security/advisories/GHSA-qw6h-vgh9-j6wx" target="_blank" rel="noopener">CVE-2024-43796</a>: passing untrusted input to <code>res.redirect()</code>, even after sanitizing it, could run script in the redirect page.</td><td>Fixed in Express 4.20.0 and 5.0.0. The advice is to check redirect targets against an explicit allowlist.</td></tr></table></div>
<p>The lesson for your own code: one event loop serves every user, so one slow regular expression or one blocking loop slows them all. Keep route patterns simple, validate input sizes, and never redirect to a URL the user typed without checking it against a list.</p>
''', qa=True, qa_why='Security testers check redirects for open redirect and script injection, and send long crafted paths to find patterns that block the event loop.',
        kw=['CVE-2024-45296', 'ReDoS', 'path-to-regexp', 'CVE-2024-43796', 'open redirect', 'res.redirect', 'security advisory', 'event loop blocking']),

    part('lab', '🧪', 'Hands on lab: a notes API with tests', '''
<p>Build a small notes API that uses everything in this chapter, then prove it with tests that talk to the running server over real HTTP.</p>
<ol><li>Create the folder and install the packages as in the setup part.</li>
<li>Write <code>app.mjs</code> with a <code>createApp()</code> function that builds the app and does not call <code>listen</code>. This lets a test start it on any free port.</li>
<li>Add a router for <code>/api/notes</code> with list, create, read and delete. Check the body with a strict zod schema.</li>
<li>Add the 404 middleware and the error handler last.</li>
<li>Start the server with <code>node --watch server.mjs</code> and try it with <code>curl -i localhost:3000/api/notes</code>.</li>
<li>Write <code>notes.test.mjs</code> with <code>node:test</code> and run it while the server runs.</li></ol>
[[lab]]
<p>Stretch goals: return problem details from the error handler, add <code>PATCH /api/notes/:id</code> with a partial schema (<code>Note.partial()</code>), and add a query parameter <code>?q=</code> that searches titles. The next chapter moves these notes into a real Postgres database.</p>
''', qa=True, qa_why='This is the shape of most API test suites: start the app, call it over HTTP, assert status, headers and body, and clean up.',
        kw=['lab', 'notes API', 'node:test', 'createApp', 'integration test', 'curl', 'CRUD', 'Location header', '204 No Content']),
]

INFO = {'title': 'The kitchen of a web server', 'panels': [
    panel([['e', '🎫'], ['t', 'app.use(logger)', {'b': 1, 'size': 11}]], 'Stations', 'Middleware runs in order.', 'Each one calls next().'),
    panel([['e', '🗂️'], ['t', 'Router()', {'b': 1}]], 'Sections', 'Routers group routes.', 'Mount them under a path.'),
    panel([['e', '🛂'], ['t', 'safeParse(body)', {'b': 1, 'size': 11}]], 'Check', 'zod checks every field.', 'Unknown fields are refused.'),
    panel([['e', '👩‍🍳'], ['t', '(err, req, res, next)', {'b': 1, 'size': 10}]], 'Head chef', 'One error handler, last.', 'Problem details for all.')],
    'remember': 'Register middleware in the order a request should meet it, let Express 5 catch async errors, validate at the edge with zod, and finish with a 404 middleware and one error handler.'}

REAL = [
    ['🍽️', 'A food delivery API', 'Moved the auth middleware above the routers after a review found that a menu admin route registered first was open to everyone.'],
    ['🛡️', 'path-to-regexp, September 2024', 'A slow pattern advisory, <a href="https://github.com/pillarjs/path-to-regexp/security/advisories/GHSA-9wv6-86v2-598j" target="_blank" rel="noopener">CVE-2024-45296</a>, is why Express 5 refuses inline regular expressions and unnamed wildcards in paths.'],
    ['📋', 'A support team', 'Asks customers for the request id from the problem details body, then finds the full stack trace in the logs in seconds.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter takes Express 5 from one small app to a real service: middleware order, routers, async errors, zod validation and one error handler.',
        'यह अध्याय Express 5 को एक छोटे app से असली service तक ले जाता है: middleware क्रम, routers, async errors, zod validation और एक error handler।',
        'ಈ ಅಧ್ಯಾಯ Express 5 ಅನ್ನು ನಿಜವಾದ service ಆಗಿ ಮಾಡುತ್ತದೆ: middleware, routers, async errors, zod, error handler.',
        'ଏହି ଅଧ୍ୟାୟ Express 5 କୁ ପ୍ରକୃତ service କରେ: middleware, routers, async errors, zod, error handler।',
        'يأخذ هذا الفصل Express 5 من تطبيق صغير إلى خدمة حقيقية: ترتيب الوسائط والموجهات والأخطاء غير المتزامنة والتحقق بـ zod ومعالج أخطاء واحد.',
        'Dieses Kapitel macht aus einer kleinen Express 5 App einen echten Dienst: Middleware-Reihenfolge, Router, async Fehler, zod und ein Fehlerhandler.'),
    say('beyond', 'The kitchen', 'A request is an order ticket. Middleware are the stations, the handler cooks the answer and the error handler is the head chef.',
        'Request एक order ticket है। Middleware stations हैं, handler जवाब बनाता है और error handler head chef है।',
        'Request ಒಂದು order ticket. Middleware stations, handler ಉತ್ತರ, error handler head chef.',
        'Request ଏକ order ticket। Middleware stations, handler ଉତ୍ତର, error handler head chef।',
        'الطلب تذكرة طلبية، والوسائط محطات، والمعالج يطبخ الرد، ومعالج الأخطاء هو رئيس الطهاة.',
        'Eine Anfrage ist ein Bestellzettel. Middleware sind Stationen, der Handler kocht, der Fehlerhandler ist der Chefkoch.'),
    say('setup', 'Setup', 'Install Node.js with fnm, start a project with npm init, set the type to module and install Express 5 and zod with exact versions.',
        'fnm से Node.js install करें, npm init से project बनाएं, type module रखें और Express 5 और zod exact versions के साथ install करें।',
        'fnm ಮೂಲಕ Node.js, npm init, Express 5 ಮತ್ತು zod install.',
        'fnm ରେ Node.js, npm init, Express 5 ଓ zod install।',
        'ثبّت Node.js بأداة fnm وابدأ مشروعًا بـ npm init واضبط النوع على module وثبّت Express 5 وzod بإصدارات محددة.',
        'Installiere Node.js mit fnm, starte ein Projekt mit npm init, setze type module und installiere Express 5 und zod mit festen Versionen.'),
    say('middleware', 'Middleware', 'Express walks one list of middleware and routes in the order you registered them. A middleware either answers or calls next.',
        'Express middleware और routes की एक list को उसी क्रम में चलाता है जिसमें आपने उन्हें जोड़ा। Middleware या तो जवाब देता है या next बुलाता है।',
        'Express ಒಂದು list ಅನ್ನು ನೋಂದಾಯಿಸಿದ ಕ್ರಮದಲ್ಲಿ ನಡೆಸುತ್ತದೆ. Middleware ಉತ್ತರಿಸುತ್ತದೆ ಅಥವಾ next ಕರೆಯುತ್ತದೆ.',
        'Express ଗୋଟିଏ list କୁ ଯୋଡ଼ିବା କ୍ରମରେ ଚଲାଏ। Middleware ଉତ୍ତର ଦିଏ କିମ୍ବା next ଡାକେ।',
        'يمر Express على قائمة واحدة من الوسائط والمسارات بترتيب تسجيلها، والوسيط إما يرد وإما يستدعي next.',
        'Express geht eine Liste aus Middleware und Routen in Registrierungsreihenfolge durch. Middleware antwortet oder ruft next auf.'),
    say('routers', 'Routers', 'Routers group routes and are mounted under a path. Express 5 needs named wildcards and braces for optional parts.',
        'Routers routes को group करते हैं और path के नीचे mount होते हैं। Express 5 में wildcard का नाम और optional हिस्से के लिए braces चाहिए।',
        'Routers routes ಗುಂಪು ಮಾಡುತ್ತವೆ. Express 5 ನಲ್ಲಿ wildcard ಗೆ ಹೆಸರು ಬೇಕು.',
        'Routers routes କୁ ଗୋଷ୍ଠୀ କରନ୍ତି। Express 5 ରେ wildcard ପାଇଁ ନାମ ଦରକାର।',
        'تجمع الموجهات المسارات وتُركّب تحت مسار، ويحتاج Express 5 إلى أسماء لأحرف البدل وأقواس للأجزاء الاختيارية.',
        'Router bündeln Routen unter einem Pfad. Express 5 braucht benannte Wildcards und geschweifte Klammern für optionale Teile.'),
    say('async-errors', 'Async errors', 'In Express 5 a rejected promise from a handler goes to the error handler by itself. Callback code must still call next with the error.',
        'Express 5 में handler का rejected promise अपने आप error handler तक जाता है। Callback code को अब भी next में error देना होता है।',
        'Express 5 ನಲ್ಲಿ rejected promise ತಾನಾಗಿ error handler ಗೆ ಹೋಗುತ್ತದೆ.',
        'Express 5 ରେ rejected promise ନିଜେ error handler କୁ ଯାଏ।',
        'في Express 5 يصل الوعد المرفوض من المعالج إلى معالج الأخطاء تلقائيًا، ويبقى على كود الاستدعاء الراجع تمرير الخطأ إلى next.',
        'In Express 5 landet ein abgelehntes Promise automatisch beim Fehlerhandler. Callback-Code muss next mit dem Fehler aufrufen.'),
    say('validate', 'Validation', 'Check and clean every request with a zod schema in middleware, refuse unknown fields and limit the body size.',
        'हर request को middleware में zod schema से जांचें और साफ करें, अनजान fields मना करें और body का size सीमित करें।',
        'ಪ್ರತಿ request ಅನ್ನು zod schema ಮೂಲಕ ಪರಿಶೀಲಿಸಿ, ಅಪರಿಚಿತ fields ನಿರಾಕರಿಸಿ.',
        'ପ୍ରତି request କୁ zod schema ରେ ଯାଞ୍ଚ କରନ୍ତୁ, ଅଜଣା fields ମନା କରନ୍ତୁ।',
        'افحص كل طلب ونظّفه بمخطط zod في وسيط، وارفض الحقول المجهولة، وحدّد حجم الجسم.',
        'Prüfe und bereinige jede Anfrage mit einem zod-Schema in Middleware, lehne unbekannte Felder ab und begrenze die Body-Größe.'),
    say('errors', 'Errors', 'One error handler at the end returns problem details for every error. Expected errors show their message, bugs become a plain 500 with a request id.',
        'आखिर में एक error handler हर error के लिए problem details देता है। अपेक्षित errors अपना message दिखाते हैं, bugs request id के साथ साधारण 500 बनते हैं।',
        'ಕೊನೆಯಲ್ಲಿ ಒಂದು error handler problem details ಕೊಡುತ್ತದೆ. Bugs 500 ಆಗುತ್ತವೆ.',
        'ଶେଷରେ ଗୋଟିଏ error handler problem details ଦିଏ। Bugs 500 ହୁଏ।',
        'يعيد معالج أخطاء واحد في النهاية تفاصيل المشكلة لكل خطأ، فتظهر الأخطاء المتوقعة رسالتها وتصبح العيوب 500 مع معرّف الطلب.',
        'Ein Fehlerhandler am Ende liefert Problem Details für jeden Fehler. Erwartete Fehler zeigen ihre Meldung, Bugs werden ein schlichtes 500 mit Request-ID.'),
    say('upgrade', 'Upgrade', 'Moving from Express 4 to 5 means new path patterns, a few removed methods, an undefined body without a parser and no more async wrappers.',
        'Express 4 से 5 पर जाने का मतलब है नए path patterns, कुछ हटाए गए methods, parser के बिना undefined body और async wrappers की जरूरत खत्म।',
        'Express 4 ರಿಂದ 5: ಹೊಸ path patterns, ಕೆಲವು methods ತೆಗೆದುಹಾಕಲಾಗಿದೆ.',
        'Express 4 ରୁ 5: ନୂଆ path patterns, କିଛି methods ହଟାଯାଇଛି।',
        'الانتقال من Express 4 إلى 5 يعني أنماط مسارات جديدة وإزالة بعض الدوال وجسمًا غير معرّف بلا محلل والاستغناء عن أغلفة async.',
        'Von Express 4 auf 5: neue Pfadmuster, einige entfernte Methoden, undefined Body ohne Parser und keine async Wrapper mehr.'),
    say('incidents', 'Incidents', 'A slow pattern advisory in path-to-regexp and an unsafe redirect advisory in September 2024 explain the stricter Express 5 rules.',
        'सितंबर 2024 की path-to-regexp slow pattern advisory और unsafe redirect advisory बताती हैं कि Express 5 के नियम कड़े क्यों हैं।',
        'ಸೆಪ್ಟೆಂಬರ್ 2024 ರ ಎರಡು advisories Express 5 ನಿಯಮಗಳನ್ನು ವಿವರಿಸುತ್ತವೆ.',
        'ସେପ୍ଟେମ୍ବର 2024 ର ଦୁଇଟି advisories Express 5 ନିୟମ ବୁଝାନ୍ତି।',
        'تشرح نشرتان أمنيتان في سبتمبر 2024 عن أنماط بطيئة في path-to-regexp وإعادة توجيه غير آمنة قواعد Express 5 الأشد.',
        'Ein Hinweis zu langsamen Mustern in path-to-regexp und einer zu unsicheren Weiterleitungen im September 2024 erklären die strengeren Regeln.'),
    say('lab', 'Lab', 'Build a notes API with a router, zod, a 404 middleware and an error handler, then test it over real HTTP with node test.',
        'Router, zod, 404 middleware और error handler के साथ notes API बनाएं, फिर node test से असली HTTP पर test करें।',
        'Router, zod ಜೊತೆ notes API ನಿರ್ಮಿಸಿ ಮತ್ತು node test ಮೂಲಕ ಪರೀಕ್ಷಿಸಿ.',
        'Router, zod ସହ notes API ତିଆରି କରି node test ରେ ପରୀକ୍ଷା କରନ୍ତୁ।',
        'ابنِ واجهة ملاحظات بموجه وzod ووسيط 404 ومعالج أخطاء، ثم اختبرها عبر HTTP حقيقي باستخدام node test.',
        'Baue eine Notiz-API mit Router, zod, 404-Middleware und Fehlerhandler und teste sie über echtes HTTP mit node test.'),
    say('practice', 'Hands-on', 'Practise a middleware runner, Express 5 path matching, a validation helper and a problem details mapper.',
        'Middleware runner, Express 5 path matching, validation helper और problem details mapper का अभ्यास करें।',
        'Middleware runner, path matching, validation ಅಭ್ಯಾಸ.',
        'Middleware runner, path matching, validation ଅଭ୍ୟାସ।',
        'تدرّب على مشغل وسائط ومطابقة مسارات Express 5 ومساعد تحقق ومحوّل تفاصيل المشكلة.',
        'Übe einen Middleware-Runner, Express 5 Pfadabgleich, einen Validierungshelfer und einen Problem-Details-Mapper.'),
]

QUIZ = [
    quiz('e', 'In what order does Express run middleware and routes?', ['In the order they were registered', 'Alphabetically by path', 'Routes first, then middleware', 'In parallel'], 0, 'One list.', 'Express walks one list from top to bottom for every request.'),
    quiz('e', 'What must a middleware do if it does not send a response?', ['Call next()', 'Return true', 'Throw an error', 'Call res.end()'], 0, 'Pass the ticket on.', 'Without next() and without an answer, the request hangs.'),
    quiz('e', 'How many arguments does an Express error handler have?', ['Four: err, req, res, next', 'Three', 'Two', 'One'], 0, 'Count them.', 'Express recognises an error handler by its four parameters.'),
    quiz('m', 'An async handler throws in Express 5. What happens?', ['The error handler runs and the client gets its answer', 'The request hangs', 'The process exits at once', 'Express retries the handler'], 0, 'Native async errors.', 'Express 5 catches the rejected promise and calls next(err).'),
    quiz('m', 'Which path works in Express 5 for any file under /files?', ['/files/*filepath', '/files/*', '/files/(.*)', '/files/:path?'], 0, 'Wildcards need a name.', 'path-to-regexp 8 rejects an unnamed star.'),
    quiz('m', 'What does <code>mergeParams: true</code> on a router do?', ['Lets the router read parameters from the path it is mounted on', 'Merges query and body', 'Combines two routers', 'Makes params optional'], 0, 'Parent path.', 'Without it, req.params.table is undefined inside the router.'),
    quiz('m', 'What is <code>req.body</code> in Express 5 when no body parser ran?', ['undefined', '{}', 'null', 'an empty string'], 0, 'It changed from Express 4.', 'Express 4 gave an empty object.'),
    quiz('m', 'Why use <code>.strict()</code> on a zod object for a request body?', ['Unknown fields are refused instead of passed on', 'It makes parsing faster', 'It allows any field', 'It converts strings to numbers'], 0, 'Mass assignment.', 'A hidden admin field should never reach the database.'),
    quiz('h', 'What does <code>if (res.headersSent) return next(err)</code> in an error handler protect against?', ['Trying to send a second response after part of one was sent', 'Leaking the stack', 'Sending 404 instead of 500', 'Running out of memory'], 0, 'Too late.', 'Express then closes the connection.'),
    quiz('h', 'A 500 error happens. What should the client see?', ['A generic message and a request id, never the stack', 'The full stack trace', 'Nothing, the request should hang', 'The SQL that failed'], 0, 'Safe by default.', 'The stack goes to the server log, matched by the request id.'),
    quiz('h', 'Why can one slow regular expression in a route hurt every user?', ['Node.js runs JavaScript on one event loop, so it blocks all requests', 'It uses all the disk', 'It closes the port', 'It only hurts that user'], 0, 'One thread.', 'That is the point of the CVE-2024-45296 advisory.'),
    quiz('x', 'What does Express 5 do with <code>app.get("/user/:id?", h)</code>?', ['Throws when the route is added, because ? is no longer the optional syntax', 'Treats id as optional', 'Ignores the route', 'Matches only /user'], 0, 'Fail fast.', 'Write /user{/:id} instead.'),
    quiz('x', 'In Express 5, what does <code>req.params.filepath</code> hold for <code>/files/*filepath</code> and the URL /files/a/b.pdf?', ['The array ["a", "b.pdf"]', 'The string "a/b.pdf"', '"b.pdf"', 'undefined'], 0, 'Look at the real output.', 'A named wildcard gives the segments as an array, join it with "/" if you need a string.'),
]

CALC = [
    calc('e', 'An app registers 3 middleware, then a route. A request matches the route. How many functions run, if each calls next or answers?', '4', 'Every station plus the handler.', ['3 middleware + 1 handler = 4']),
    calc('e', 'express.json has a limit of 10 kB (10,240 bytes). A body is 20,000 bytes. By how many bytes is it over the limit?', '9760', 'Subtract.', ['<span class="eq">20000 − 10240 = 9760</span>']),
    calc('m', 'A server handles 400 requests per second. Each request takes 5 ms of CPU on the event loop. What percentage of one CPU core is busy?', '200', 'Total CPU ms per second, divided by 1000 ms.', ['<span class="eq">400 × 5 = 2000 ms</span> of work each second', '<span class="eq"><span class="fr"><i>2000</i><i>1000</i></span> = 200 %</span>, so one event loop cannot keep up and requests queue']),
    calc('m', 'A crafted URL makes one route spend 2 seconds matching. Other requests normally take 4 ms. How many normal requests could have been served in that time?', '500', 'Divide the blocked time by one request.', ['<span class="eq"><span class="fr"><i>2000</i><i>4</i></span> = 500</span>']),
    calc('h', 'A zod schema allows qty from 1 to 20. A boundary value test checks the values just inside and just outside both ends. How many values is that?', '4', 'Two at each end.', ['0 and 1 at the bottom, 20 and 21 at the top']),
    calc('h', 'An API returns 2,000,000 responses a day and 0.05 percent are 500 errors. How many 500s is that?', '1000', 'Multiply by 0.0005.', ['<span class="eq">2000000 × 0.0005 = 1000</span>']),
    calc('x', 'Each async wrapper line saved is 1 line per route. An app has 120 routes and the wrapper took 2 lines each (an import is shared). How many lines does the Express 5 upgrade remove?', '240', 'Lines per route times routes.', ['<span class="eq">120 × 2 = 240</span>']),
]

EX = [
    ex('chain', 'e', 'Run a middleware chain', '<p>Write <code>runChain(fns)</code>. Each function in <code>fns</code> has the shape <code>(log, next)</code>. Call the first one with a shared <code>log</code> array and a <code>next</code> that calls the following function. Return the log at the end. A function that does not call <code>next</code> stops the chain.</p>',
       'function runChain(fns) {\n  const log = [];\n  \n  return log;\n}\n',
       [('runChain([(l, n) => { l.push("a"); n(); }, (l, n) => { l.push("b"); n(); }])', ['a', 'b']),
        ('runChain([(l, n) => { l.push("auth: stop"); }, (l, n) => { l.push("handler"); }])', ['auth: stop']),
        ('runChain([])', [])],
       'function runChain(fns) {\n  const log = [];\n  const step = i => { if (i < fns.length) fns[i](log, () => step(i + 1)); };\n  step(0);\n  return log;\n}',
       hint='Write a small <code>step(i)</code> function that calls <code>fns[i]</code> with <code>() =&gt; step(i + 1)</code> as next.', why='This is the core of the Express router: an index into a list and a next function that moves it forward.'),
    ex('match', 'm', 'Match an Express 5 path', '<p>Write <code>matchPath(pattern, path)</code>. Patterns are split on <code>/</code>. A segment <code>:name</code> matches one segment and stores it as a string. A last segment <code>*name</code> matches one or more remaining segments and stores them as an array. Other segments must be equal. Return the params object, or <code>null</code> when it does not match.</p>',
       'function matchPath(pattern, path) {\n  \n}\n',
       [('matchPath("/menu/:id", "/menu/7")', {'id': '7'}), ('matchPath("/files/*filepath", "/files/2026/bill.pdf")', {'filepath': ['2026', 'bill.pdf']}),
        ('matchPath("/menu/:id", "/menu")', None), ('matchPath("/files/*filepath", "/files")', None), ('matchPath("/a/b", "/a/b")', {})],
       'function matchPath(pattern, path) {\n  const p = pattern.split("/").filter(Boolean), s = path.split("/").filter(Boolean);\n  const out = {};\n  for (let i = 0; i < p.length; i++) {\n    if (p[i].startsWith("*")) {\n      if (i >= s.length) return null;\n      out[p[i].slice(1)] = s.slice(i);\n      return out;\n    }\n    if (i >= s.length) return null;\n    if (p[i].startsWith(":")) out[p[i].slice(1)] = s[i];\n    else if (p[i] !== s[i]) return null;\n  }\n  return p.length === s.length ? out : null;\n}',
       hint='Walk both lists with one index. A star segment takes everything that is left, but needs at least one segment.', why='Writing a tiny matcher shows why Express 5 wants names: the params object needs a key for every captured piece.'),
    ex('check', 'h', 'A tiny validator', '<p>Write <code>checkOrder(body)</code> that returns a list of issue strings in this order of checks: <code>"dish: required"</code> when dish is not a string, else <code>"dish: too short"</code> when the trimmed dish has fewer than 2 characters, then <code>"qty: 1 to 20"</code> when qty is not a whole number from 1 to 20, then <code>"unknown: NAME"</code> for each extra key, in key order. An empty list means valid.</p>',
       'function checkOrder(body) {\n  \n}\n',
       [('checkOrder({ dish: "Dosa", qty: 2 })', []), ('checkOrder({ dish: " D ", qty: 0, admin: true })', ['dish: too short', 'qty: 1 to 20', 'unknown: admin']),
        ('checkOrder({ qty: 2.5 })', ['dish: required', 'qty: 1 to 20'])],
       'function checkOrder(body) {\n  const out = [];\n  if (typeof body.dish !== "string") out.push("dish: required");\n  else if (body.dish.trim().length < 2) out.push("dish: too short");\n  if (!Number.isInteger(body.qty) || body.qty < 1 || body.qty > 20) out.push("qty: 1 to 20");\n  for (const k of Object.keys(body)) if (k !== "dish" && k !== "qty") out.push(`unknown: ${k}`);\n  return out;\n}',
       hint='Use <code>Number.isInteger</code> and <code>Object.keys</code>.', why='zod does this for you, but knowing what a schema checks helps you write the boundary tests for it.'),
    ex('problem', 'x', 'Map errors to problem details', '<p>Write <code>toProblem(err, url)</code>. If <code>err.status</code> is a number below 500, return <code>{ type: "about:blank", title: err.title, status: err.status, detail: err.message, instance: url }</code>. Otherwise return the same shape with status 500, title <code>"Internal Server Error"</code> and detail <code>"Something went wrong"</code>, never the real message.</p>',
       'function toProblem(err, url) {\n  \n}\n',
       [('toProblem({ status: 404, title: "Not Found", message: "Order 4 was not found" }, "/orders/4")', {'type': 'about:blank', 'title': 'Not Found', 'status': 404, 'detail': 'Order 4 was not found', 'instance': '/orders/4'}),
        ('toProblem(new TypeError("Cannot read properties of undefined"), "/bug")', {'type': 'about:blank', 'title': 'Internal Server Error', 'status': 500, 'detail': 'Something went wrong', 'instance': '/bug'}),
        ('toProblem({ status: 503, title: "Busy", message: "db pool empty" }, "/x").detail', 'Something went wrong')],
       'function toProblem(err, url) {\n  const known = typeof err.status === "number" && err.status < 500;\n  return { type: "about:blank", title: known ? err.title : "Internal Server Error", status: known ? err.status : 500,\n    detail: known ? err.message : "Something went wrong", instance: url };\n}',
       hint='Decide once whether the error is safe to show, then build the object from that one boolean.', why='Server errors can hold secrets such as table names or hosts, so only client errors may show their own message.'),
]

T = {
    'slug': 'js-express', 'title': 'Express 5 properly: middleware, routers, async errors and validation', 'short': 'Express 5 properly', 'emoji': '🚂',
    'module': MODULE, 'minutes': 34, 'added': '2026-12-25',
    'lead': 'Express is the most used web framework on Node.js, and Express 5 is the first major version in ten years. This chapter starts where the small Express app of the HTTP chapter stopped and builds a service a team can trust: middleware in the right order, routers that keep a big app tidy, async handlers that cannot hang a request, zod validation at the edge, and one error handler that answers with problem details. Every server here was started for real, and every output is what it printed.',
    'desc': 'Express 5 in depth: middleware order and next(), express.Router and mergeParams, the path-to-regexp 8 syntax with named wildcards and optional braces, native async error handling, zod validation middleware, RFC 9457 problem details, a 404 handler, upgrading from Express 4, CVE-2024-45296 and CVE-2024-43796, and a notes API lab with node:test.',
    'summary': 'Middleware order with a real server log and an animated chain, routers and mergeParams, Express 5 named wildcards and optional parts, async errors in Express 4 against 5, zod validation with strict schemas and body limits, one problem details error handler, the Express 4 to 5 checklist, two real 2024 advisories, and a notes API lab tested over HTTP.',
    'keywords': ['Express 5', 'middleware', 'next()', 'Router', 'mergeParams', 'path-to-regexp', 'async errors', 'zod', 'validation', 'error handler', 'RFC 9457', 'problem details', 'Express 4 to 5', 'CVE-2024-45296', 'node:test'],
    'qa_intro': 'API testers get the most from the middleware order, validation and error parts: they tell you which requests skip a check, which boundary values to send, and the exact error shape to assert.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
