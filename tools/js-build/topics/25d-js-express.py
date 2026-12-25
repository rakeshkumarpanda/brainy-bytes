# Chapter: Express 5 done properly. It starts where js-http-node stopped (one small Express app) and goes to the level a
# senior engineer needs: middleware order and next(), routers and the Express 5 path syntax, native async errors,
# zod validation, one error handler that speaks RFC 9457 problem details, a real lab, and two real advisories.
# Every server below is started at build time on a real port, real requests are sent, and the real output is shown.
from kit import part, run, show, say, quiz, calc, ex, panel, srv, spread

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


CODES['bare'] = srv({'package.json': PKG, 'http.mjs': CALL, 'server.mjs': r'''
import http from "node:http";

const dishes = [{ id: 1, name: "Masala dosa" }];

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://localhost");
  if (url.pathname === "/menu") {                       // nobody looks at req.method
    res.writeHead(200, { "content-type": "application/json" });
    return res.end(JSON.stringify(dishes));
  }
  if (url.pathname === "/orders" && req.method === "POST") {
    let text = "";
    req.on("data", chunk => { text += chunk; });        // the body arrives in pieces, with no limit on its size
    req.on("end", () => {
      const order = JSON.parse(text);                   // throws when the text is not JSON
      res.writeHead(201, { "content-type": "application/json" });
      res.end(JSON.stringify({ id: 1, ...order }));
    });
    return;
  }
  res.writeHead(404);
  res.end();
});
server.listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
import { call } from "./http.mjs";

await call("GET", "/menu");
await call("DELETE", "/menu");
await call("POST", "/orders", { body: { dish: "dosa" } });
for (const [what, body] of [["broken JSON", '{"dish": "dosa",}'], ["a good order", { dish: "idli" }]]) {
  try { await call("POST", "/orders", { body }); }
  catch (e) { console.log(`${what}: no answer, ${e.cause.code}`); }
}
'''}, 'A menu server with only node:http', start='node server.mjs', client='node client.mjs', log=True, show=['server.mjs','client.mjs'])

CODES['mini'] = run(r'''
// The heart of Express: a list, and a next() that moves one place further
function miniExpress() {
  const layers = [];
  return {
    use(path, fn) { layers.push({ method: null, path, fn }); },
    get(path, fn) { layers.push({ method: "GET", path, fn }); },
    handle(req) {
      let i = 0;
      const next = err => {
        while (i < layers.length) {
          const layer = layers[i++];
          const pathOk = layer.method ? req.url === layer.path : req.url.startsWith(layer.path);
          const methodOk = !layer.method || layer.method === req.method;
          const wantsError = layer.fn.length === 4;          // (err, req, res, next)
          if (!pathOk || !methodOk || wantsError !== Boolean(err)) continue;
          try { return err ? layer.fn(err, req, {}, next) : layer.fn(req, {}, next); }
          catch (e) { return next(e); }                      // a throw becomes next(e)
        }
        console.log(err ? "  nobody handled: " + err.message : "  404, the list is finished");
      };
      next();
    },
  };
}

const app = miniExpress();
app.use("/", (req, res, next) => { console.log("  logger"); next(); });
app.get("/menu", (req, res, next) => console.log("  menu handler answers"));
app.get("/bug", () => { throw new Error("oven is off"); });
app.use("/", (err, req, res, next) => console.log("  error handler:", err.message));

for (const url of ["/menu", "/bug", "/nothing"]) {
  console.log("GET", url);
  app.handle({ method: "GET", url });
}
''','A 25 line Express, to see the list at work')

CODES['shadow'] = srv({'package.json': PKG, 'http.mjs': CALL, 'server.mjs': r'''
import express from "express";
const app = express();

app.get("/dishes/:id", (req, res) => res.json({ route: ":id", id: req.params.id, type: typeof req.params.id }));
app.get("/dishes/special", (req, res) => res.json({ route: "special" }));   // too late

app.get("/drinks/special", (req, res) => res.json({ route: "special" }));   // the fixed word first
app.get("/drinks/:id", (req, res) => res.json({ route: ":id", id: req.params.id }));

app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs': r'''
import { call } from "./http.mjs";
await call("GET", "/dishes/7");
await call("GET", "/dishes/special");
await call("GET", "/drinks/special");
await call("GET", "/dishes/a%20b");
await call("GET", "/DISHES/7/");
'''},'A parameter in front of a fixed word', start='node server.mjs', client='node client.mjs', show=['server.mjs','client.mjs'])

CODES['v4hang'] = srv({'package.json': '{\n  "type": "module",\n  "dependencies": { "express": "5.3.0", "express4": "npm:express@4.22.3" }\n}', 'server.mjs': r'''
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const version = process.argv[2];
const express = require(version === "4" ? "express4" : "express");

const app = express();
app.get("/users/:id", async (req, res) => { throw new Error("database connection lost"); });
app.get("/ping", (req, res) => res.send("pong"));
app.use((err, req, res, next) => res.status(500).json({ error: "something went wrong" }));

const server = app.listen(0, "127.0.0.1", () => process.send(server.address().port));
''','try.mjs': r'''
import { fork } from "node:child_process";

for (const version of ["4", "5"]) {
  const child = fork("server.mjs", [version], { silent: true });       // start one server process
  child.on("exit", code => console.log(`  the server process ended with code ${code}`));
  const port = await new Promise(resolve => child.once("message", resolve));
  console.log(`Express ${version}`);
  for (const path of ["/users/7", "/ping"]) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}${path}`, { signal: AbortSignal.timeout(1000) });
      console.log(`  GET ${path}`, res.status, await res.text());
    } catch (e) { console.log(`  GET ${path} no answer:`, e.cause?.code ?? e.name); }
    await new Promise(r => setTimeout(r, 100));
  }
  if (child.exitCode === null) { child.removeAllListeners("exit"); child.kill(); }
}
'''},'The same handler in Express 4 and in Express 5', client='node try.mjs')

CODES['forget'] = srv({'package.json': PKG,'http.mjs':CALL,'server.mjs': r'''
import express from "express";
const app = express();
const sendEmail = async to => { throw new Error("mail server refused " + to); };

app.post("/orders-safe", async (req, res) => {
  sendEmail("asha@shop.test").catch(e => console.log("logged, not fatal:", e.message));
  res.status(201).json({ id: 1 });
});
app.post("/orders-risky", async (req, res) => {
  sendEmail("ravi@shop.test");            // no await, no catch: Express never sees this promise
  res.status(201).json({ id: 2 });
});
app.use((err, req, res, next) => { console.log("error handler:", err.message); res.sendStatus(500); });
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs': r'''
import { call } from "./http.mjs";
await call("POST", "/orders-safe");
await call("POST", "/orders-risky");
await new Promise(r => setTimeout(r, 100));
try { await call("POST", "/orders-safe"); }
catch (e) { console.log("third order: no answer,", e.cause.code); }
'''},'A promise that nobody waits for', start='node server.mjs', client='node client.mjs', log=True, show=['server.mjs','client.mjs'])

CODES['coerce'] = srv({'package.json': PKG,'coerce.mjs':r'''
import { z } from "zod";
const show = (name, schema, value) => {
  const r = schema.safeParse(value);
  console.log(name.padEnd(24), JSON.stringify(value).padEnd(9), r.success ? JSON.stringify(r.data) : "refused: " + r.error.issues[0].message);
};
show("z.number()", z.number(), "3");
show("z.coerce.number()", z.coerce.number(), "3");
show("z.coerce.number()", z.coerce.number(), "");          // Number("") is 0
show("z.coerce.number()", z.coerce.number(), "three");
show("z.coerce.boolean()", z.coerce.boolean(), "false");   // Boolean("false") is true
show("z.stringbool()", z.stringbool(), "false");
show("z.object", z.object({ dish: z.string() }), { dish: "dosa", admin: true });
show("z.strictObject", z.strictObject({ dish: z.string() }), { dish: "dosa", admin: true });
'''},'What coercion does with odd input', client='node coerce.mjs')

CODES['half'] = srv({'package.json': PKG,'server.mjs': r'''
import express from "express";
const app = express();
app.get("/report", async (req, res) => {
  res.type("text/plain").write("row 1\nrow 2\n");        // the status and the headers leave with the first bytes
  await new Promise(r => setTimeout(r, 50));
  throw new Error("lost the database in the middle");
});
app.use((err, req, res, next) => {
  console.log("headers already sent:", res.headersSent);
  if (res.headersSent) return next(err);                  // let Express close the connection
  res.status(500).json({ error: "internal error" });
});
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs': r'''
const res = await fetch(process.env.BASE + "/report");
console.log("status:", res.status);
try { console.log(await res.text()); }
catch (e) { console.log("the body broke off:", e.cause.code); }
'''},'An error after half of the answer has left', start='node server.mjs', client='node client.mjs', log=True)

CODES['block'] = srv({'package.json': PKG,'server.mjs': r'''
import express from "express";
const app = express();
app.get("/ping", (req, res) => res.send("pong"));
app.get("/busy", (req, res) => {                  // stands for a slow regular expression or a long loop
  const end = Date.now() + 1000;
  while (Date.now() < end);
  res.send("done");
});
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs': r'''
const time = async path => {
  const t = performance.now();
  await (await fetch(process.env.BASE + path)).text();
  return performance.now() - t;
};
await time("/ping");
console.log("ping alone:      ", (await time("/ping")) < 50 ? "under 50 ms" : "slow");
const busy = time("/busy");
await new Promise(r => setTimeout(r, 100));       // a second user arrives 100 ms later
console.log("ping beside busy:", Math.round((await time("/ping")) / 100) * 100, "ms");
await busy;
'''},'One busy handler holds everybody up', start='node server.mjs', client='node client.mjs')

CODES['soltime'] = srv({'package.json': PKG,'server.mjs': r'''
import express from "express";
const app = express();

// Tempting, and wrong: "finish" fires after the headers have left
app.use("/late", (req, res, next) => {
  res.on("finish", () => { try { res.set("x-response-time", "1 ms"); } catch (e) { console.log(e.code); } });
  next();
});
// Right: wrap writeHead, which runs just before the headers leave
app.use("/timed", (req, res, next) => {
  const start = performance.now(), writeHead = res.writeHead;
  res.writeHead = function (...args) {
    res.setHeader("x-response-time", (performance.now() - start).toFixed(1) + " ms");
    return writeHead.apply(this, args);
  };
  next();
});
app.get("/late/menu", (req, res) => res.json(["dosa"]));
app.get("/timed/menu", (req, res) => setTimeout(() => res.json(["dosa"]), 30));
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs': r'''
for (const p of ["/late/menu", "/timed/menu"]) {
  const res = await fetch(process.env.BASE + p);
  const t = res.headers.get("x-response-time");
  console.log(p.padEnd(12), "x-response-time:", t === null ? null : parseFloat(t) >= 29 ? "30 ms or more" : t);
}
'''},'A response time header, the wrong way and the right way', start='node server.mjs', client='node client.mjs', log=True)

CODES['solpatch'] = srv({'package.json': PKG,'http.mjs':CALL,'server.mjs': r'''
import express from "express";
import { z } from "zod";
const app = express();
app.use(express.json());
const notes = new Map([[1, { id: 1, title: "Buy milk", body: "two litres" }]]);

const Naive = z.strictObject({ title: z.string().trim().min(1).max(80), body: z.string().max(2000).default("") }).partial();
const Patch = z.strictObject({ title: z.string().trim().min(1).max(80).optional(), body: z.string().max(2000).optional() })
  .refine(p => Object.keys(p).length > 0, "send at least one field");

const patch = schema => (req, res) => {
  const old = notes.get(Number(req.params.id));
  if (!old) return res.sendStatus(404);
  const parsed = schema.safeParse(req.body ?? {});
  if (!parsed.success) return res.status(400).json({ issues: parsed.error.issues.map(i => i.message) });
  res.json({ ...old, ...parsed.data });          // shown, not stored, so both routes start from the same note
};
app.patch("/naive/:id", patch(Naive));
app.patch("/notes/:id", patch(Patch));
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs': r'''
import { call } from "./http.mjs";
await call("PATCH", "/naive/1", { body: { title: "Buy bread" } });
await call("PATCH", "/notes/1", { body: { title: "Buy bread" } });
await call("PATCH", "/notes/1", { body: {} });
await call("PATCH", "/notes/1", { body: { titel: "typo" } });
'''},'PATCH with and without the default', start='node server.mjs', client='node client.mjs', show=['server.mjs','client.mjs'])

CODES['order']['notes'] = {'server.mjs': [
    ('app.use((req, res, next)', 'No path, so this function runs for every request.'),
    ('res.on("finish"', 'This runs later, when the answer has left. Only then is the status final.'),
    ('next();', 'Pass the ticket on. Without this line every request would hang.'),
    ('app.get("/menu"', 'Answers and does not call next(), so the walk ends here.'),
    ('return res.status(401)', 'The return makes sure that the lines below do not run after the answer.'),
    ('app.use("/orders", requireKey)', 'Every method, and every path that begins with /orders.'),
    ('express.json()', 'A middleware for this one route. It reads the body and fills req.body.')]}
CODES['validate']['notes'] = {'validate.mjs': [
    ('schemas => (req, res, next)', 'A function that returns a middleware. The schemas are chosen once, when the route is added.'),
    ('safeParse(req[part] ?? {})', 'A missing body becomes an empty object, so the answer names the missing fields.'),
    ('req.valid[part] = result.data', 'The clean copy. Handlers read this and not req.body.'),
    ('if (issues.length)', 'All parts were checked before the answer, so the client sees every mistake at once.')]}
CODES['errors']['notes'] = {'errors.mjs': [
    ('class HttpError', 'The mark for errors that we throw on purpose.'),
    ('(err, req, res, next)', 'Four parameters. Express counts them.'),
    ('if (res.headersSent)', 'Too late for a new status. Express closes the connection.'),
    ('if (status >= 500)', 'Only surprises are logged with their stack.'),
    ('detail: known ?', 'Our own text for expected errors, a general sentence for all others.')],
    'server.mjs': [
    ('req.id = ', 'Every request gets an id. It goes into the answer and into the log.'),
    ('next(notFound(', 'Reached only when no route has answered.'),
    ('app.use(problemHandler)', 'The very last entry in the list.')]}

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
    part('beyond', '🍽️', 'What Express does for you, and what it leaves to you', '''
<p>Watch a busy restaurant kitchen for ten minutes. A paper ticket comes in with a table number and three dishes. The person at the pass reads it and checks that the table exists. The next person cuts the vegetables that the ticket asks for. A cook fries, another one plates, a waiter carries the food out. Nobody does everything, and nobody shouts across the room. The ticket moves from station to station, and each station does its one job and hands the ticket on. When something burns, the ticket does not go to the next station. It goes to the head chef, and the head chef decides what to tell the guest.</p>
<p><b>Express</b> is a way to build a web server like this kitchen. The ticket is the <b>request</b>, the message that a browser or an app sends to your server. The stations are functions that you write, and Express calls them <b>middleware</b>, because they stand in the middle between the request and the answer. The cook who finally makes the dish is the <b>route handler</b>, the function for one address such as <code>/menu</code>. The head chef is the <b>error handler</b>. The comparison stops being true in one place. In a kitchen many people work at the same moment. In Node.js one single worker, the event loop, walks every ticket through all the stations, and it switches to another ticket only when a station has to wait for something. That detail will matter more than once in this chapter.</p>
<h3>The same server without Express</h3>
<p>Node.js can answer requests with nothing but its own <code>http</code> module, and you did that in {{ch:js-http-node}}. So it is fair to ask what is missing. Here is a small server of that kind. It has a menu that can be read and an address where orders can be sent. The program beside it, the client, sends five requests and prints what comes back.</p>
[[bare]]
<p>The first line is fine. The second is not. The client asked to delete the menu, and the server answered with status 200 as if all was well, because the code compares the path and never looks at the method. The third line is an order that works. Then comes the bad moment. The fourth request carries a text that is almost JSON, with one comma too much. <code>JSON.parse</code> throws an error, and it throws inside a callback that Node.js called, where no code of ours can catch it. The server log shows the result. The whole process ended. The fifth request was a perfectly good order from another customer, and it was refused, because nobody was listening any more.</p>
<p>So one comma, typed by one stranger, closed the shop for everybody. Each of these faults can be repaired with a few lines. But look at what the list becomes when you go on: check the method, collect the body, stop when the body is too large, catch the parse error, answer unknown addresses, split a path such as <code>/menu/7</code> into its pieces, do something sensible when your own code fails. Every service needs these lines, and they have nothing to do with menus.</p>
<h3>What Express adds</h3>
<p>Express takes that repeated work and turns it into three ideas. You register functions in a list, and every request walks down the list. You say for which method and path a function is meant, so <code>app.get("/menu", ...)</code> never sees a DELETE. And when any function in the list fails, the error goes to one place at the end. Express is a <b>framework</b>, which means that it calls your functions and not the other way round. It is also a small one. The package itself is about 100 kilobytes. It brings some 65 small packages with it, a little over 4 megabytes in all, and each does one thing, such as reading a body or matching a path.</p>
<p>Just as important is what Express does not do. It does not check your data, it does not talk to a database, it does not log anything, it knows nothing about users, and it does not tell you how to arrange your files. For all of that you choose the parts yourself. In this chapter we add <b>zod</b> for checking data. The next chapter adds a database, and the one after it adds logins, logs and a clean stop.</p>
<p>The picture below shows the app that the chapter builds. Press Step and read it as a floor plan of the kitchen. It is only an order of places. The details of each place come in their own part.</p>
<div class="viz" data-viz="flow" data-k="tree"></div>
<p>The order in the picture is the order in the code. What every request needs stands at the front, the sections for different topics come after it, and the two safety nets stand at the very end. A framework with a different philosophy is NestJS, which decides the layout for you. The fourth chapter of this module shows it, and it runs on top of Express, so nothing you learn here is lost.</p>
<h3>Version 5, and what this page runs</h3>
<p>Express 4 appeared in 2014, and most tutorials on the web still describe it. Express 5.0.0 came out on 10 September 2024. Its largest gift is that errors in async functions reach the error handler without extra code. Version 5.1.0, on 31 March 2025, became what <code>npm install express</code> gives you. This page runs 5.3.0 of 9 October 2026, on Node.js 26. The table repeats these dates so that you can compare them with a project at work.</p>
<div class="tw"><table class="jt"><tr><th>Release</th><th>Date on npm</th><th>Why it matters</th></tr>
<tr><td>5.0.0</td><td>10 September 2024</td><td>errors from async handlers are caught, stricter path rules, old functions removed, needs Node.js 18</td></tr>
<tr><td>5.1.0</td><td>31 March 2025</td><td>version 5 became the default of <code>npm install express</code></td></tr>
<tr><td>5.3.0</td><td>9 October 2026</td><td>used here, with security fixes in the packages that read bodies, query strings and proxy addresses</td></tr></table></div>
<h3>When you do not need it</h3>
<p>A server that answers one health check needs no framework. The code with the plain <code>http</code> module is short, and it has no packages to keep up to date. If speed per request is your main worry, {{ch:js-node-deep}} explains where time really goes in Node.js, and it is seldom the framework. Express is worth its place when there are several routes, more than one person working on them, and a need for the same checks in front of many of them.</p>
<p>A common wrong belief is that Express replaces the Node.js server. It does not. <code>express()</code> returns an ordinary function that takes a request and a response, and <code>app.listen</code> hands it to the same <code>http.createServer</code> that you saw above. The objects <code>req</code> and <code>res</code> are the ones of Node.js with some extra methods. Everything you know about Node.js stays true inside Express.</p>
''', kw=['Express 5', 'Express', 'Node.js server', 'framework', 'middleware', 'route handler', 'error handler', 'http module', 'why Express', 'Express release history', 'when not to use Express']),

    part('setup', '💻', 'Install Node.js, Express 5 and zod', '''
<p>You need three things: Node.js, a folder for the project, and two packages. <b>npm</b>, the program that fetches packages, arrives together with Node.js. Projects at work often need different versions of Node.js, so it is kind to yourself to install Node.js through a version manager. <b>fnm</b> is a small one that works on all three systems.</p>
[[setup]]
<p>Read the last four commands once more. <code>npm init -y</code> writes a <code>package.json</code>, the file that describes your project. The line with <code>type=module</code> tells Node.js that your files use <code>import</code> and <code>export</code>. The two versions are written out in full, so that you get exactly what this page used. npm also writes a file named <code>package-lock.json</code>. It lists every package that was installed, also the ones that Express brought along. A teammate who runs <code>npm ci</code> gets the same set. Commit both files, and never commit the folder <code>node_modules</code>.</p>
<p><code>node --watch</code> starts your server again each time you save a file. Without it you will change a line, see no difference, and look for a fault in code that is not running yet. Send your requests from a second terminal, with <code>curl -i localhost:3000/menu</code>. On Windows write <code>curl.exe</code> in PowerShell. The <code>-i</code> prints the status and the headers too, and in this chapter those are half of the story.</p>
<div class="note">The programs on this page read the port from an environment variable, with 3000 as the value when nobody sets it: <code>process.env.PORT ?? 3000</code>. Hosting services tell your program its port in exactly this way.</div>
''', kw=['install Express', 'npm install express', 'fnm', 'Node.js version', 'package-lock.json', 'npm ci', 'node --watch', 'type module', 'curl', 'Windows', 'macOS', 'Linux']),

    part('middleware', '🍳', 'Middleware and next(): one list, walked from top to bottom', '''
<p>Go back to the ticket in the kitchen and follow it with your finger. There is a fixed row of stations. The ticket starts at the first one. Whoever holds it has two honest choices: do the job and pass it to the next station, or finish the matter here, for instance by telling the waiter that the kitchen is closed. There is a third choice, and it is the one that makes guests angry. Somebody puts the ticket in a pocket and forgets it. The guest waits, nobody is told, and nothing appears to be wrong.</p>
<p>In Express a station is a function with three parameters, <code>(req, res, next)</code>. <code>req</code> is the ticket. <code>res</code> is the way to answer. <code>next</code> is a function that Express gives you, and calling it means that you pass the ticket on. A middleware that neither answers nor calls <code>next()</code> is the pocket. The browser shows its spinning wheel until somebody gives up.</p>
<h3>Why there is a list at all</h3>
<p>Think of a server with 40 routes, where 25 of them need a key. The first idea is to copy the check into each of the 25 functions. That works on Monday. On Friday somebody adds route 41 and forgets the three lines, and nothing complains, because a missing check looks just like a public route. So we want to write the check once and place it in front of many routes. That means we need something that runs before the routes, that can stop a request, and that otherwise steps out of the way. A row of functions with <code>next</code> is the simplest thing that can do all three.</p>
<h3>Building the list in 25 lines</h3>
<p>You will trust Express more once you have seen how little there is to it. The program below is a tiny version of its heart. It keeps a list. For each request it makes a <code>next</code> function that remembers a position and moves it one place further each time it is called. Watch the variable <code>i</code> while you read.</p>
[[mini]]
<p>For <code>/menu</code>, the logger is at position 0 and calls <code>next()</code>. The position moves on, the menu route fits, and it answers. It does not call <code>next()</code>, so the walk ends and the rest of the list is never touched. For <code>/bug</code>, the handler throws. The <code>catch</code> turns that into <code>next(e)</code>, and now <code>next</code> has an error in its hand. From here on it skips every ordinary function and stops only at one with four parameters. For <code>/nothing</code> no route fits, the position runs past the end of the list, and that is what a 404 is. It is not a decision that somebody made. It is what remains when nobody answered.</p>
<h3>The real thing, with a log</h3>
<p>Now the same idea in Express. The server has a logger for everybody, a public menu, a check for a key in front of everything that begins with <code>/orders</code>, and a route that creates an order. The log on the server side is the interesting part, so guess it first: which stations does each of the three requests visit.</p>
[[order]]
<p>Take the third request and trace it by hand, station by station. The list has five entries. Entry 1, the logger, writes its line, asks to be told when the answer is finished, and calls <code>next()</code>. Entry 2 is <code>GET /menu</code>. The method is POST, so it is skipped. Entry 3 is the key check for <code>/orders</code>. The path fits, the header <code>x-api-key</code> holds the right word, so it prints ok and calls <code>next()</code>. Entries 4 and 5 were registered together in one line. <code>express.json()</code> reads the body and puts the object into <code>req.body</code>, and our handler answers with status 201, which means created. Then the event <code>finish</code> fires, because the answer has left, and the logger writes its second line.</p>
<p>The second request took the same way up to entry 3 and ended there with 401, the status for a caller who has not shown who they are. Compare the logs. There is no line from the handler, and the body was never even read. A refused stranger costs you almost nothing if the check comes early. The first request shows the other side of the same coin. <code>/menu</code> was registered before the check, so it is public. Move that route below the check and it would still be public, because the check belongs to <code>/orders</code> only. But write <code>app.use(requireKey)</code> without a path, and then the order of the two lines decides who may read the menu.</p>
<p>One line of the log looks like a mistake. It says <code>finished 401 POST /</code> and not <code>/orders</code>. While a middleware runs under a path, Express takes that path away from the front of <code>req.url</code>, so that the function does not have to know where it was mounted. The check answered at that moment, so the short form was printed. The full address is always in <code>req.originalUrl</code>, and that is what a log should use.</p>
<h3>Try your own requests</h3>
<p>The animation runs the same list, with a 404 function and an error handler at its end. Choose a request, take the key away, or let the handler fail. Before you press Play, say which stations will be crossed out.</p>
<div class="viz" data-viz="jsmw"></div>
<p>You have seen three ways to leave the list. An answer ends the walk at once. An error jumps over every ordinary station to the handler at the end. And a request that nobody wanted falls through to the 404 function. There is no fourth way, and when a request behaves strangely, the first question is always which of the three it took.</p>
<h3>What goes wrong in practice</h3>
<p>The most common fault is to answer and then go on. A function calls <code>res.json(...)</code> for a bad case, has no <code>return</code> in front of it, and the lines below send a second answer. Node.js refuses with the code <code>ERR_HTTP_HEADERS_SENT</code>, because an answer has only one status line and it has already left. That is why this page writes <code>return res.status(401).json(...)</code>. The returned value means nothing to Express. The <code>return</code> only makes sure that nothing else in the function runs.</p>
<p>The second fault is the forgotten <code>next()</code>. You notice it as requests that hang with no error anywhere. If only some addresses hang, look for a middleware with an <code>if</code> whose other branch does nothing.</p>
<p>The third is a price that grows slowly. Every request pays for every middleware above its route. A function that takes a tenth of a millisecond is nothing. A function that asks a database who the user is adds a round trip to each picture and each health check. Mount expensive middleware under the paths that need it and not at the top.</p>
<p>Many people believe that <code>app.use</code> is for middleware and <code>app.get</code> for something else. Both put functions into the same list. The difference is only in the matching. <code>app.use("/orders", f)</code> fits every method and every path that begins with <code>/orders</code>. <code>app.get("/orders", f)</code> fits GET and this exact path.</p>
''', qa=True, qa_why='Testers who know the middleware order can predict which requests skip auth or logging, and can write a test that proves a route is protected.',
        kw=['middleware', 'next()', 'middleware order', 'app.use', 'app.use vs app.get', 'res.on finish', 'req.originalUrl', 'ERR_HTTP_HEADERS_SENT', 'request hangs', 'API key check', '401', '404']),

    part('routers', '🗂️', 'Routers, and how a path finds its handler', '''
<p>A large post office does not sort all letters at one table. The first person looks only at the country and throws the letter into a sack. In that country somebody looks at the city, and in the city somebody looks at the street. Nobody needs to know the whole address. Each table has a short list of its own, and the lists can be changed without asking the other tables.</p>
<p>An Express app with 80 routes in one file is the single table. It works, but two people who change it on the same day get in each other's way, and nobody can say what belongs together. A <b>router</b> is one of the smaller tables. You make it with <code>Router()</code>, you give it routes and middleware just like an app, and then you <b>mount</b> it, which means that you hang it under a path with <code>app.use("/api/menu", menu)</code>. The app looks at the beginning of the address and passes the ticket to the router. The router sees only the rest. There is one difference to the post office. A letter that lands in the wrong sack is lost, but a request that no route of the router wants comes back and goes on along the list of the app.</p>
<h3>Reading an address</h3>
<p>Take the address <code>/api/menu/2?veg=true</code>. Everything after the question mark is the <b>query string</b>, a list of options. It takes no part in choosing the route, and Express puts it into <code>req.query</code>. What stands before it is the path. A route may leave a gap in its path by writing a colon and a name. <code>/:id</code> fits any single piece between two slashes and stores it under the name <code>id</code> in <code>req.params</code>. Two facts about this are easy to miss. The stored value is always text, so the 2 from the address is <code>"2"</code>, and comparing it with the number 2 by <code>===</code> gives false. And it is whatever the sender typed, so it can be <code>abc</code> or 5,000 characters long.</p>
<p>Here is a menu router, a second router for the orders of a table, and two routes with the newer path syntax. The client then asks for seven addresses.</p>
[[routers]]
<p>The menu router never mentions <code>/api/menu</code>. If you mounted it under <code>/v2/menu</code> as well, both would work. The first answer used the option <code>veg</code> from the query string to leave out the chicken. The third asked for dish 9, which does not exist. The route did fit, so this 404 is one that our own code sent, with our own text. Remember that there are two kinds of 404: no such address, and no such thing at this address.</p>
<p>The orders router is mounted on a path that has a gap of its own, <code>/api/tables/:table/orders</code>. The gap is filled by the app, before the router begins. A router does not see the gaps of its parent unless you ask for it with <code>mergeParams: true</code>. Without that option, <code>req.params.table</code> would be undefined and the answer would silently lose the table number.</p>
<h3>Gaps for many pieces, and pieces that may be missing</h3>
<p>Sometimes a gap must take several pieces, for example a folder and a file. In Express 5 you write a star and a name, <code>/files/*filepath</code>. Look at the answer for <code>/files/2026/december/bill.pdf</code>. The value is a list with three texts and not one text with slashes. If you need the text, join the list with <code>"/"</code>. And if you open a file with it, check first that the result is still inside the folder you meant, because the sender chooses these pieces.</p>
<p>A piece that may be missing goes into curly brackets. <code>/report{.:format}</code> fits <code>/report</code> and also <code>/report.csv</code>. The two lines in the server log are attempts with the spelling of Express 4, a bare star and a question mark. Express 5 refuses them, and it does so while the server starts. This is a kindness. A path that means something else than you think is worse than a server that will not start on your own machine.</p>
<h3>The first one that fits wins</h3>
<p>The list is still a list. Express does not look for the best route. It takes the first one that fits. Type addresses into the animation and watch where the search ends. Start with the one that is already there, because it contains a real and very common mistake.</p>
<div class="viz" data-viz="ndroute"></div>
<p>The address asks for <code>special</code>, and there is a route with exactly that word. But the route with the gap stands above it, and the gap accepts any word, also this one. So the special route can never be reached. No error is reported, neither at the start nor later. This is how it looks on a real server.</p>
[[shadow]]
<p>The second line shows the trap: the route with the gap answered, with the id <code>special</code>. For the drinks the fixed word was registered first, and the third line is right. The fourth line shows that Express decodes the address for you, so <code>%20</code> became a space. The last line may surprise you. Capital letters and a slash at the end made no difference. Express is generous here unless you make the router with <code>caseSensitive: true</code> or <code>strict: true</code>. It matters when something in front of your server, for example a proxy with a rule for <code>/admin</code>, is less generous and lets <code>/ADMIN</code> pass.</p>
<h3>Under the surface</h3>
<p>When you add a route, a small library named <b>path-to-regexp</b> turns the path into a regular expression, a pattern for text. For each request the router walks along its list and tries one pattern after the other. The work grows with the number of routes above the right one. For a few hundred routes this is far below the time of one database query, and it is not worth your worry. Routers help even here, because a router whose mount path does not fit is skipped as a whole.</p>
<p>Two habits keep a growing app readable. Give each topic one file that exports one router, and mount all routers in one place, so that this place reads like a table of contents. And put middleware that belongs to a topic into its router. <code>orders.use(requireKey)</code> protects everything in the orders file, wherever it is mounted.</p>
<p>It is a common belief that a router makes the code faster or runs separately. It is only a list inside a list. It exists for the people who read the code.</p>
''', qa=True, qa_why='Path syntax decides which URLs a server answers. Tests for wildcard and optional paths catch routes that silently stopped matching after an upgrade.',
        kw=['express.Router', 'Router', 'mount path', 'mergeParams', 'route parameters', 'req.params', 'req.query', 'query string', 'path-to-regexp 8', 'wildcard *splat', 'optional parameter braces', 'route order', 'shadowed route', 'case sensitive routing', 'Express 5 routing']),

    part('async-errors', '⚡', 'Async handlers: who hears it when a promise fails', '''
<p>You bring your coat to the cleaner and get a numbered slip. The slip is not the coat. It is a promise that later there will be either a clean coat or an apology. Now imagine that you drop the slip into a bin on your way home. The machine tears the coat, the cleaner looks for somebody to tell, and there is no one. The bad news exists, but it has no address.</p>
<p>In JavaScript the slip is a <b>promise</b>. An <code>async</code> function gives one back at the moment when it first has to wait. If the work fails later, the promise is <b>rejected</b>, which means that it carries an error. Somebody must hold the promise to hear about it. {{Ch:js-async}} teaches promises from the beginning. Here only one question matters: when a route handler is an async function, who holds its slip.</p>
<h3>The slip that Express 4 threw away</h3>
<p>Almost every real handler waits, for a database, a file or another service. Express 4 was designed before promises were part of JavaScript. It called your handler and did not look at what came back. For handlers that finish at once this was fine, because an error thrown at once can be caught at once. For an async handler it meant that the slip fell into the bin. The next program starts the same small server twice, first with Express 4 and then with Express 5. Its handler fails in the way in which a lost database connection fails. After that the client sends a harmless ping.</p>
[[v4hang]]
<p>With Express 5 the client got a clean 500 and the ping still worked. With Express 4 the client got nothing, and then the ping got nothing either, because the process had ended with code 1. Node.js itself did that. It noticed a rejected promise that nobody held, called an <b>unhandled rejection</b>, and since <a href="https://nodejs.org/en/blog/release/v15.0.0" target="_blank" rel="noopener">version 15 of October 2020</a> it treats this as a crash. With older versions the process survived, and the request simply hung until the client lost patience. Both are bad. People protected themselves with a wrapper function around every single handler, and a route where somebody forgot the wrapper was a small bomb.</p>
<h3>What Express 5 does instead</h3>
<p>The change is tiny. Express 5 looks at the value that your handler returns. If it is a promise, Express attaches a listener for the bad news, and that listener calls <code>next(error)</code>. In the source of its router this is one line: <code>ret.then(noop, error =&gt; next(error))</code>, give or take a detail. From there the error takes the way that you already know, over all ordinary stations to the error handler. So this code is complete, without <code>try</code> and without a wrapper.</p>
[[async]]
<p>Five requests, and all five were answered. User 7 exists. User 8 does not, and the handler said so with a 404, which is an ordinary answer and not an error. The id <code>boom</code> made the pretended database fail. The error was thrown inside <code>findUser</code>, went up through the <code>await</code> into the handler, out of the handler as a rejected promise, and Express passed it on. The server log shows its message, and the client got a general sentence. The fifth request proves that the process survived.</p>
<p>The fourth request took a different road. <code>/legacy</code> uses a timer with a callback, as older libraries do. When the timer runs, the handler has long returned, so there is no promise and nobody above it to catch anything. Such code must hand the error over by itself with <code>next(err)</code>.</p>
<h3>Follow the bad news</h3>
<p>In the animation you choose the version and the way in which the handler fails. Watch the third column, the process. When it ends, every customer is affected and not only the one with the failing request.</p>
<div class="viz" data-viz="ndasync"></div>
<p>Of the eight combinations, only three end well: the awaited call in Express 5, and the timer that calls <code>next(err)</code> in both versions. The other five end the process. The new version repaired one kind of failure, the most frequent one. It cannot repair what it cannot see.</p>
<h3>The promise that nobody waits for</h3>
<p>That leaves one trap for Express 5 users, and it is easy to walk into. Suppose that after an order you want to send an email, and the customer should not have to wait for it. So you start the email and leave out the <code>await</code>. This is called fire and forget. Compare the two routes, which differ in one word.</p>
[[forget]]
<p>Both customers got their 201 at once. The mail server refused both emails. In the first route the promise had its own <code>.catch</code>, and the failure became one line in the log. In the second nobody held the promise, and Node.js ended the process. The third order, from somebody who had nothing to do with emails, was refused. An email that did not go out closed the shop.</p>
<p>So the rule is short. Every promise needs somebody who holds it. Return it, await it, or give it a <code>.catch</code> of its own. For work that must not get lost, such as a receipt, even a <code>.catch</code> is not enough, because a restart would forget it. Such work belongs in a queue, and a later chapter of this module builds one.</p>
<h3>Waiting is cheap, working is not</h3>
<p>There is one more thing that <code>async</code> does not do for you. While a handler waits, the one worker of Node.js serves other requests. While a handler computes, it serves nobody. The next server has a route that keeps the processor busy for one second, and the client measures how long a ping takes beside it.</p>
[[block]]
<p>Alone, the ping is answered in under 50 milliseconds. Sent 100 milliseconds after the busy request, it takes about 900, which is exactly the rest of that second. Writing the word <code>async</code> in front of the busy handler would change nothing. The remedy is to move heavy computing to a worker thread, which {{ch:js-node-deep}} shows, or to make it unnecessary.</p>
<h3>How you notice it, and a wrong belief</h3>
<p>In production, a process that restarts again and again with the word unhandled in its last log lines is the sign of a promise without a holder. Do not silence it with a global handler that swallows everything, because then you lose the news as well. Find the call and give it an owner. In TypeScript projects, the lint rule <code>no-floating-promises</code> finds such calls before they run.</p>
<p>Some teams keep wrapping each handler in <code>try</code> and <code>catch</code> after moving to Express 5, because it feels safer. If the <code>catch</code> only sends a 500, it does what Express already does, only in 80 places and in 80 slightly different ways. Catch an error where you can do something useful with it, for example try a second address, and let all the others travel to the one handler at the end.</p>
''', kw=['async await', 'async handler', 'rejected promise', 'unhandled rejection', 'next(err)', 'Express 5 async errors', 'express-async-handler', 'fire and forget', 'floating promise', 'event loop blocking', 'process exits code 1']),

    part('validate', '🛂', 'Check every request at the door with zod', '''
<p>At a border an officer looks at every passport. The officer does not ask whether you seem honest. There is a list: a photo, a date that has not passed, a stamp of the right kind. Whoever has everything goes through, and inside the country nobody checks again at every street corner. Whoever does not is stopped at the border, and is told what is missing.</p>
<p>A request comes from a stranger. Your own web page may send tidy data, but anyone can send anything to your address with one line in a terminal. The border is a check that runs before your handler. The passport is the body, the query string or the path. The list of rules is called a <b>schema</b>. The comparison is weak in one point: a border officer returns the same passport to you, while a good schema gives you back a new and cleaned copy, and you should use that copy from then on.</p>
<h3>What happens without the check</h3>
<p>Imagine a handler that takes <code>req.body.qty</code> and multiplies it by the price. With 2 it works. With <code>"2"</code> JavaScript quietly turns the text into a number, and it works again, by luck. With -3 the customer gets money back. With <code>"two"</code> the total is <code>NaN</code>, and the database refuses it with a message about types, or worse, does not refuse it. And if the handler stores the whole body, a sender can add a field of their own, such as <code>"admin": true</code>. If your table happens to have a column with that name, a stranger has just made themselves an administrator. This is called <b>mass assignment</b>, and it needs no cleverness at all.</p>
<p>The answer most people write first is a row of <code>if</code> lines at the top of the handler. For three fields that is nine or ten lines, and the next handler gets a slightly different copy of them. So we want to describe the shape once, as data, and let one function do the checking. That is what the library <b>zod</b> offers. You build a schema from small parts that read like a sentence, and <code>safeParse</code> compares a value with it. The result says either <code>success: true</code> with clean <code>data</code>, or <code>success: false</code> with a list of <code>issues</code>.</p>
<h3>One middleware for all routes</h3>
<p>The file <code>validate.mjs</code> below is a small factory. You give it the schemas for the parts of a request, and it returns a middleware. Note that it collects the issues of all parts before it answers. A form that reveals one mistake at a time is a nuisance, and an API is no different.</p>
[[validate]]
<p>Read the answers one after the other. In the first order the dish came as <code>"  Dosa "</code> with spaces around it, and it is stored as <code>"Dosa"</code>. That was <code>trim()</code>, which cleans before the length is checked. The second order had three faults, and all three are in one answer, each with its place and a sentence. The handler never ran. Then the page number: the text <code>"3"</code> became the number 3, minus one was refused, and a missing page became 1, because the schema has a default.</p>
<p>The line with <code>try-assign</code> shows a change in Express 5 that surprises people. You might want to write the clean values back into <code>req.query</code>. That is not possible, because <code>req.query</code> is now computed each time you read it and cannot be set. So this middleware puts the clean data into a property of its own, <code>req.valid</code>. This has a second advantage. A handler that uses <code>req.valid.body</code> cannot be reached without the check, because without it the property does not exist.</p>
<p>The last request sent 20,000 characters. <code>express.json({ limit: "10kb" })</code> stopped reading and the answer was 413, content too large. Without a limit of your own the default is 100 kilobytes. The answer is an HTML page and not JSON, because the error came from Express and we have no error handler yet. The next part repairs that.</p>
<h3>Play the stranger</h3>
<p>Now you send the order. Type each value as it would stand in JSON, with quotes for text. Try to get a bad order past the officer, and then change the two switches and try again.</p>
<div class="viz" data-viz="ndzod"></div>
<p>With the strict settings very little gets through. The switch to coercion opens a side door, and this deserves a closer look.</p>
<h3>Converting is not checking</h3>
<p>Values from the address are always text, so a page number must be converted. zod does that with <code>z.coerce.number()</code>, which first applies <code>Number(...)</code> and then checks. A JSON body is different. JSON has real numbers and real booleans, so a text where a number belongs is a mistake of the sender. This program shows what conversion does with odd values.</p>
[[coerce]]
<p>The third line is the trap. An empty text became 0. Somebody who left a field empty has ordered zero dishes, or paid zero rupees, and no error was reported. The fifth line is worse. The text <code>"false"</code> became true, because in JavaScript every text that is not empty counts as true. For switches in an address use <code>z.stringbool()</code>, which knows the words. The last two lines compare the two kinds of objects. A plain <code>z.object</code> drops fields that it does not know. <code>z.strictObject</code>, or the older spelling <code>.strict()</code> used above, reports them.</p>
<p>To choose between the two, ask who sends the request. If it is your own front end, strict is a gift, because a spelling mistake in a field name is reported at once. If hundreds of foreign clients send you data, a strict schema breaks all of those that add a harmless extra field. Dropping is then the kinder choice, and it is just as safe, as long as you use the clean copy.</p>
<h3>What it costs, and where it ends</h3>
<p>Checking a small order takes microseconds. Checking a list with 50,000 rows takes long enough to hold up everybody else, so limit the size of the body and the length of lists with <code>.max()</code>. A limit only helps when it is a valid one. In October 2026 Express 5.3.0 took in the repair of <a href="https://www.cve.org/CVERecord?id=CVE-2026-12590" target="_blank" rel="noopener">CVE-2026-12590</a>: before it, a misspelled <code>limit</code> was ignored in silence and bodies of any size were accepted. Since then a wrong value stops the server at the start. Send one body that is too large in a test, and you will know that your limit works.</p>
<p>A schema knows the form of the data and not its truth. It can say that <code>dish</code> is a text of 2 to 40 characters. It cannot say whether the kitchen has that dish, or whether this customer may cancel that order. Such questions need the database, and they belong in the handler or behind it.</p>
<p>The common wrong belief is that checks in the browser are enough. They are a courtesy to honest users, because they answer faster. They protect nothing, since the sender decides whether your page is used at all.</p>
''', qa=True, qa_why='Boundary values, wrong types, unknown fields and oversized bodies are the first API tests to write. This part shows the exact answers to expect.',
        kw=['zod', 'validation', 'schema', 'safeParse', 'z.coerce', 'z.stringbool', 'strictObject', 'strict schema', 'mass assignment', 'req.query getter', 'express.json limit', 'CVE-2026-12590', '413 Payload Too Large', '400 Bad Request']),

    part('errors', '🚑', 'One error handler, one shape for every mistake', '''
<p>A guest finds a hair in the soup. In a bad restaurant the reaction depends on who stands nearby. One waiter apologises, another argues, a third brings the guest into the kitchen and shows the whole mess. In a good one, every waiter says the same sentence: I will get the head chef. The chef speaks to the guest in calm and general words, and afterwards writes in the kitchen book exactly what happened, with the time and the name of the cook.</p>
<p>The error handler is that chef. The guest is the client, who needs to know three things: whether the mistake was on their side, what they can do, and how to refer to the incident later. The kitchen book is the server log, which needs everything else. Most trouble with errors comes from mixing up these two readers.</p>
<h3>A shape that a program can read</h3>
<p>Without a plan, an API ends up with a different answer for each kind of error. One route sends <code>{"error": "..."}</code>, another <code>{"message": "..."}</code>, the body parser sends an HTML page, as you saw in the last part. Whoever writes the app that calls your API must then write code for each of these forms. So we agree on one shape. There is a standard for it, <a href="https://www.rfc-editor.org/rfc/rfc9457.html" target="_blank" rel="noopener">RFC 9457</a>, called <b>problem details</b>. It has five fields. <code>status</code> repeats the number. <code>title</code> is a short name for the kind of problem and <code>detail</code> a sentence about this case. <code>instance</code> says where it happened. <code>type</code> can hold a link that explains the problem, and <code>about:blank</code> means that the status says it all. You may add fields of your own, and we add a request id. The answer is sent with its own content type, <code>application/problem+json</code>, so a client can tell an error from data without looking inside.</p>
<h3>Two kinds of errors</h3>
<p>Some errors are part of normal life. A dish was sold out, an order number does not exist, a body was not valid. We knew that this would happen, and our own code throws the error on purpose, with a status and a text that is meant for the client. Others are surprises: a property of undefined, a database that does not answer. Nobody wrote a text for these, and their message was written for a programmer. The class <code>HttpError</code> in the program below marks the first kind. Everything that is not marked is treated as the second kind.</p>
[[errors]]
<p>Look at the five answers. Order 42 gave a 404 with the text that our code chose. The content type has <code>problem+json</code> in it. The body with the extra comma, which killed the plain server at the start of this chapter, is now an ordinary 400. <code>express.json()</code> caught the parse error, marked it with the type <code>entity.parse.failed</code> and called <code>next(err)</code>. The fourth answer is the surprise. The client learned that something went wrong and got the number <code>req-4</code>. The log has one line with the same number, and there stands the real reason, with the file and the line. The last request asked for an address that no route wants, and it got the same shape as all the others.</p>
<p>Now see how the pieces are arranged. The function for unknown addresses stands after all routes. A request arrives there only if nobody answered, so being reached is already the proof that nothing was found. Below it, at the very end, stands the error handler. It has four parameters, and Express counts them. A function with three is an ordinary station, even if you call the first one <code>err</code>. So do not remove an unused <code>next</code> from an error handler to please a lint rule. Without the fourth parameter the function is skipped when errors come, and it runs for requests that have none.</p>
<h3>Watch the questions</h3>
<p>The handler asks its questions in a fixed order. Choose an error and compare the two boxes at the bottom, what leaves the building and what stays.</p>
<div class="viz" data-viz="nderr"></div>
<p>The last choice in the list is special, because it is the one case in which there is no good answer.</p>
<h3>When half of the answer has already left</h3>
<p>Some handlers send their answer in pieces, for example a large report. The status and the headers leave together with the first piece. If the work fails after that, it is too late for a 500. The client has already been told 200.</p>
[[half]]
<p>The client saw status 200 and then a connection that broke. That is unpleasant, and it is still the right result, because the alternative is a report that looks complete and is not. The property <code>res.headersSent</code> tells the handler that it is too late, and <code>next(err)</code> passes the error to the handler built into Express, which closes the connection. A client that reads long answers has to treat a broken connection as a failure, even after a 200.</p>
<h3>Why the message stays inside</h3>
<p>It is tempting to send <code>err.message</code> for every error, because it makes your own debugging easier. A message from the database may contain the names of tables, a path on your disk or a piece of somebody's data. For a person who looks for a way in, that is a map. The built in handler of Express sends the whole stack trace while <code>NODE_ENV</code> is anything but <code>production</code>, so set this variable on every real machine. The request id gives you the best of both sides. A customer reads you the id over the phone, and you find the full story in the log in seconds.</p>
<p>There is a price to a central handler. The code that throws and the code that answers are far apart, and a new colleague has to learn that a thrown <code>notFound</code> becomes a 404. Keep the number of error classes small, and keep the handler free of business rules. When it starts to ask which customer this is, something is in the wrong place.</p>
<p>The common wrong belief is that a 500 in the log is a failure of the error handler. It is its success. The failure would be a 200 with an error text inside, because then no monitoring tool, no cache and no client can see that anything is wrong. Let the status tell the truth.</p>
''', qa=True, qa_why='A single error shape lets API tests assert the same fields for every failure, and checking that no stack trace leaks is a standard security test.',
        kw=['error handler', 'four arguments', 'RFC 9457', 'problem details', 'application/problem+json', '404 handler', 'headersSent', 'request id', 'stack trace leak', 'entity.parse.failed', 'NODE_ENV production', 'HttpError']),

    part('upgrade', '⬆️', 'From Express 4 to 5, and the two reports behind the new rules', '''
<p>When a country changes a traffic rule, there are two reasons to read about the accident that caused it. You understand the rule, and you stop feeling that it was invented to annoy you. Several rules of Express 5 have such a history, and if you maintain an older app, you will meet all of them in one afternoon.</p>
<h3>Two reports from September 2024</h3>
<p>The first is about time. You read that path-to-regexp turns each path into a regular expression. Some regular expressions have a weakness. When a text almost fits, the engine tries one way of dividing it, fails, tries another, and the number of ways explodes. On 9 September 2024 the maintainers published <a href="https://github.com/pillarjs/path-to-regexp/security/advisories/GHSA-9wv6-86v2-598j" target="_blank" rel="noopener">CVE-2024-45296</a>. A route with two gaps in one piece, such as <code>/:a-:b</code>, produced a pattern of this kind, and a specially made address could keep the processor busy for a long time. You have seen in the part on async handlers what one busy second does to everybody else. This kind of attack is called ReDoS, denial of service by regular expression. Fixed versions guard against it, and version 8, the one inside Express 5, removed the risky features altogether. That is why you can no longer write your own regular expression inside a path, and why a star needs a name.</p>
<p>The second is about trust. A page often sends the visitor back to where they came from, and the address for this comes from the request. On 10 September 2024 Express reported <a href="https://github.com/expressjs/express/security/advisories/GHSA-qw6h-vgh9-j6wx" target="_blank" rel="noopener">CVE-2024-43796</a>. An untrusted address handed to <code>res.redirect()</code> could, even after cleaning, lead to a script running in the small page that belongs to the redirect. It was fixed in 4.20.0 and 5.0.0. The advice in the report is good for every version: compare the target with a list of addresses that you allow, and send everybody else to the front page.</p>
<h3>What changes in your code</h3>
<p>The next listing has the old form on the left and the new form in the comment beside it.</p>
[[v4]]
<p>Those changes are easy, because the server tells you about most of them. It refuses the paths at the start, and a removed function gives a clear error on its first use. More dangerous are the changes that say nothing. In Express 4, <code>req.body</code> was an empty object when no parser had run. In Express 5 it is <code>undefined</code>, so <code>req.body.title</code> now throws for a request without a body. The <b>query parser</b>, the part that reads the options after the question mark, became simpler. An address like <code>?filter[price]=10</code> used to give a nested object. Now it gives one field with the odd name <code>filter[price]</code>. A filter built on the old form just stops filtering, without any error. The table collects these quiet ones.</p>
<div class="tw"><table class="jt"><tr><th>Area</th><th>Express 4</th><th>Express 5</th></tr>
<tr><td>Body without a parser</td><td><code>req.body</code> is <code>{}</code></td><td><code>req.body</code> is <code>undefined</code></td></tr>
<tr><td>Query parser</td><td>nested objects by default</td><td>simple by default, <code>app.set("query parser", "extended")</code> brings the old one back</td></tr>
<tr><td>Form bodies</td><td><code>extended: true</code> by default</td><td><code>extended: false</code> by default</td></tr>
<tr><td>Status codes</td><td>any number is accepted</td><td><code>res.status()</code> throws outside 100 to 999</td></tr>
<tr><td>Node.js</td><td>0.10 and newer</td><td>18 and newer</td></tr></table></div>
<h3>A calm order of work</h3>
<p>Do the move on a branch, with tests that call the running server. First install version 5 and start it, and repair the paths that it refuses. Then search the code for the removed functions. The package <code>@expressjs/codemod</code> rewrites many of them for you, and the <a href="https://expressjs.com/en/guide/migrating-5.html" target="_blank" rel="noopener">migration guide</a> lists all. Then look for the quiet ones: every use of <code>req.body</code> on a route that also answers GET, and every query with square brackets. Only when all tests are green, delete the wrappers around async handlers, a few at a time. The wrappers do no harm in version 5, so there is no hurry.</p>
<p>If an app has no tests and nobody plans to change it, moving it brings risk and little gain, as long as version 4 still gets security fixes. If you start something new, there is no reason to begin with version 4.</p>
''', qa=True, qa_why='Security testers check redirects for open redirect and script injection, and send long crafted paths to find patterns that block the event loop.',
        kw=['Express 4 to 5', 'migration', 'upgrade', 'codemod', 'app.del', 'res.sendStatus', 'req.param', 'query parser', 'req.body undefined', 'breaking changes', 'CVE-2024-45296', 'ReDoS', 'CVE-2024-43796', 'open redirect', 'res.redirect']),

    part('lab', '🧪', 'Hands on lab and assignments: a notes API', '''
<p>Now you build a service with your own hands. It keeps short notes, and it uses every idea of this chapter once. Plan about an hour. Type the code yourself instead of copying it, because your typing mistakes will show you the error messages while they are still harmless.</p>
<div class="lab"><p><b>Lab: a notes API with tests.</b></p>
<ol><li>Make a folder, and install the packages as in the setup part.</li>
<li>Write <code>app.mjs</code> with a function <code>createApp()</code> that builds the app and does not call <code>listen</code>. A test can then start the app on any free port.</li>
<li>Add a router for <code>/api/notes</code> with list, create, read and delete. Check the body with a strict schema.</li>
<li>Add the function for unknown addresses and the error handler as the last two entries.</li>
<li>Start it with <code>node --watch server.mjs</code> and try it with <code>curl -i localhost:3000/api/notes</code>.</li>
<li>Send a body with a comma too much, and check that the server survives and answers 400.</li>
<li>Write <code>notes.test.mjs</code> with <code>node:test</code>, and run it while the server runs.</li></ol></div>
[[lab]]
<p>All four tests talk to the server over the network, just as a real client does. Look at what they check: the status, the body, a header, and that a second read finds what the first write stored. The answer to a successful delete is 204, which means that all went well and there is nothing to say. The header <code>Location</code> tells the client where the new note lives. When you restart the server, all notes are gone, because they live in a <code>Map</code> in memory. The next chapter moves them into a real database.</p>
<h3>Assignments</h3>
<p>Try each one before you open its solution. Both solutions were run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>Write a middleware that adds a header <code>x-response-time</code> to every answer, with the time that the request took. Your first idea will probably use the event <code>finish</code>. Try it, and find out why it does not work.
<details class="sol"><summary>Solution</summary>[[soltime]]<p>The event <code>finish</code> fires when the answer has left, and by then the headers are gone. The attempt to set one gives <code>ERR_HTTP_HEADERS_SENT</code>, which you see in the log, and the client gets no header. The time must be written at the last moment before the headers leave. Every answer passes through <code>res.writeHead</code>, also the ones sent with <code>res.json</code>, so the middleware puts its own function in front of the original one. For writing a log line, <code>finish</code> is still the right place, because a log needs the final status and does not change the answer.</p></details></div>
<div><b class="lv">Hard</b>Add <code>PATCH /api/notes/:id</code>, which changes only the fields that are sent. The note schema has a default for the body, and zod offers <code>.partial()</code> to make all fields optional. Check with a test that changing the title leaves the body alone.
<details class="sol"><summary>Solution</summary>[[solpatch]]<p>The first answer shows the trap. Only the title was sent, but the body of the note is empty afterwards. The default fills in an empty text for a missing body before <code>.partial()</code> has a say, and that empty text overwrote <code>two litres</code>. The user lost data, and the status was 200. The schema for a change must not have defaults. The better version also refuses an empty change, and it reports the misspelled field <code>titel</code> instead of doing nothing in silence.</p></details></div>
</div>
''', qa=True, qa_why='This is the shape of most API test suites: start the app, call it over HTTP, assert status, headers and body, and clean up.',
        kw=['lab', 'notes API', 'node:test', 'createApp', 'integration test', 'curl', 'CRUD', 'Location header', '204 No Content', 'PATCH', 'partial schema', 'response time header', 'assignments', 'solutions']),

    part('recap', '🧭', 'The chapter in one walk', '''
<p>Follow one request through everything you built. It enters a list of functions and meets them in the order in which you registered them. A logger notes it, a key check may send it away, and a body parser reads its text with a limit on the size. A router with a fitting mount path takes it, and there the first route that fits wins, so fixed words stand above gaps. In front of the handler a schema turns strange data into clean data or into a list of issues. The handler does the one thing that is special to your service. If it fails, even after waiting, Express 5 hears it and passes the error to the last function in the list, which gives the client a calm answer and the log the whole truth.</p>
<p>Three sentences carry most of the weight. Every function must answer or call <code>next()</code>. Every promise needs somebody who holds it. Every value from outside is a stranger until a schema has looked at it.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>a request hangs, no error anywhere</td><td>a middleware that neither answers nor calls <code>next()</code></td></tr>
<tr><td><code>ERR_HTTP_HEADERS_SENT</code></td><td>a missing <code>return</code> in front of an answer</td></tr>
<tr><td>the wrong handler answers</td><td>a gap such as <code>/:id</code> above a fixed word</td></tr>
<tr><td>the process ends with an unhandled rejection</td><td>a promise without <code>await</code> and without <code>.catch</code></td></tr>
<tr><td>an HTML page where JSON was expected</td><td>no error handler of your own, or it does not stand last</td></tr>
<tr><td>all requests become slow together</td><td>one handler that computes for too long</td></tr></table></div>
<p>If you want to see these ideas one level higher, the System Design subject has chapters on designing APIs and on what happens when parts of a system fail. They are an optional read. The next chapter stays close to the code and gives our notes a home that survives a restart.</p>
''', kw=['recap', 'summary', 'Express checklist', 'troubleshooting Express', 'request lifecycle']),
]

INFO = {'title': 'The kitchen of a web server', 'panels': [
    panel([['e', '🎫'], ['t', 'app.use(logger)', {'b': 1, 'size': 11}]], 'Stations', 'Middleware runs in order.', 'Each one calls next().'),
    panel([['e', '🗂️'], ['t', 'Router()', {'b': 1}]], 'Sections', 'Routers group routes.', 'Mount them under a path.'),
    panel([['e', '🛂'], ['t', 'safeParse(body)', {'b': 1, 'size': 11}]], 'Check', 'zod checks every field.', 'Unknown fields are refused.'),
    panel([['e', '👩‍🍳'], ['t', '(err, req, res, next)', {'b': 1, 'size': 10}]], 'Head chef', 'One error handler, last.', 'Problem details for all.')],
    'remember': 'Register middleware in the order a request should meet it, let Express 5 catch async errors, validate at the edge with zod, and finish with a 404 middleware and one error handler.'}

REAL = [
    ['⏱️', 'path-to-regexp, 9 September 2024', 'A path with two gaps in one piece could keep the processor busy for a long time. <a href="https://github.com/pillarjs/path-to-regexp/security/advisories/GHSA-9wv6-86v2-598j" target="_blank" rel="noopener">CVE-2024-45296</a> is the reason why Express 5 refuses regular expressions and unnamed stars in paths.'],
    ['↪️', 'Express, 10 September 2024', 'An untrusted address in <code>res.redirect()</code> could lead to a script in the redirect page. <a href="https://github.com/expressjs/express/security/advisories/GHSA-qw6h-vgh9-j6wx" target="_blank" rel="noopener">CVE-2024-43796</a> was fixed in 4.20.0 and 5.0.0, and the advice is a list of allowed targets.'],
    ['📏', 'body-parser, 2026', 'A misspelled size limit was ignored in silence, so bodies of any size were accepted. <a href="https://www.cve.org/CVERecord?id=CVE-2026-12590" target="_blank" rel="noopener">CVE-2026-12590</a> was repaired in the version that Express 5.3.0 brings, where a wrong limit stops the server at the start.'],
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
    say('lab', 'Lab', 'Build a notes API with a router, zod, a 404 middleware and an error handler, then test it over real HTTP with node test.',
        'Router, zod, 404 middleware और error handler के साथ notes API बनाएं, फिर node test से असली HTTP पर test करें।',
        'Router, zod ಜೊತೆ notes API ನಿರ್ಮಿಸಿ ಮತ್ತು node test ಮೂಲಕ ಪರೀಕ್ಷಿಸಿ.',
        'Router, zod ସହ notes API ତିଆରି କରି node test ରେ ପରୀକ୍ଷା କରନ୍ତୁ।',
        'ابنِ واجهة ملاحظات بموجه وzod ووسيط 404 ومعالج أخطاء، ثم اختبرها عبر HTTP حقيقي باستخدام node test.',
        'Baue eine Notiz-API mit Router, zod, 404-Middleware und Fehlerhandler und teste sie über echtes HTTP mit node test.'),
    say('recap', 'Recap', 'Every function answers or calls next. Every promise needs somebody who holds it. Every value from outside is a stranger until a schema has checked it.',
        'हर function जवाब देता है या next बुलाता है। हर promise को कोई थामे। बाहर से आई हर value तब तक अजनबी है जब तक schema उसे जाँच न ले।',
        'ಪ್ರತಿ function ಉತ್ತರಿಸುತ್ತದೆ ಅಥವಾ next ಕರೆಯುತ್ತದೆ. ಪ್ರತಿ promise ಗೆ ಯಾರಾದರೂ ಬೇಕು.',
        'ପ୍ରତି function ଉତ୍ତର ଦିଏ କିମ୍ବା next ଡାକେ। ପ୍ରତି promise କୁ କେହି ଧରିବା ଦରକାର।',
        'كل دالة تجيب أو تستدعي next. كل وعد يحتاج إلى من يمسك به. كل قيمة من الخارج غريبة حتى يفحصها مخطط.',
        'Jede Funktion antwortet oder ruft next auf. Jedes Promise braucht jemanden, der es hält. Jeder Wert von außen ist fremd, bis ein Schema ihn geprüft hat.'),
    say('practice', 'Hands-on', 'Practise a middleware runner, Express 5 path matching, a validation helper and a problem details mapper.',
        'Middleware runner, Express 5 path matching, validation helper और problem details mapper का अभ्यास करें।',
        'Middleware runner, path matching, validation ಅಭ್ಯಾಸ.',
        'Middleware runner, path matching, validation ଅଭ୍ୟାସ।',
        'تدرّب على مشغل وسائط ومطابقة مسارات Express 5 ومساعد تحقق ومحوّل تفاصيل المشكلة.',
        'Übe einen Middleware-Runner, Express 5 Pfadabgleich, einen Validierungshelfer und einen Problem-Details-Mapper.'),
]

QUIZ = spread([
    quiz('e', 'In what order does Express run middleware and routes?', ['In the order in which they were registered', 'Alphabetically by path', 'First all routes, then all middleware', 'All at the same time'], 0, 'One list.', 'Every request walks one list from top to bottom. It is tempting to think that middleware and routes live in two lists, but app.use and app.get add to the same one. Nothing is sorted, and the walk is one step after the other.'),
    quiz('e', 'A middleware sends no answer. What must it do?', ['Call next()', 'Return true', 'Throw an error', 'Call res.end()'], 0, 'Pass the ticket on.', 'Without next() and without an answer the request hangs. Express ignores returned values, so true does nothing. Throwing would turn a healthy request into an error, and res.end() would answer with an empty page.'),
    quiz('e', 'How does Express know that a function is an error handler?', ['It has four parameters', 'Its first parameter is called err', 'Its name ends with Handler', 'It is the last one in the list'], 0, 'Express counts.', 'Only the number of parameters matters. The names are free, so a function with three parameters is an ordinary one even if the first is called err. It should stand last, but the place alone does not make it an error handler.'),
    quiz('m', 'An async handler in Express 5 throws after an await. What happens?', ['Express hears the rejected promise and runs the error handler', 'The request hangs until the client gives up', 'The process ends at once', 'Express calls the handler again'], 0, 'Who holds the slip.', 'Express 5 listens to the promise that the handler returns. Hanging and ending were the results in Express 4, depending on the version of Node.js. Express never repeats a handler, because it might charge a customer twice.'),
    quiz('m', 'A handler calls sendEmail() without await and without .catch, and answers 201. The email fails. What happens in Express 5?', ['The process ends, because nobody holds the promise', 'The client gets a 500', 'The error handler logs it', 'Nothing, the error disappears'], 0, 'Express only sees what you return.', 'This promise never reached Express, so the error handler cannot know about it, and the 201 has already left. Node.js treats a rejected promise without a holder as a crash since version 15.'),
    quiz('m', 'The routes are /dishes/:id and then /dishes/special. Which one answers GET /dishes/special?', ['/dishes/:id, because it stands first and fits', '/dishes/special, because it is more exact', 'Both, one after the other', 'Neither, Express reports a conflict'], 0, 'First, not best.', 'A gap accepts every word. Express takes the first route that fits and does not look for a better one, although some other frameworks do. It gives no warning either, so put fixed words above gaps.'),
    quiz('m', 'Which path fits every file under /files in Express 5?', ['/files/*filepath', '/files/*', '/files/(.*)', '/files/:path?'], 0, 'A star needs a name.', 'The value then stands in req.params.filepath as a list of pieces. The other three are spellings from Express 4, and Express 5 refuses them when the route is added.'),
    quiz('m', 'What is <code>req.body</code> in Express 5 when no body parser ran?', ['undefined', '{}', 'null', 'an empty string'], 0, 'It changed.', 'In Express 4 it was an empty object, and that is why older code reads req.body.title without fear. In Express 5 the same line throws for a request without a body.'),
    quiz('h', 'A form sends an empty text for the price, and the schema says z.coerce.number(). What does the handler get?', ['0', 'A validation error', 'NaN', 'undefined'], 0, 'Number("") in JavaScript.', 'Coercion applies Number(...) first, and Number("") is 0, which is a fine number for the check that follows. An error would be the result of z.number(). NaN comes from words such as three, and it is refused.'),
    quiz('h', 'An error happens after half of a report was sent with status 200. What is the right thing to do?', ['Pass the error on, so that Express closes the connection', 'Send status 500 now', 'Send the word ERROR as the last line', 'Answer again from the start'], 0, 'The status has left the building.', 'A status can be sent only once. A 500 at this point gives ERR_HTTP_HEADERS_SENT. A last line with ERROR looks like a complete answer to every program that does not read it. A broken connection is something that every client can notice.'),
    quiz('h', 'A bug causes a 500. What should the answer contain?', ['A general sentence and a request id', 'The message of the error', 'The stack trace, so that users can report it', 'Status 200 and an error field'], 0, 'Two readers, two texts.', 'The message and the stack may name files, tables and versions, and they belong in the log. The id connects the answer with that log line. A 200 with an error inside hides the failure from caches and monitoring.'),
    quiz('h', 'Why can one slow regular expression in a route slow down every user?', ['One event loop runs all handlers, and while it computes nobody else is served', 'It uses up the disk', 'It closes the port', 'Express runs each route once for every user'], 0, 'One worker for all tickets.', 'Waiting lets others in, computing does not. In the measurement of this chapter a ping beside a busy second took about 900 milliseconds instead of fewer than 50. That is why path-to-regexp treated such patterns as a security problem.'),
])

CALC = [
    calc('e', 'A request passes 3 middleware functions that all call next(), and then the route handler answers. A 404 function and an error handler stand below. How many functions run?', '4', 'Everything after the answer stays untouched.', ['<span class="eq">3 + 1 = 4</span>', 'The 404 function and the error handler never run for this request.']),
    calc('e', 'express.json has a limit of 10 kB, which is 10,240 bytes. A body has 20,000 bytes. By how many bytes is it too large?', '9760', 'Subtract.', ['<span class="eq">20000 − 10240 = 9760</span>']),
    calc('m', 'A handler computes for 1,000 ms. A ping arrives 250 ms after it started and needs 2 ms itself. After how many milliseconds does the ping get its answer?', '752', 'It first waits for the rest of the second.', ['<span class="eq">1000 − 250 = 750 ms</span> of waiting', '<span class="eq">750 + 2 = 752 ms</span>']),
    calc('m', 'A server gets 400 requests per second, and each needs 5 ms of computing on the event loop. What percentage of one event loop would that need?', '200', 'Computing time per second, divided by 1,000 ms.', ['<span class="eq">400 × 5 = 2000 ms</span> of work in each second', '<span class="eq"><span class="fr"><i>2000</i><i>1000</i></span> = 200 %</span>', 'One loop can give at most 100 percent, so requests pile up. Two or more processes are needed.']),
    calc('m', 'An email service refuses 1 in 2,000 emails. A shop sends 6,000 emails a day without await and without .catch. How many times a day does the process end because of that, on average?', '3', 'Each refused email is an unhandled rejection.', ['<span class="eq">6000 ÷ 2000 = 3</span>', 'A failure rate that looks tiny is a restart every eight hours.']),
    calc('h', 'A field qty may be a whole number from 1 to 20. A tester sends the values on both edges and the ones right outside. How many requests is that?', '4', 'Two at each edge.', ['0 and 1 at the lower edge, 20 and 21 at the upper edge', '<span class="eq">2 + 2 = 4</span>']),
    calc('h', 'An API gives 2,000,000 answers a day, and 0.05 percent are 500 errors. How many log lines with a stack trace does that make a day?', '1000', '0.05 percent is 0.0005.', ['<span class="eq">2000000 × 0.0005 = 1000</span>', 'Nobody reads 1,000 lines a day, so group them by message and look for a new one.']),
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
    'module': MODULE, 'minutes': 60, 'css': ['spring.css'], 'widgets': ['nodeviz.js'], 'added': '2026-12-25',
    'lead': 'Express is the most used web framework on Node.js, and Express 5 is the first major version in ten years. This chapter starts where the small Express app of the HTTP chapter stopped and builds a service a team can trust: middleware in the right order, routers that keep a big app tidy, async handlers that cannot hang a request, zod validation at the edge, and one error handler that answers with problem details. Every server here was started for real, and every output is what it printed.',
    'desc': 'Express 5 in depth: middleware order and next(), express.Router and mergeParams, the path-to-regexp 8 syntax with named wildcards and optional braces, native async error handling, zod validation middleware, RFC 9457 problem details, a 404 handler, upgrading from Express 4, CVE-2024-45296 and CVE-2024-43796, and a notes API lab with node:test.',
    'summary': 'Middleware order with a real server log and an animated chain, routers and mergeParams, Express 5 named wildcards and optional parts, async errors in Express 4 against 5, zod validation with strict schemas and body limits, one problem details error handler, the Express 4 to 5 checklist, the reports behind the new rules, and a notes API lab tested over HTTP.',
    'keywords': ['Express 5', 'middleware', 'next()', 'Router', 'mergeParams', 'path-to-regexp', 'async errors', 'zod', 'validation', 'error handler', 'RFC 9457', 'problem details', 'Express 4 to 5', 'CVE-2024-45296', 'node:test'],
    'qa_intro': 'API testers get the most from the middleware order, validation and error parts: they tell you which requests skip a check, which boundary values to send, and the exact error shape to assert.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
