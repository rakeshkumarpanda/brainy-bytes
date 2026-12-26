# Chapter: Fastify 5 and Hono 5 beside Express and NestJS. JSON Schema and coercion, response schemas measured against
# JSON.stringify, plugins and encapsulation, Hono on Web Standards, Hono 4 to 5, an honest race, how to choose and how to move.
# Every program runs with inject(), app.request() or a real port. Node.js runs the TypeScript itself, tsc only checks the types.
# race, fast: the text holds for Node.js 26. If a new version changes the order in the output, the lesson must be read again.
# Widgets: assets/nodeviz3.js (ndstencil, ndwalls, ndplace, ndshare, ndpick).
from kit import part, show, say, quiz, calc, ex, panel, srv, nest, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

CODES = {}
PKG = '{ "type": "module" }'
TSC = '{"compilerOptions": {"target": "es2024", "module": "nodenext", "strict": true, "noEmit": true, "skipLibCheck": true, "allowImportingTsExtensions": true, "erasableSyntaxOnly": true, "types": ["node"]}, "include": ["*.ts"]}'


def ts(files, label, main='main.ts', **kw):
    """TypeScript that Node.js runs itself. tsc checks the types first and writes nothing."""
    kw.setdefault('show', list(files))
    return srv({'package.json': PKG, 'tsconfig.json': TSC, **files}, label, pre=f'tsc -p . && node {main}', shown_cmd=f'$ npx tsc -p . && node {main}', **kw)


CODES['first'] = ts({'app.ts': r'''
import Fastify from "fastify";

const dishes = [{ id: 1, name: "Idli", price: 60 }, { id: 2, name: "Masala dosa", price: 90 }];

export const app = Fastify();

const params = { type: "object", required: ["id"], properties: { id: { type: "integer" } } };
const newDish = {
  type: "object", required: ["name", "price"], additionalProperties: false,
  properties: { name: { type: "string", minLength: 2 }, price: { type: "integer", minimum: 1 } },
};

app.get<{ Params: { id: number } }>("/dishes/:id", { schema: { params } }, async (req, reply) => {
  const dish = dishes.find(d => d.id === req.params.id);                     // a number already, no parseInt
  return dish ?? reply.code(404).send({ message: "There is no such dish" });
});

app.post<{ Body: { name: string; price: number } }>("/dishes", { schema: { body: newDish } }, async (req, reply) => {
  const dish = { id: dishes.length + 1, ...req.body };
  dishes.push(dish);
  reply.code(201);
  return dish;                                                               // what is returned is sent
});
''', 'main.ts': r'''
import { app } from "./app.ts";

const ask = async (method: "GET" | "POST", url: string, payload?: object | string) => {
  const res = await app.inject({ method, url, payload, headers: payload ? { "content-type": "application/json" } : {} });   // no port is opened
  console.log(method.padEnd(4), url.padEnd(11), (payload ? JSON.stringify(payload) : "").padEnd(31), res.statusCode, res.body);
};
await ask("GET", "/dishes/1");
await ask("GET", "/dishes/9");
await ask("GET", "/dishes/abc");
await ask("POST", "/dishes", { name: "Vada", price: 40 });
await ask("POST", "/dishes", { name: "Vada" });
await ask("POST", "/dishes", { name: "V", price: 0 });
await ask("POST", "/dishes", "{ name: ");
'''}, 'A menu with Fastify')

CODES['strict'] = ts({'main.ts': r'''
import Fastify from "fastify";

const schema = { body: {
  type: "object", required: ["price"], additionalProperties: false,
  properties: { price: { type: "integer", minimum: 0 }, tags: { type: "array", items: { type: "string" } } },
} };
const usual = Fastify();
const strict = Fastify({ ajv: { customOptions: { coerceTypes: false, removeAdditional: false } } });
for (const app of [usual, strict]) app.post("/", { schema }, async req => req.body);

for (const body of [{ price: "80" }, { price: true }, { price: null }, { price: 80, tags: "hot" }, { price: 80, admin: true }]) {
  const answers = await Promise.all([usual, strict].map(app => app.inject({ method: "POST", url: "/", payload: body })));
  console.log(JSON.stringify(body).padEnd(27), ...answers.map(r => r.statusCode === 200 ? "200 " + r.body.padEnd(28) : `${r.statusCode} ${r.json().message}`));
}
'''}, 'The guard who corrects your slip')

CODES['stencil'] = ts({'main.ts': r'''
import Fastify from "fastify";

const guest = { id: 7, name: "Ravi", points: "120", phone: "98450 00000", passwordHash: "scrypt$9f2c", since: new Date("2026-01-05") };
const response: Record<number, object> = { 200: {
  type: "object", required: ["id", "name"],
  properties: { id: { type: "integer" }, name: { type: "string" }, points: { type: "integer" }, since: { type: "string", format: "date" } },
} };
const app = Fastify();
app.get("/open", async () => guest);                                         // no schema for the answer
app.get("/stencil", { schema: { response } }, async () => guest);
app.get("/broken", { schema: { response } }, async () => ({ id: 7, points: 3 }));   // the name was forgotten
app.get("/later", { schema: { response } }, async (req, reply) => reply.code(202).send(guest));   // no stencil for 202

for (const path of ["/open", "/stencil", "/broken", "/later"]) {
  const res = await app.inject(path);
  console.log(path.padEnd(8), res.statusCode, res.body);
}
'''}, 'Only what has a hole is printed')

CODES['fast'] = ts({'main.ts': """
import fastJson from "fast-json-stringify";

const dish = { type: "object", properties: { id: { type: "integer" }, name: { type: "string" }, price: { type: "integer" }, since: { type: "string", format: "date" } } } as const;
const small = (id: number) => ({ id, name: "Masala dosa", price: 90, since: "2026-01-05" });
const row = (id: number) => ({ ...small(id), since: new Date("2026-01-05"),    // as it comes from the database, with 12 columns that no guest needs
  ...Object.fromEntries(Array.from({ length: 12 }, (_, i) => ["note_" + i, "for the kitchen only"])) });

const one = fastJson(dish), many = fastJson({ type: "array", items: dish }), list = (make: (id: number) => object) => Array.from({ length: 1000 }, (_, i) => make(i));
const cases: [string, (value: any) => string, object][] = [
  ["one plain dish", one, small(1)], ["1,000 plain dishes", many, list(small)], ["1,000 full rows", many, list(row)],
];
const time = (work: () => string) => {                                       // the best of 15 rounds
  let times = 1, best = Infinity;
  for (let ms = 0; ms < 20; times *= 2) { const from = performance.now(); for (let i = 0; i < times; i++) work(); ms = performance.now() - from; }
  for (let round = 0; round < 15; round++) { const from = performance.now(); for (let i = 0; i < times; i++) work(); best = Math.min(best, (performance.now() - from) / times); }
  return best;
};
for (const [name, stencil, value] of cases) {
  const factor = time(() => JSON.stringify(value)) / time(() => stencil(value));
  const who = factor > 1.5 ? "the stencil is faster" : factor < 0.85 ? "JSON.stringify is faster" : "about equal";
  console.log(`${name.padEnd(18)} | ${who.padEnd(24)} | letters: ${JSON.stringify(value).length} without the stencil, ${stencil(value).length} with it`);
}
"""}, 'Is the stencil faster')

CODES['plugins'] = ts({'main.ts': r'''
import Fastify, { type FastifyInstance } from "fastify";
import fp from "fastify-plugin";

declare module "fastify" { interface FastifyInstance { db: { find(id: number): string }; till: string } }

const app = Fastify();
const seen: string[] = [];
app.addHook("onRequest", async () => { seen.push("door"); });

const database = async (app: FastifyInstance) => {
  await new Promise(done => setTimeout(done, 50));                           // as if it connected to PostgreSQL
  app.decorate("db", { find: (id: number) => "order " + id });
};
const kitchen = async (app: FastifyInstance) => {
  app.addHook("onRequest", async () => { seen.push("kitchen"); });
  app.get("/orders/:id", async req => app.db.find(Number((req.params as { id: string }).id)));
};
const office = async (app: FastifyInstance) => {
  app.decorate("till", "4,200 rupees");                                      // only for this room and the rooms inside it
  app.addHook("onRequest", async (req, reply) => { seen.push("office"); if (req.headers["x-key"] !== "asha") return reply.code(401).send({ message: "Staff only" }); });
  app.get("/till", async () => app.till);
};
app.register(process.argv[2] === "wall" ? database : fp(database, { name: "database" }));
app.register(kitchen, { prefix: "/kitchen" });
app.register(office, { prefix: "/office" });
await app.ready();

for (const [url, key] of [["/kitchen/orders/5", ""], ["/office/till", ""], ["/office/till", "asha"]] as const) {
  const res = await app.inject({ url, headers: { "x-key": key } });
  console.log(url.padEnd(18), res.statusCode, res.body.slice(0, 110), "| hooks:", seen.splice(0).join(", "));
}
console.log("the main hall knows: db", app.hasDecorator("db"), "| till", app.hasDecorator("till"));
'''}, 'Rooms with walls')
CODES['plugins'].update(pre='tsc -p . && node main.ts && echo "--- the database plugin without fp()" && node main.ts wall', shown_cmd='$ npx tsc -p . && node main.ts\n$ node main.ts wall')

CODES['hono'] = ts({'app.ts': r'''
import { Hono } from "hono";
import { defineHandler } from "hono/handler";
import { HTTPException } from "hono/http-exception";
import { z } from "zod";

const dishes = [{ id: 1, name: "Idli", price: 60, cost: 22 }, { id: 2, name: "Masala dosa", price: 90, cost: 35 }];
const Dish = z.object({ id: z.number(), name: z.string(), price: z.number() });

export const app = new Hono();

app.use(async (c, next) => {                                                 // an onion, as in Nest and in Koa
  const from = performance.now();
  await next();
  c.header("x-took", performance.now() - from < 100 ? "less than 0.1 s" : "long");
});
app.get("/dishes/:id", defineHandler({ param: z.object({ id: z.coerce.number().int() }), response: Dish })(async (c, { param }) => {
  const dish = dishes.find(d => d.id === param.id);
  if (!dish) throw new HTTPException(404, { res: Response.json({ message: "There is no such dish" }, { status: 404 }) });
  return dish;                                                               // the schema for the answer takes out the cost
}));

app.post("/dishes", defineHandler({ json: z.strictObject({ name: z.string().min(2), price: z.number().int().positive() }) })(async (c, { json }) => {
  c.status(201);
  return { id: dishes.length + 1, ...json };
}));
''', 'main.ts': r'''
import { serve } from "@hono/node-server";
import { app } from "./app.ts";

const show = async (what: string, res: Response) => console.log(what.padEnd(25), res.status, (await res.text()).slice(0, 170), "|", res.headers.get("x-took"));

const answer = await app.fetch(new Request("http://menu.test/dishes/1"));    // a function: a Request goes in, a Response comes out
await show("GET /dishes/1", answer);
await show("GET /dishes/9", await app.request("/dishes/9"));                 // the short form for tests
await show("GET /dishes/abc", await app.request("/dishes/abc"));
const post = (body: string) => app.request("/dishes", { method: "POST", body, headers: { "content-type": "application/json" } });
await show("POST Vada for 40", await post('{ "name": "Vada", "price": 40 }'));
await show('POST Vada for "40"', await post('{ "name": "Vada", "price": "40" }'));
await show("POST half a text", await post('{ "name": '));

const server = serve({ fetch: app.fetch, port: 0 }, async info => {          // the same function behind a real port of Node.js
  await show("over the network", await fetch(`http://localhost:${info.port}/dishes/2`));
  server.close();
});
'''}, 'A menu with Hono')

CODES['client'] = srv({'package.json': PKG, 'tsconfig.json': TSC, 'app.ts': r'''
import { Hono } from "hono";

const app = new Hono()
  .get("/dishes/:id", c => c.json({ id: Number(c.req.param("id")), name: "Idli", price: 60 }));
export type App = typeof app;                                                // only a type, no code reaches the browser
export default app;
''', 'phone.ts': r'''
import { hc } from "hono/client";
import type { App } from "./app.ts";

const menu = hc<App>("http://menu.test");
const res = await menu.dishes[":id"].$get({ param: { id: "1" } });
const dish = await res.json();
console.log(dish.name, dish.prize);
'''}, 'The phone notices the mistake', client='tsc -p . --pretty false', expect='fail', show=['app.ts', 'phone.ts'], shown_cmd='$ npx tsc -p .')

HONO5 = r'''
import { createRequire } from "node:module";
const name = process.argv[2]!, load = (part: string) => import(name + part);
const { Hono } = await load(""), { setSignedCookie, getSignedCookie } = await load("/cookie");
console.log("Hono", process.argv[3]);

const app = new Hono();
app.onError((e: Error, c: any) => c.text("onError: " + e.message, 500));
app.get("/string", () => { throw "no gas"; });
app.get("/nothing", (c: any) => c.json(undefined));
app.get("/set", async (c: any) => { await setSignedCookie(c, c.req.query("name"), "7", "secret"); return c.text(""); });
app.get("/read", async (c: any) => c.text("guest: " + await getSignedCookie(c, "secret", "guest")));

const ask = async (path: string, cookie = "") => {
  try { const res = await app.request(path, { headers: { cookie } }); return `${res.status} ${JSON.stringify(await res.text())}`; }
  catch (e) { return "thrown out of the app: " + String(e); }
};
console.log("  a handler throws a string: ", await ask("/string"));
console.log("  c.json(undefined):         ", await ask("/nothing"));
const cookie = (await app.request("/set?name=table")).headers.get("set-cookie").split(";")[0];
console.log("  its own signed cookie:     ", await ask("/read", (await app.request("/set?name=guest")).headers.get("set-cookie").split(";")[0]));
console.log("  the cookie table, renamed: ", await ask("/read", cookie.replace("table=", "guest=")));
'''
CODES['hono5'] = ts({'main.ts': HONO5}, 'The same program on Hono 4 and 5')
CODES['hono5'].update(pre='tsc -p . && node main.ts hono4 4.13.28 && node main.ts hono 5.0.5', shown_cmd='$ npx tsc -p .\n$ node main.ts hono4 4.13.28     # installed as hono4@npm:hono@4.13.28\n$ node main.ts hono 5.0.5')


CODES['race'] = nest({'src/servers.ts': r"""
import "reflect-metadata";
import { serve } from "@hono/node-server";
import { Controller, Get, Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { NodeAdapter } from "@nestjs/platform-node";
import express from "express";
import Fastify from "fastify";
import { Hono } from "hono";
import { createServer } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const menu = [{ id: 1, name: "Idli", price: 60 }, { id: 2, name: "Masala dosa", price: 90 }];
const fromDatabase = () => sleep(5, menu);                                   // stands for a query of about 5 ms

const start: Record<string, () => unknown> = {
  "node:http": () => createServer(async (req, res) => {
    const body = JSON.stringify(req.url === "/quick" ? menu : await fromDatabase());
    res.writeHead(200, { "content-type": "application/json", "content-length": Buffer.byteLength(body) }).end(body);
  }).listen(0, ready),
  "Express": () => { const app = express(); app.get("/quick", (req, res) => { res.json(menu); }).get("/query", async (req, res) => { res.json(await fromDatabase()); }); const s = app.listen(0, () => ready.call(s)); },
  "Fastify": async () => { const app = Fastify(); app.get("/quick", async () => menu); app.get("/query", fromDatabase); await app.listen({ port: 0 }); ready.call(app.server); },
  "Hono": () => { const app = new Hono().get("/quick", c => c.json(menu)).get("/query", async c => c.json(await fromDatabase())); const s = serve({ fetch: app.fetch, port: 0 }, () => ready.call(s)); },
  "Nest": async () => {
    @Controller() class Menu { @Get("quick") quick() { return menu; } @Get("query") query() { return fromDatabase(); } }
    @Module({ controllers: [Menu] }) class AppModule {}
    const app = await NestFactory.create(AppModule, new NodeAdapter(), { logger: false }); await app.listen(0); ready.call(app.getHttpServer());
  },
};
function ready(this: any) { process.send!(this.address().port); }
process.on("message", () => process.send!(process.cpuUsage()));           // on request, tells how long it has worked
await start[process.argv[2]!]!();
""", 'race.mjs': r"""
import { fork } from "node:child_process";
import { once } from "node:events";
import http from "node:http";
import net from "node:net";

const names = ["node:http", "Express", "Fastify", "Hono", "Nest"];
const middle = list => [...list].sort((a, b) => a - b)[list.length >> 1];
const servers = await Promise.all(names.map(async name => { const child = fork("dist/servers.js", [name]); return { name, child, port: (await once(child, "message"))[0], work: [], quick: [], query: [] }; }));
const worked = async ({ child }) => { child.send("?"); const [{ user, system }] = await once(child, "message"); return user + system; };

/** Ten connections, ten questions at once on each, for ms milliseconds. The client only counts bytes, so it is hardly ever the slow part. */
function crowd({ port }, ms) {
  const ask = Buffer.from("GET /quick HTTP/1.1\r\nHost: menu.test\r\n\r\n".repeat(10));
  return Promise.all(Array.from({ length: 10 }, () => new Promise(done => {
    const end = performance.now() + ms, socket = net.connect(port, "localhost", () => socket.write(ask));
    let open = 10, count = 0;
    socket.on("data", part => {
      for (let at = -1; (at = part.indexOf("HTTP/1.1 200", at + 1)) >= 0;) { open--; count++; }
      if (open === 0) { if (performance.now() < end) { open = 10; socket.write(ask); } else { socket.destroy(); done(count); } }
    });
  }))).then(counts => counts.reduce((a, b) => a + b));
}
async function wait(port, path) {                                            // one guest alone
  const from = performance.now(); await (await fetch(`http://localhost:${port}${path}`)).text(); return performance.now() - from;
}
for (const s of servers) await crowd(s, 1500);                               // a cold engine is not measured
for (let round = 0; round < 7; round++) for (const s of servers) {           // in turn, so that a bad moment hits all of them
  const before = await worked(s), count = await crowd(s, 400);
  s.work.push((await worked(s) - before) / count);
  for (let i = 0; i < 20; i++) { s.quick.push(await wait(s.port, "/quick")); s.query.push(await wait(s.port, "/query")); }
}
const about = ms => ms < 1 ? "less than 1 ms" : ms < 7 ? "5 to 7 ms" : Math.round(ms) + " ms";
console.log("every server works less than 0.05 ms for an answer:", servers.every(s => middle(s.work) < 50));
for (const s of servers) console.log(`${s.name.padEnd(9)} | works ${(middle(s.work) / middle(servers[0].work)).toFixed(1)} times as long as node:http | one guest waits ${about(middle(s.quick))}, with a query ${about(middle(s.query))}`);
servers.forEach(s => s.child.kill());
"""}, 'Five servers, one menu', show=['src/servers.ts', 'race.mjs'])
CODES['race'].update(pre='tsc -p . && node race.mjs', shown_cmd='$ npx tsc -p . && node race.mjs')

CORE = """
export class NotFound extends Error {}
const dishes = [{ id: 1, name: "Idli", price: 60 }];

export function find(id: number) {                                           // knows nothing about HTTP
  const dish = dishes.find(d => d.id === id);
  if (!dish) throw new NotFound("There is no such dish");
  return dish;
}
export function add(name: string, price: number) {
  const dish = { id: dishes.length + 1, name, price };
  dishes.push(dish);
  return dish;
}
"""
CODES['same'] = ts({'core.ts': CORE, 'edges.ts': """
import { serve } from "@hono/node-server";
import express, { type NextFunction, type Request, type Response } from "express";
import Fastify from "fastify";
import { Hono } from "hono";
import { add, find, NotFound } from "./core.ts";

export function startExpress() {
  const app = express().use(express.json());
  app.get("/dishes/:id", (req, res) => { res.json(find(Number(req.params.id))); });
  app.post("/dishes", (req, res) => { res.status(201).json(add(req.body.name, req.body.price)); });
  app.use((e: Error, req: Request, res: Response, next: NextFunction) => { if (e instanceof NotFound) res.status(404).json({ message: e.message }); else next(e); });
  return new Promise<number>(done => { const s = app.listen(0, () => done((s.address() as { port: number }).port)); });
}
export async function startFastify() {
  const app = Fastify();
  app.get<{ Params: { id: string } }>("/dishes/:id", async req => find(Number(req.params.id)));
  app.post<{ Body: { name: string; price: number } }>("/dishes", async (req, reply) => { reply.code(201); return add(req.body.name, req.body.price); });
  app.setErrorHandler((e, req, reply) => e instanceof NotFound ? reply.code(404).send({ message: e.message }) : reply.send(e));
  return Number(new URL(await app.listen({ port: 0 })).port);
}
export function startHono() {
  const app = new Hono();
  app.get("/dishes/:id", c => c.json(find(Number(c.req.param("id")))));
  app.post("/dishes", async c => { const { name, price } = await c.req.json<{ name: string; price: number }>(); return c.json(add(name, price), 201); });
  app.onError((e, c) => e instanceof NotFound ? c.json({ message: e.message }, 404) : c.text("Internal Server Error", 500));
  return new Promise<number>(done => { serve({ fetch: app.fetch, port: 0 }, info => done(info.port)); });
}
""", 'main.ts': """
import { startExpress, startFastify, startHono } from "./edges.ts";

const ports = [await startExpress(), await startFastify(), await startHono()];
const json = { "content-type": "application/json" }, dish = JSON.stringify({ name: "Vada", price: 40 });
const questions: [string, string, RequestInit?][] = [
  ["a dish that exists", "/dishes/1"], ["a dish that does not", "/dishes/9"], ["a new dish", "/dishes", { method: "POST", headers: json, body: dish }],
  ["only the headers, HEAD", "/dishes/1", { method: "HEAD" }], ["a slash at the end", "/dishes/1/"], ["another method, DELETE", "/dishes/1", { method: "DELETE" }],
  ["broken JSON", "/dishes", { method: "POST", headers: json, body: "{ name: " }], ["JSON without its header", "/dishes", { method: "POST", body: dish }],
];
console.log("Express, Fastify, Hono (! where they differ)");
for (const [what, path, init] of questions) {
  const codes = await Promise.all(ports.map(async port => { const res = await fetch(`http://localhost:${port}${path}`, init); await res.text(); return res.status; }));
  console.log(new Set(codes).size > 1 ? "!" : " ", codes.join(" "), what);
}
console.log("\\nJSON without its header, what came back:");
for (const [i, name] of ["Express", "Fastify", "Hono"].entries())
  console.log(" ", name.padEnd(8), /[{].*|TypeError[^<]*/.exec(await (await fetch(`http://localhost:${ports[i]}/dishes`, { method: "POST", body: dish })).text())![0].replaceAll("&#39;", "'"));
process.exit(0);
"""}, 'Eight questions, three edges', node_env='test')

# assignments
CODES['problem'] = ts({'app.ts': """
import Fastify, { type FastifyError } from "fastify";

export const app = Fastify();
const problem = (status: number, title: string, detail?: string) => ({ type: "about:blank", title, status, detail });

app.setErrorHandler<FastifyError>((error, req, reply) => {
  const status = error.statusCode ?? 500;
  if (status >= 500) req.log.error(error);                                   // the whole story goes into our log
  reply.code(status).type("application/problem+json")
    .send(status >= 500 ? problem(status, "Something went wrong on our side") : problem(status, "The request does not fit", error.message));
});
app.setNotFoundHandler((req, reply) => { reply.code(404).type("application/problem+json").send(problem(404, "Nothing here", `${req.method} ${req.url}`)); });

app.post("/orders", { schema: { body: { type: "object", required: ["dish"], properties: { dish: { type: "integer" } } } } }, async () => ({ ok: true }));
app.get("/till", async () => { throw new Error("password for user asha failed on db.internal:5432"); });
""", 'app.test.ts': """
import assert from "node:assert/strict";
import { test } from "node:test";
import { app } from "./app.ts";

test("a bad order says what is wrong", async () => {
  const res = await app.inject({ method: "POST", url: "/orders", payload: {} });
  assert.equal(res.statusCode, 400);
  assert.match(res.json().detail, /dish/);
});
test("our own mistake says nothing about our house", async () => {
  const res = await app.inject("/till");
  assert.equal(res.statusCode, 500);
  assert.doesNotMatch(res.body, /asha|internal/);
});
test("an unknown address has the same shape", async () => {
  const res = await app.inject("/nowhere");
  assert.equal(res.statusCode, 404);
  assert.match(res.headers["content-type"] as string, /problem[+]json/);
});
"""}, 'One shape for every error', keep=r'^[✔✖]|^ℹ (tests|pass|fail) ', replace=[(r' \(\d.*ms\)', '')])
CODES['problem'].update(pre='tsc -p . && node --test --test-reporter=spec', shown_cmd='$ npx tsc -p . && node --test')

CODES['etag'] = ts({'main.ts': """
import { Hono, type MiddlewareHandler } from "hono";
import { createHash } from "node:crypto";

const fingerprint: MiddlewareHandler = async (c, next) => {
  await next();                                                              // first let the answer be made
  if (c.req.method !== "GET" || c.res.status !== 200) return;
  const body = await c.res.clone().arrayBuffer();                            // a copy, because a body can be read only once
  const etag = `"${createHash("sha256").update(new Uint8Array(body)).digest("base64url").slice(0, 16)}"`;
  if (c.req.header("if-none-match") === etag) c.res = new Response(null, { status: 304, headers: { etag } });
  else c.header("etag", etag);
};
let price = 60;
const app = new Hono().use(fingerprint).get("/menu", c => c.json(Array.from({ length: 200 }, (_, id) => ({ id, name: "Idli", price }))));

let known = "";
for (const what of ["first visit", "a minute later", "the price has changed"]) {
  if (what.includes("price")) price = 65;
  const res = await app.request("/menu", { headers: { "if-none-match": known } });
  known = res.headers.get("etag")!;
  console.log(what.padEnd(22), res.status, "bytes:", (await res.arrayBuffer()).byteLength);
}
"""}, 'A fingerprint for the menu')

CODES['move'] = ts({'old.ts': """
import express from "express";
export const old = express();                                                // the service of the last six years
old.get("/dishes/:id", (req, res) => { res.json({ from: "old", id: req.params.id }); });
old.get("/orders/:id", (req, res) => { res.json({ from: "old", id: req.params.id, who: req.get("x-request-id") }); });
""", 'door.ts': """
import { Hono } from "hono";
import { proxy } from "hono/proxy";
import { requestId } from "hono/request-id";

export function door(oldUrl: string, moved: Set<string>) {
  const fresh = new Hono().get("/dishes/:id", c => c.json({ from: "new", id: c.req.param("id") }));
  return new Hono().use(requestId()).all("*", async c => {
    const part = c.req.path.split("/")[1]!;
    if (moved.has(part)) return fresh.fetch(c.req.raw);
    const url = new URL(c.req.url);
    try {
      return await proxy(oldUrl + url.pathname + url.search, { ...c.req, headers: { ...c.req.header(), "x-request-id": c.get("requestId") }, signal: AbortSignal.timeout(2000) });
    } catch { return c.json({ message: "The old kitchen does not answer" }, 502); }
  });
}
""", 'main.ts': """
import { old } from "./old.ts";
import { door } from "./door.ts";

const server = old.listen(0);
await new Promise(done => server.once("listening", done));
const moved = new Set<string>(), app = door(`http://localhost:${(server.address() as { port: number }).port}`, moved);
const show = async (what: string) => {
  const list = await Promise.all(["/dishes/1", "/orders/5"].map(async path => { const res = await app.request(path, { headers: { "x-request-id": "r-1" } }); return `${path} ${res.status} ${await res.text()}`; }));
  console.log(what.padEnd(17), list.join(" | "));
};
await show("nothing moved");
moved.add("dishes");
await show("dishes moved");
moved.delete("dishes");
await show("and back again");
moved.add("dishes");
server.closeAllConnections(); server.close();
await show("old one is off");
"""}, 'A door in front of the old house')

CODES['setup'] = show(r'''
npm install fastify@5.12.10 fastify-plugin@6.0.1
npm install hono@5.0.5 @hono/node-server@2.2.0 zod@4.6.7
npm install --save-dev typescript@7.1.2 @types/node@26.6.12

node app.ts          # Node.js runs TypeScript itself, as long as there are no decorators
npx tsc -p .         # looks at the types and writes nothing
''', 'The packages for this chapter', lang='bash', note='The same commands work on Windows, macOS and Linux',
    result='Hono 5 needs Node.js 22.12 or newer. The programs on this page ran on Node.js 26. You do not need a database or Docker.')

PARTS = [
    part('setup', '💻', 'What you need', '''
<p>For nine chapters you have worked in one kitchen. Before you call it the best one, look at two others. They cook the same menu with fewer walls and fewer rules. One of them is a server with a strict eye for forms. The other one is so small that it fits into a food truck. After this chapter you can read both, measure them without fooling yourself, and say in two sentences why a project should take one and not the other.</p>
[[setup]]
<p>In contrast to Nest, neither of the two needs a compiler. Node.js takes the types out of a file and runs the rest, as you saw in the chapters on TypeScript. The check of the types is a step of its own, and all programs on this page passed it.</p>
''', kw=['install', 'fastify', 'hono', '@hono/node-server', 'fastify-plugin', 'zod', 'type stripping', 'Windows', 'macOS', 'Linux']),

    part('fastify', '📮', 'The form is checked at the counter', '''
<p>At a post office there is a counter for parcels. You push your form through the slot, and the clerk lays a frame of cardboard over it. The frame has a window for each field. If the postcode is missing, he sees it at once and pushes the form back. He does not walk to the storeroom first. The people behind him, who carry and sort, never see a bad form, and so they do not have to look again.</p>
<p><b>Fastify</b> is a web framework that works like this counter. Each route can have a <b>schema</b>, a description of what a good request looks like. The clerk is a part of Fastify that runs before your function. The frame is made once, when the server starts, and is then used for each form. The comparison fails at one point, and you will see it below. This clerk is so friendly that he corrects small mistakes with his own pen.</p>
<h3>What it looked like without a frame</h3>
<p>In Express you write the checks yourself, or you bring a package and build it in, as in {{ch:js-express}}. This works. But nothing reminds you. In a service with 60 routes, somebody forgets it in three, and these three look just like the others. A price that is a text goes into the sum, and <code>"80" + 20</code> is <code>"8020"</code>. So it helps if the place for the schema is built into the route, where its absence can be seen.</p>
<h3>A small menu</h3>
<p>The next program has two routes. It sends seven requests with <code>inject</code>. This function gives a request to Fastify as if it had come from the network, but no port is opened. Look at which answers come from our code, and which from the clerk.</p>
[[first]]
<h3>Seven forms</h3>
<p>The first answer is ours. In the address, the 1 is a text like everything in an address. The schema says <code>integer</code>, and so our function gets a number and can compare it with <code>===</code>. The second answer is ours too, because 9 is a good number and only the dish is missing. A schema knows the form of a value. It does not know what is in your storeroom.</p>
<p>The third request never reached our function. <code>abc</code> is no number, and the clerk says 400 with the name of the field. In the same way, the fifth and sixth forms came back. In the sixth there are two mistakes, a name that is too short and a price of 0. Only the first is reported. This is done on purpose. If the clerk collected all mistakes of a list with a million bad entries, one request could keep him busy for a long time. The documentation warns that this can be used to bring a server down.</p>
<p>The last one is not even JSON. It has a code of its own, so a program can tell it from a wrong field. And in the fourth, our function returned a plain object. Fastify made JSON of it, with the right header. In Express you call <code>res.json</code>. Here you return a value, and that makes a function easy to test.</p>
<h3>JSON Schema, the language of the frame</h3>
<p>The schema is written in <b>JSON Schema</b>. It is a standard that many languages know, and it is itself plain JSON. <code>type</code> names the kind of value, <code>required</code> lists the fields that must be there, and <code>properties</code> describes each one. It is longer than <code>zod</code>, which you know from {{ch:nest-validate-config}}. In return, the same text can be shown as documentation, or be read by a program in Java. Since version 5 the full form is needed. The short form without <code>type</code> and <code>properties</code>, which old articles show, is refused.</p>
<h3>The pen of the clerk</h3>
<p>Now to the difference that costs people an afternoon. The program gives the same five bodies to two servers. The left one is Fastify as it comes. In the right one, two habits are switched off.</p>
[[strict]]
<p>On the left, the text <code>"80"</code> became the number 80. That is helpful for addresses, where everything is a text. But <code>true</code> became 1, and <code>null</code> became 0. Somebody has sent a dish without a price, and it is now free. A single text became a list with one entry. And the field <code>admin</code> was taken out without a word. For safety this is good, since it never reaches your code. For the person who misspelled a field name it is hard, because the answer is 200 and the value is gone.</p>
<p>On the right, all five are refused with a reason. For the bodies of an interface that other programs use, this is the better choice, since they will send right types if they are told. For the address and the query you still want the friendly pen. The documentation shows how to give each part its own rules. Whatever you choose, write a test with <code>null</code>.</p>
<h3>Under the counter</h3>
<p>How can the check be quick, if the frame is so detailed. When the server starts, a library with the name Ajv reads the schema and writes a JavaScript function from it. It is a real text of code, with one <code>if</code> after the other, and is then turned into a function. So at each request nobody reads the schema any more. This explains two things. The start takes a little longer with many schemas. And a schema is code, so it must come from you. If you take one from a guest and compile it, he can run his code on your server.</p>
<h3>By hand, what the frame saves</h3>
<p>Suppose 3 of 100 orders have a mistake, and each order that gets through costs two queries of 4 milliseconds. At 200 orders per second, 6 are bad. Without the frame they cause 12 queries, or 48 milliseconds of database time per second, and end in an error of the database that says little. With the frame each one costs some microseconds. The larger gain is not in the milliseconds, though. It is that your own function may trust its input.</p>
<h3>What it costs, and a wrong belief</h3>
<p>You write the same thing twice, once as a schema and once as a type for TypeScript. In the program you see it, <code>Body: { name: string; price: number }</code>. If the two drift apart, the compiler does not notice. There are packages that read the type from the schema, such as <code>@fastify/type-provider-typebox</code>. Take one as soon as you have more than a handful of routes.</p>
<p>The wrong belief is that a valid request is a correct one. The schema says that a dish number is a whole number. It does not say that the dish exists, that the guest may order it, or that the kitchen is open. These questions need a database, and they belong into your function. The documentation even warns against asking a database during the check, because then each bad form would cost a query again.</p>
''', qa=True, qa_why='Send null, true, a number as a text and an unknown field to every route with a body. Write down what is stored, and not only the status. With the usual settings, some of these give 200.',
        kw=['Fastify', 'JSON Schema', 'Ajv', 'validation', 'inject', 'coerceTypes', 'removeAdditional', 'FST_ERR_VALIDATION', 'allErrors', 'type provider', 'TypeBox', 'null becomes 0', 'body limit']),

    part('stencil', '🎨', 'Only what has a hole is printed', '''
<p>A painter puts the name of the restaurant on forty boxes. He does not draw the letters each time. He has a plate of cardboard in which the letters are cut out. He lays it on the box and goes over it with the brush. He may be careless and have too much paint on the brush. On the box there is only what has a hole.</p>
<p>The last lesson had a frame for what comes in. This one is about what goes out. The box is the answer to the guest. The brush with too much paint is the row from your database, with all of its columns. The cardboard is a schema for the answer. Unlike the painter, Fastify also notices when paint is missing. If a letter stays empty, it does not deliver the box.</p>
<h3>How a column slips out</h3>
<p>A route returns a guest. At first the table has three columns, and all of them may be seen. After half a year, a colleague adds <code>passwordHash</code> for the new login. He does not touch the route, and he has no reason to. From this day on, the route sends the hash to everybody who asks. No test turns red, because the page still finds its three fields. In {{ch:nest-validate-config}}, this was the job of an interceptor. Here it belongs to the route.</p>
[[stencil]]
<h3>Four answers</h3>
<p>Without a schema everything went out, with the phone number and the hash. With the schema four fields are left. Two of them have even been put right. The points were a text, as <code>pg</code> returns large numbers, and are now a number. The date has lost its time, because the schema says <code>date</code>.</p>
<p>In the third answer, the function forgot the name. The guest gets a 500. That looks hard at first. But consider what happens otherwise. The page shows <i>Hello undefined</i>, and you hear of it after two weeks. Now a test hears of it in the first minute. Notice also that the message names the missing field. In production you do not want to tell your guests such things, and an assignment at the end takes care of it.</p>
<p>The fourth answer is the trap. The status is 202, and the schema is only for 200. So there is no cardboard, and everything is on the box again. Do not write only the good case. You can write <code>"2xx"</code> for all good answers, and one schema for the errors.</p>
<div class="viz" data-viz="ndstencil"></div>
<p>Start with 3 more columns and the status 200. They stay behind. Then change to 202, and they go out without any error. Now choose a stencil for every status, and move the number of columns up and down. The answer stays the same. This is the property you want. What somebody adds to the table has no influence on what guests see.</p>
<h3>Is it also faster</h3>
<p>In many articles you read that Fastify is quick because of this schema. The reason sounds good. <code>JSON.stringify</code> must look at each value and ask what it is. The stencil knows it beforehand, so a function can be written that only puts texts together. The library is called <code>fast-json-stringify</code>. We have let both write the same data, and measured.</p>
[[fast]]
<h3>The article was right, and then it was not</h3>
<p>For one small dish, both are about equal. For a list of plain objects, the built in function wins. On 4 August 2025 the makers of V8, the engine in Node.js and Chrome, wrote <a href="https://v8.dev/blog/json-stringify" target="_blank" rel="noopener">how they made JSON.stringify more than twice as fast</a>. It is in Node.js since version 25. The <a href="https://github.com/fastify/fast-json-stringify" target="_blank" rel="noopener">page of the library</a> says it openly. On plain data, no code in JavaScript can beat this any more.</p>
<p>And still the stencil wins clearly in the last line. The rows there are as they come from a database, with 12 columns that nobody needs, and with a real <code>Date</code>. The built in function has to write all of it, 463,891 letters. The stencil writes 63,891. The time is saved by the work that is left out. This saves again on the network, and once more in the phone that reads it.</p>
<p>So the sentence from the articles needs a new ending. The schema makes your answers quick because it makes them small. Learn from it for other advice of this kind too. A measurement belongs to a version. If the article is three years old, measure again.</p>
<p>How the stencil works inside is like the check at the counter. When the server starts, one function is written for each schema. It contains the names of the fields as fixed text, and between them it puts the values. It never asks the object which fields it has, and so it cannot find a new one. That is the whole safety of it. The cardboard does not know what it holds back. After your handler, Fastify picks the function by the status, first an exact one such as 200, then the group <code>2xx</code>, and then one with the name <code>default</code>.</p>
<h3>By hand, what leaves the house</h3>
<p>The rows in the program have about 464 letters each in full, and 64 through the stencil. A list with 1,000 rows is 464 kilobytes against 64. If the page is opened 20,000 times a day, that is 9.3 gigabytes against 1.3. On a phone with 5 megabits per second, the large one takes about three quarters of a second and the small one a tenth. Compression makes both smaller, and the order stays the same.</p>
<h3>What it costs, and a wrong belief</h3>
<p>Each new field must be written twice, in the table and in the schema. Every few weeks somebody will ask why his new field does not arrive. This question is the price, and it is a good sign, because somebody now decides about each field. For a list with very many rows, look at the options of the library. With the setting <code>objectMechanism: "native"</code> it hands the trimmed objects to the built in function.</p>
<p>The wrong belief is that the types of TypeScript already do this. A function with the return type <code>Guest</code> may return an object with more fields, for example a row from the database, and the compiler is silent. Types are gone when the program runs. Only something that runs can hold a column back.</p>
''', qa=True, qa_why='Keep the raw text of one answer for each route and status. When a key appears that was not there before, let the test fail. This finds a leaked column on the day it is added.',
        kw=['response schema', 'serialization', 'fast-json-stringify', 'JSON.stringify', 'data leak', 'excessive data exposure', 'V8', 'passwordHash', '2xx', 'objectMechanism', 'benchmark', 'Date']),

    part('walls', '🧱', 'Rooms with walls', '''
<p>A large house has a main hall and several rooms. What hangs on the wall of the hall can be read from every room, because all doors open into it. What hangs in the office is only seen in the office. Nobody has to write <i>private</i> on it. The wall does it.</p>
<p>In Fastify, a room is a <b>plugin</b>, a function that gets the app and adds something to it. You give it to the app with <code>register</code>. Such a plugin may add routes, or a <b>decorator</b>, which is a named thing on the app such as a connection to the database. It may also add a <b>hook</b>, a function that runs at a certain moment of each request. All that it adds belongs to its own room and to the rooms inside it. Fastify calls this <b>encapsulation</b>. In a real house you can knock a hole into a wall. Here there is one official way to do so, and you will see it in a moment.</p>
<h3>What happens without walls</h3>
<p>In Express, all parts share one app. A middleware that checks for staff is added in the file for the office. If it stands one line too high, it also guards the menu, and the guests see a 401. If it stands too low, the till is open. You saw in {{ch:js-express}} that the order of the lines decides everything. With 5 files you keep it in your head. With 50 nobody does. In Nest, the modules with their <code>exports</code> solve this. Fastify solves it with walls, and with much less text.</p>
[[plugins]]
<h3>Who came through which door</h3>
<p>Look at the hooks at the end of each line. Every request goes through <i>door</i>, since this hook was added in the hall. The request to the kitchen then meets the hook of the kitchen, and never the one of the office. The request to the till meets the office. Without the key it is sent away, and with the key it learns the takings. The kitchen has no line of code that says it is open to all. It is simply behind another wall.</p>
<p>The last line of the first run asks what the hall knows. It knows <code>db</code>. It does not know <code>till</code>. If a colleague writes <code>app.till</code> in the kitchen by mistake, he gets <code>undefined</code> and not the takings.</p>
<h3>A hole in the wall</h3>
<p>Now to the second run. The same plugin for the database was registered without <code>fp()</code>. It got a room of its own, as all plugins do. There it put <code>db</code> on its own wall and was satisfied. The kitchen looks at its wall and at the hall, finds nothing, and the guest gets a 500. This is the most frequent first mistake with Fastify.</p>
<p>The function <code>fp</code> comes from the small package <code>fastify-plugin</code>. It marks a plugin so that it gets no room of its own. What it adds lands with the one who registered it, here in the hall. The rule is easy. Things for everybody, such as the database, the settings and the login, go into <code>fp()</code>. Routes never do.</p>
<div class="viz" data-viz="ndwalls"></div>
<p>First let the kitchen ask for <code>db</code> from a plugin of its own. The search goes to the hall and ends there. Then choose the plugin with <code>fp()</code>. At last look at <code>till</code> from the kitchen. It is the same failed search as at the beginning, but this time it is what we want. The wall does not know your intention. It treats a secret and a forgotten <code>fp()</code> in the same way.</p>
<h3>How the walls are made</h3>
<p>There is no magic in it, only something you know from {{ch:js-oop}}. For each new room Fastify calls <code>Object.create(parent)</code>. The new app has the old one as its prototype. If you read a name that it does not have, JavaScript looks at the prototype, and then at the prototype of that one. This is exactly the search from the room out to the hall. If you write a name, it is written on the new object, and the parent never sees it. The hooks are handled in a similar way. Each room begins with a copy of the list of its parent.</p>
<h3>The house is built before it opens</h3>
<p>The plugin for the database waits for 50 milliseconds before it is finished. Nevertheless the kitchen could use it. Fastify loads one plugin after the other and waits for each promise. Only when all are done, <code>ready()</code> ends, and <code>listen()</code> waits for it as well. So no guest can come in while the database is still missing.</p>
<p>If a plugin never finishes, for example because it waits for a machine that is switched off, Fastify gives up after 10 seconds and names it. By hand, a service with four plugins of 300 milliseconds each needs 1.2 seconds to start, since they wait for each other. That matters if new copies must come quickly. Connections that do not need each other can be opened together inside one plugin.</p>
<h3>The moments of a request</h3>
<p>There are more hooks than the one you saw. In this order they are <code>onRequest</code>, <code>preParsing</code>, <code>preValidation</code>, <code>preHandler</code>, then your function, then <code>preSerialization</code>, <code>onSend</code> and <code>onResponse</code>. The names say where they are. Checking who somebody is belongs into <code>onRequest</code>, before the body is even read. Then a stranger cannot make you read 1 megabyte for nothing. Checking whether he owns the order belongs into <code>preHandler</code>, because by then the body has been checked. In {{ch:nest-pipeline}} the guards had the first job and the pipes the second.</p>
<h3>What it costs, and a wrong belief</h3>
<p>The walls are invisible in the file of the kitchen. If somebody uses <code>app.db</code> there, he must look elsewhere to see whether it exists. TypeScript does not help much either. The line with <code>declare module</code> says that every app has <code>till</code>, also the one in the kitchen, where it is not true. In the options of <code>fp</code> you can list which plugins must be there first. Use this, and the server refuses to start with a clear message.</p>
<p>The wrong belief is that encapsulation protects against an attacker. It protects against your own mix ups. All rooms are in one process, and code that runs in one of them can reach the others if it wants to.</p>
''', qa=True, qa_why='Walk over all routes of the app and ask each one without a key. The list of those that answer 200 must be the list that somebody has written down on purpose.',
        kw=['encapsulation', 'plugin', 'register', 'fastify-plugin', 'fp()', 'decorate', 'decorator', 'hook', 'onRequest', 'preHandler', 'onSend', 'pluginTimeout', 'Object.create', 'prototype', 'avvio']),

    part('hono', '🍱', 'A box that fits every kitchen', '''
<p>A cook invents a dish that needs only one box. The ingredients go in at the top, and the finished meal comes out at the bottom. The box needs no special stove. She can use it at home to try the recipe, in a canteen for five hundred people, and in the small kitchen of a train. The people on the train are happy, because their kitchen is tiny and starts anew at every journey.</p>
<p>The box is a function. A request goes in, a response comes out. The framework that is built around this idea is called <b>Hono</b>. The kitchens are the places where JavaScript can run today, such as Node.js, Deno and Bun, or the computers of a provider near your guests. The comparison has a limit. On the train there is no cellar. What you put aside there may be gone at the next journey, and we will come back to that.</p>
<h3>Why other frameworks do not fit</h3>
<p>Express and Fastify were made for Node.js. Their <code>req</code> and <code>res</code> are objects of its HTTP module, with an open connection behind them. In other places this module does not exist, or only as an imitation. In the meantime, the browsers got a clean pair of objects for the same job, <code>Request</code> and <code>Response</code>. You know them from <code>fetch</code>. They are a standard, and every newer place where JavaScript runs has them. The first author of Hono wanted to build an app at Cloudflare and found no good framework for it. So he took only these two.</p>
<h3>The same menu again</h3>
<p>The program has the same two routes as the one with Fastify. Compare what you must write. Then look at the main file. The first six questions are answered without any server, and the last one comes through a real port.</p>
[[hono]]
<h3>Read the seven lines</h3>
<p>The first line is the whole idea. <code>app.fetch</code> gets a <code>Request</code>, and we get a <code>Response</code>. Nothing was started. The second line uses <code>app.request</code>, which is a short form for tests. In the last line, a small package, <code>@hono/node-server</code>, takes requests from the port of Node.js and gives them to the same <code>app.fetch</code>. The answer has the same form as in the test, because it is the same function.</p>
<p>For the checks we give a <code>zod</code> schema to <code>defineHandler</code>, one for each part of the request. <code>response</code> is the stencil from the last but one lesson. In our list each dish has a <code>cost</code>, which is none of the guests' business, and it did not go out. When the dish is missing, we throw an <code>HTTPException</code> with a finished answer. If we had returned the message, the schema would not have fitted, and TypeScript would already have refused it.</p>
<p>See what happened with the price <code>"40"</code>. It was refused. <code>zod</code> does not correct unless you say <code>coerce</code>, as we did for the number in the address. This is the opposite of the clerk in Fastify, who corrects unless you forbid it. Neither is wrong. But if you move a service from one to the other, some phones that worked for years will suddenly get a 400.</p>
<h3>The onion</h3>
<p>The part with <code>app.use</code> is a <b>middleware</b>. It runs before the handler until <code>await next()</code>, and then goes on after the handler is done. So it can measure time or change the answer. In Express, a middleware cannot do this, since <code>next()</code> comes back at once and the answer has perhaps not been made. It is the same shape as an interceptor in {{ch:nest-pipeline}}, with one <code>await</code> in place of an Observable.</p>
<h3>Three kitchens</h3>
<div class="viz" data-viz="ndplace"></div>
<p>Choose a function that needs only the request. It works everywhere, and there is nothing more to say. Then let it count visits in a variable. In the test this is right, on three servers it is wrong, and at the <b>edge</b> it is wrong and then lost. Edge is the word for many small computers near the guests, in hundreds of towns. The <a href="https://developers.cloudflare.com/workers/reference/how-workers-works/" target="_blank" rel="noopener">documentation of Cloudflare</a> says that two requests may land in different copies, and that a copy can be thrown away. It advises not to keep anything there that changes.</p>
<p>The third choice is meaner. You send the answer and write a line for your statistics afterwards. On your own server this works. At the edge, the work may be cut off when the answer is out. You have to hand the promise to a function with the name <code>waitUntil</code>, and even then it has a limit, 30 seconds at Cloudflare. For more than that you need a queue, as in {{ch:nest-queues}}.</p>
<h3>The phone reads the types</h3>
<p>Because everything is TypeScript, Hono can do one more thing. The server exports the type of the whole app. A client that imports this type knows every address and every answer. No code is copied into the browser, since a type does not exist when the program runs. Here somebody wrote <i>prize</i> and meant <i>price</i>.</p>
[[client]]
<p>The compiler found it before anything ran, and it even guesses what was meant. If the server renames the field, the page turns red on the same day. For this to work, the routes must be written in one chain, one <code>.get</code> after the other, because the type grows with each link. It also has a price. With a hundred routes the editor becomes slow, and the documentation says so. And it helps only if the page and the server are written in TypeScript by people who share the code. A partner in another company needs a description such as OpenAPI.</p>
<h3>How a route is found</h3>
<p>Express asks every route in turn, and Fastify walks down a tree. Hono has a third way. At the first request it writes all routes into one large regular expression. The engine compares it with the path once, and the place where it fits says which route it was. Some patterns cannot be written like this. Then Hono takes a tree in its place. You need not choose. But you should know that the first request does more work than the second, which matters where a program starts often.</p>
<h3>What it costs, and a wrong belief</h3>
<p>Hono is small, and so it leaves much to you. There is no order for folders, no container for objects, no plan for shutting down. For a food truck this is right. For a hotel with ten cooks you will soon write these rules yourself, and then you have built a small Nest without its documentation.</p>
<p>The wrong belief is that such a program runs unchanged everywhere. The function does. Around it there are the database, the files, the secrets and the time limits, and these differ in each place. A usual connection to PostgreSQL wants to stay open for hours, and that does not fit a place that lives for seconds. Before you promise somebody that you can move, try it with one route that really asks the database.</p>
''', qa=True, qa_why='With app.request you can test each route in milliseconds and without a port. Keep a few tests that go through a real server as well, because headers, large bodies and broken connections only happen there.',
        kw=['Hono', 'Web Standards', 'Request', 'Response', 'app.fetch', 'app.request', '@hono/node-server', 'defineHandler', 'middleware', 'Cloudflare Workers', 'edge', 'waitUntil', 'RPC', 'hc', 'typed client', 'RegExpRouter', 'Deno', 'Bun']),

    part('hono5', '🪪', 'A stamp with a name on it', '''
<p>At a fair you pay at the entrance and get a stamp on your hand. There are two stamps, one for the fair and one for the stage behind it. Both are made with the same ink, and the guard at the stage only looks whether the ink is real. A clever boy notices this. He goes to the stage with the stamp of the fair, and the guard lets him in. The ink was real. It was only the wrong door. The next year, each stamp has the name of its door in it.</p>
<p>This is what happened between version 4 and version 5 of Hono with <b>signed cookies</b>. A cookie is a small note that your server gives to a browser and gets back with each request. The guest can change it, since it lies on his computer. So the server adds a signature, a short text that can only be made with a secret. The ink is this secret. The door is the name of the cookie. A real stamp is on your skin, but a cookie is only text, and a guest can write the text of one under the name of another in a minute.</p>
<h3>The same program, twice</h3>
<p>Hono 5.0.0 was published on 8 December 2026, less than three weeks before this page was written. We have both versions here under two names, and the same file runs with each.</p>
[[hono5]]
<h3>Three changes that you can see</h3>
<p>Begin at the bottom. A cookie <i>table</i> with the value 7 was signed. We took its text and sent it under the name <i>guest</i>. Version 4 checked the ink and said guest 7. Now think of a shop in which every visitor may choose his table, and in which the cookie <i>guest</i> says who he is. A visitor asks for table 7 and becomes guest 7. Version 5 signs the name together with the value. The answer is <code>false</code>, which means that the signature is wrong.</p>
<p>The line above shows that its own cookie works in both. But a cookie that was made by version 4 is refused by version 5, because the name was not in it. So on the day of the upgrade all guests with a signed cookie are logged out, once. The <a href="https://github.com/honojs/hono/blob/main/docs/MIGRATION.md" target="_blank" rel="noopener">migration guide</a> says so in one sentence. If you read it, you choose a quiet morning. If you do not, the phone rings on a Friday evening.</p>
<p>The first line is about a handler that throws a text and not an <code>Error</code>. In version 4 it flew past <code>onError</code> and out of the app, and what the guest saw depended on the place where it ran. Now it is caught like all others. The second line is about <code>c.json(undefined)</code>. Before, the guest got 200 and an empty body, and his program failed while reading it. Now it is an error on your side, where the mistake was made. Both are changes from quiet to loud. You have seen the same pattern in {{ch:nest-ship}}, with the optional parts of Nest 12.</p>
<h3>What else moved</h3>
<p>Hono is now published only as ES modules and needs at least Node.js 22.12. The adapters for the different places are packages of their own, for example <code>@hono/bun</code> in place of <code>hono/bun</code>. <code>c.req.json()</code> now has the type <code>unknown</code> and no longer <code>any</code>, so the compiler complains wherever you trusted a body without checking it. This may be the most work, and it is work that should have been done anyway. The rest of the list is short.</p>
<h3>Seventeen days old</h3>
<p>You may wonder whether a version from the beginning of the month is ready for your shop. Four questions help more than a feeling. The first is whether the old version still gets repairs. At the npm registry, 4.13.28 and 5.0.5 appeared within minutes on 22 December, so yes. The second is whether the packages that you use know the new one. Look at their <code>peerDependencies</code>, and <code>npm install</code> refuses if they do not fit. The third is how many small repairs came quickly. From 5.0.0 to 5.0.5 there were five in two weeks, which is lively but not alarming. And the last one is what you lose if you wait for two months. Here you lose the better signature.</p>
<p>For a new service I would start with 5, because then you have no old cookies. For one that runs, I would write a plan for January. The signature can be put right in version 4 as well. Write the name into the value, such as <code>guest:7</code>, and check it when you read.</p>
<h3>Fastify had such a year too</h3>
<p>Fastify 5 came on 17 September 2024, and the repairs for version 4 ended on 30 June 2025. In between there were nine months. The <a href="https://fastify.dev/docs/latest/Guides/Migration-Guide-V5/" target="_blank" rel="noopener">guide</a> has about the same tone. The full form of the schemas is required, <code>listen</code> takes an object, and <code>redirect</code> has its two arguments in the other order. The last one is mean, because the old order still looks right when you read it.</p>
<p>At the end of 2026 a version 6 can already be tried. The people behind it promise at least six months for each main version, and six more months of security repairs once the next one is there. Write such dates into your calendar on the day on which you choose a framework. An upgrade that you know of is a week of work. One that surprises you is an incident.</p>
<h3>By hand, a gentle change of the stamp</h3>
<p>You have 40,000 guests with a signed cookie, and they should not all have to log in again. So for a while you accept both stamps. A cookie with the new signature is good. If only the old one fits, you accept it once more and send a new one along. Suppose 60 of 100 guests come at least once in a week. After one week, 16,000 still have the old one, after two weeks 6,400, after four weeks 1,024. Then you take the old door out. A thousand people log in again, and not forty thousand on one evening.</p>
<p>While both are accepted, the hole is still open. So this is the way for a cookie with the language of the guest or his table. For the one that says who he is, close the hole at once and let people log in again.</p>
<h3>A wrong belief</h3>
<p>The wrong belief is that a signature makes a value secret or right. It only says that this text was once written by us. Everybody can read it. It does not say when, for whom or for what it was written, unless this is part of the text. The same is true for the tokens from {{ch:nest-auth}}, and there the purpose stands in the field <code>aud</code>.</p>
''', qa=True, qa_why='Take the value of one signed cookie and send it under the name of another. The server must refuse it. Do the same with tokens that were made for another service.',
        kw=['Hono 5', 'Hono 4 to 5', 'signed cookie', 'setSignedCookie', 'getSignedCookie', 'onError', 'c.json(undefined)', 'ESM only', 'unknown', 'breaking changes', 'migration guide', 'Fastify 5', 'Fastify 4 to 5', 'LTS', 'peerDependencies']),

    part('race', '🏁', 'A fair race', '''
<p>Two runners want to know who is faster. They run on a path that is so narrow that only one fits, and in front of both of them walks an old man with a stick. They arrive at the same time. A man at the finish writes down that both are equally fast. His watch was right. He has measured the old man.</p>
<p>This happens in most races between frameworks. The runners are the frameworks. The old man is something else that is slower, such as the program that sends the requests, the database, or the network. The watch is right in all cases, and the sentence that is made of it is wrong. A race of people is over after a minute. A number on the internet lives for years, and whole teams choose their tools by it.</p>
<h3>How we fooled ourselves</h3>
<p>For this page we wrote a program that sends requests from one Node.js process with the usual HTTP client, 50 at a time. The result was a surprise. Express gave 58,000 answers per second, and all the others, even Node.js without any framework, only 33,000. Nobody who knows these programs would believe it. So we looked at the processor. The client was at 100 percent the whole time. The servers of the quick ones were half asleep. We had measured our own client.</p>
<p>That Express came out better at all is probably because it was slower. Its answers piled up a little, and the client could fetch several at one go, which is less work for each. We did not prove this. What we know for certain is enough. If the client is at its limit, the number says nothing about the server.</p>
<h3>Ask a better question</h3>
<p>So the program below asks something else. It lets each server count how long it has used the processor, and divides this by the number of answers. The client sends ten questions at once on each of ten lines and only counts, so that it is not the old man. The servers take turns, seven rounds long, and the middle value counts. In this way a bad moment of the computer hits all of them. After that, one guest alone asks each server, once for a ready answer and once for one that waits 5 milliseconds, as for a database.</p>
[[race]]
<h3>Two columns, two stories</h3>
<p>The first column is what the articles are about. Express works about three times as long for an answer as Node.js alone. Fastify and Hono add only a little to it, and Nest with its own adapter a little more. This order was the same each time we ran it. If you had only this column, the choice would be made.</p>
<p>The other two are what your guests feel. One guest waits less than a millisecond everywhere. With a query he waits 5 to 7 milliseconds everywhere. The difference of the first column is still in there. But the first line of the output says how large it is. No server worked longer than 0.05 milliseconds for an answer. Next to a query of 5 milliseconds, that is one part in a hundred.</p>
<h3>By hand, from requests to time</h3>
<p>The makers of the Node.js adapter for Hono publish <a href="https://github.com/honojs/node-server" target="_blank" rel="noopener">numbers of their own</a>. Express answers 24,380 requests per second, and Hono 74,429. They write that this is 3.1 times faster, and this is correct. Now turn it round. A second divided by 24,380 is 41 microseconds. A second divided by 74,429 is 13. So each request saves 28 microseconds. If your route needs 5 milliseconds, that makes 5.041 against 5.013. Your guest would have to come about 36 times until he has saved one single millisecond.</p>
<p>Always turn requests per second into time for each request. A factor sounds large. A time can be laid beside the times that you already have.</p>
<h3>When it does count</h3>
<div class="viz" data-viz="ndshare"></div>
<p>Begin with the numbers as they are. The left side is busy 23 percent of the time and the right one 21. Then set your own code to 0 and the requests to 40,000. Now the left one cannot do it any more, and the right one needs less than half of its time. This case exists. It is a service that only passes something on, or one that answers from memory, such as a counter for clicks. There you may pay for three machines in place of one.</p>
<p>Then go back to 1,000 requests, and set your own code to 1,000 microseconds. Now both are overloaded. This is the usual case in a real shop. Somebody reads 5,000 rows and sorts them in the main thread, and then the team talks about a new framework.</p>
<h3>Rules for a race of your own</h3>
<p>Take your real route with your real database, and not one that says hello. Let the engine warm up, because Node.js makes the functions that are used often faster while it runs. Look at the processor of the client. Let the candidates take turns. Repeat it, and look at how far the results are apart. If they differ by 10 percent from run to run, a lead of 5 percent is not a lead. And look at the slowest one of a hundred and not at the average, as in {{ch:nest-ship}}.</p>
<p>For a quick test there are finished tools, such as <code>autocannon</code> from the people around Fastify. The course on k6 on this site shows how to build a load that looks like real guests.</p>
<h3>What it costs, and a wrong belief</h3>
<p>An honest race takes a day. In most cases you can save this day. Look at one trace of your slowest route, as in the last chapter. If the framework is not among the three widest bars, the race is decided before it has begun.</p>
<p>The wrong belief is that a quick framework makes a quick service. It gives you a small and constant gift for each request. What makes a service slow grows with your data, and no framework takes this away from you.</p>
''', qa=True, qa_why='When somebody shows you a number of requests per second, ask three things. How busy was the client, what did the route do, and how far apart were the runs.',
        kw=['benchmark', 'requests per second', 'throughput', 'latency', 'process.cpuUsage', 'autocannon', 'wrk', 'warm up', 'JIT', 'Express vs Fastify', 'Fastify vs Hono', 'NestJS performance', 'framework overhead', 'pipelining', 'median']),

    part('choose', '🧭', 'Which kitchen for which house', '''
<p>A family looks at three kitchens. The first is large, and each drawer has a label. The second is a good solid one with a strict clerk at the door. The third fits into a van. The seller asks how fast they cook. The grandmother asks something else. She wants to know who will cook there, how many of them, and whether the family will move next year. She knows that nobody has ever sold a kitchen because the water boiled four seconds too late.</p>
<p>The drawers with labels are Nest, the clerk is Fastify, and the van is Hono. The old kitchen in the house, in which everything works and one door does not close well, is Express. The questions of the grandmother are the right ones. Where the comparison ends is the price of a change. A kitchen can be sold as it is. A service has your own rules built into its walls, unless you have kept them apart.</p>
<h3>Keep the recipe out of the kitchen</h3>
<p>Here is the program that makes the choice less frightening. The file <code>core.ts</code> knows what a dish is. It knows nothing about HTTP, and it throws its own error if a dish is missing. In <code>edges.ts</code> the same two functions are put on the net in three ways. Each needs fewer than ten lines. Then the same eight questions go to all three.</p>
[[same]]
<h3>What was the same, and what was not</h3>
<p>Each line has three numbers, one for each framework, in the order Express, Fastify and Hono. For five questions, the answers agree. These are the ones you think of when you write a test. The three others are on nobody's list, and they are the ones that break something after a move.</p>
<p>The first is a slash at the end of the address. Express finds the dish anyway, and the two others do not. If one of your partners has always called you with that slash, he gets a 404 from the evening of the move on. In both there is an option for it.</p>
<p>The second is broken JSON. Express and Fastify say 400. Hono says 500 here, and the fault is ours. We read the body with <code>c.req.json()</code>, it throws an ordinary error, and our <code>onError</code> makes a 500 of everything that it does not know. In the lesson on Hono the same body got a 400, because there <code>defineHandler</code> did the reading. So a mistake of a guest looks like a mistake of yours, and somebody is called at night for nothing.</p>
<p>The third is the most interesting. The body is good JSON, but the header that says so is missing. Look at the last three lines. Express did not read the body, so there was nothing to take a name from, and it crashed. Hono did not look at the header and stored the right dish. Fastify took the body for plain text and stored a dish without a name and without a price, with the status 201. This is the worst of the three, because nobody hears of it. A schema on this route would have refused it. That is why the first lesson of this chapter was about schemas.</p>
<h3>Three questions</h3>
<p>The first question is what is there already. A service that works has a value that cannot be seen, all the small cases that somebody has once repaired. The second is where it will run. The third is how many people will work on it. Speed is not among them.</p>
<div class="viz" data-viz="ndpick"></div>
<p>Take a new service on your own servers with a small team. Two are left, and both are right. Then choose several teams. Nest wins, although it is neither the quickest nor the smallest. With several teams, the costly thing is that every part looks different. Then take the old Express service and a small team. The advice is to stay, and this is the advice that is given least often in articles.</p>
<div class="tw"><table class="jt"><tr><th></th><th>Express 5</th><th>Fastify 5</th><th>Hono 5</th><th>NestJS 12</th></tr>
<tr><td>Checks input</td><td>you add it</td><td>built in, JSON Schema</td><td>with a schema per route</td><td>pipes</td></tr>
<tr><td>Order for large apps</td><td>none</td><td>plugins with walls</td><td>none</td><td>modules, a container for objects</td></tr>
<tr><td>Runs at the edge</td><td>not its purpose</td><td>not its purpose</td><td>yes</td><td>not its purpose</td></tr>
<tr><td>Best reason</td><td>it is there and works</td><td>a server for years, strict input</td><td>small, moves, shares types</td><td>many people, many parts</td></tr>
<tr><td>Best reason against</td><td>nothing reminds you</td><td>its own way of thinking in rooms</td><td>you make all the rules</td><td>much to learn for a small app</td></tr></table></div>
<p>Read the last two lines first. If you cannot say the reason against your favourite, you do not know it well enough yet.</p>
<h3>You need not choose between Nest and Fastify</h3>
<p>Nest can drive with the engine of Fastify, as you saw in {{ch:nest-ship}}. Then you get its plugins below and the order of Nest above. But the walls and the schemas of the routes are then no longer the usual way. You use the pipes of Nest. Do this if you want Nest and need one plugin of Fastify. Do not do it to have both kinds of order, because then nobody knows which of the two counts.</p>
<h3>Moving without a big night</h3>
<p>If you do have a reason to move, do not write everything anew and switch over in one night. Put a door in front of the old service. At first it passes everything on. Then you build one part anew, and the door sends this part to the new house. If something is wrong, you change one line and are back in the old one. An assignment below builds this door in less than twenty lines. The idea is known as the strangler fig, after a plant that grows around an old tree.</p>
<p>By hand, the difference is large. A service has 40 routes, and each needs two days. The big night comes after 80 days in which nobody sees anything new, and on that night 40 things can go wrong at once. With the door, the first route is live after two days. If one of twenty moves goes wrong, you have two bad hours on two single days in place of one bad week. The price is that for these months two services must be run and understood. So agree on an end, or you will have two for ever.</p>
<h3>What stays when the framework goes</h3>
<p>Look back at this module. You have learned to check input at the edge, to keep the rules away from HTTP, and to put related writes into one transaction. You know that a job may run twice, that two writes at the same moment need a guard, that a test should look at the limit, and that a service has to stop politely. None of this belongs to a framework. The names of the decorators will be different in five years. These things will not.</p>
<p>The wrong belief is that the choice of the framework is the most important one at the beginning. The more important ones are the shape of the tables, the form of the addresses that others will use, and where the rules live. A framework can be changed in weeks with a door in front. An address that a thousand phones call stays for years.</p>
''', qa=True, qa_why='Before a move, record a few hundred real requests and send them to both services. Compare status, headers and body. The surprises are in the requests that nobody would have thought of.',
        kw=['choose a framework', 'Express vs Fastify vs Hono vs NestJS', 'strangler fig', 'migration', 'proxy', 'core and edges', 'ports and adapters', 'trailing slash', 'content-type', 'contract test', 'trade off', 'team size', 'edge']),

    part('lab', '🧰', 'Hands on lab and assignments', '''
<p>Take your notes service once more and give it two new kitchens. Plan about four hours.</p>
<div class="lab"><p><b>Lab: one recipe, three kitchens.</b></p>
<ol><li>Move the rules of your notes into a file that imports nothing from a framework. Your tests for the rules must now run without a server.</li>
<li>Write the routes with Fastify, with a schema for the body and one for the answer. Add a secret column to a note and make sure that it stays inside.</li>
<li>Send <code>null</code>, <code>true</code> and <code>"5"</code> to each field, and decide for each what should happen.</li>
<li>Put the login into a plugin with <code>fp()</code>, and the pages for staff into a plugin without it. Write a test that asks every route without a key.</li>
<li>Write the same routes with Hono, and let the same list of requests run against both. Note each difference.</li>
<li>Measure your slowest route in both, with your real database. Write down the time for each request and not the requests per second.</li>
<li>Write half a page for a colleague. Which one would you take, for which reason, and what speaks against it.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>In Fastify, every error should have the same shape, the problem details from the chapter on Express. The guest must learn what he did wrong, and nothing about your house. Prove it with tests.
<details class="sol"><summary>Solution</summary>[[problem]]<p>One handler gets all errors, also those of the clerk. If the status is below 500, the message was written for the guest, and he may read it. From 500 on, it was written for you, so it goes into the log, and the guest gets a general sentence. In the second test, the error contains a name and the address of a machine. The usual answer of Fastify would have sent both. A route that does not exist needs a handler of its own, because no error was thrown there.</p></details></div>
<div><b class="lv">Medium</b>The phones fetch the menu every minute, and it hardly ever changes. Write a middleware for Hono that saves the traffic with a fingerprint.
<details class="sol"><summary>Solution</summary>[[etag]]<p>The middleware lets the handler do its work and then makes a short hash of the body. The phone sends it along at the next visit in <code>If-None-Match</code>. If it is still the same, the answer is 304 with 0 bytes in place of 7,091. After a new price, the hash is different and the full menu is sent. Note what is saved and what is not. The network has less to do. Your server does the same work as before, because it must make the answer to know its hash. In a real project take the finished <code>hono/etag</code>.</p></details></div>
<div><b class="lv">Hard</b>Build the door in front of an old Express service. Parts of it can be moved to the new one and back again. If the old one does not answer, the guest gets a clear 502.
<details class="sol"><summary>Solution</summary>[[move]]<p>The door looks at the first word of the address. If this part has moved, the new app gets the request as it is, without a detour over the network. If not, <code>proxy</code> sends it to the old service, with the id of the request in a header, so that both logs can be laid side by side. In the third line, one <code>delete</code> has brought everything back. In the last one, the old service is off. The part that has moved goes on working, and the other one says 502 after at most two seconds. Without the time limit, the guests would hang until they give up.</p></details></div>
</div>
''', qa=True, qa_why='The list of requests from step 5 is worth more than the services. It describes what your service really promises, and it will still be useful after the next move.',
        kw=['lab', 'problem details', 'setErrorHandler', 'setNotFoundHandler', 'ETag', 'If-None-Match', '304', 'hono/etag', 'hono/proxy', 'strangler', '502', 'request id', 'assignments', 'solutions']),

    part('recap', '📌', 'The chapter in one walk', '''
<p>The clerk at the counter lays a frame over the form, and with his pen he makes a free dish out of <code>null</code>. The stencil lets only those letters through that have a hole, and it is quick because it leaves things out. What hangs in the hall is seen in every room, and what hangs in the office is not. The box takes a request and gives a response, at home, in the canteen and on the train. The stamp now carries the name of its door. The old man with the stick was the client. And the grandmother asks who will cook.</p>
<div class="tw"><table class="jt"><tr><th>When you see this</th><th>Look here first</th></tr>
<tr><td>a value is 0 or 1, and nobody sent that</td><td>Fastify corrected <code>null</code> or <code>true</code></td></tr>
<tr><td>a field was sent and never arrives</td><td><code>additionalProperties: false</code> took it out</td></tr>
<tr><td>a new column does not appear in the answer</td><td>it has no place in the schema for the answer</td></tr>
<tr><td>500 with <i>is required</i></td><td>your own answer breaks its schema</td></tr>
<tr><td><code>app.db</code> is undefined in one plugin</td><td>a forgotten <code>fp()</code></td></tr>
<tr><td>the start fails after 10 seconds</td><td>a plugin whose promise never ends</td></tr>
<tr><td>a counter jumps or starts at 0 again</td><td>a variable in memory, with several copies or at the edge</td></tr>
<tr><td>all guests are logged out after the upgrade to Hono 5</td><td>the new signature of cookies</td></tr>
<tr><td>all candidates in a race are equally fast</td><td>the client is at its limit</td></tr>
<tr><td>404 for some partners after a move</td><td>a slash at the end, or capital letters</td></tr></table></div>
<p>This is the end of the module. You began with a small server in Express. Now you can build one that checks, remembers, protects, waits, stops and tells, and you can say why it is built as it is. If you want to see how many such services work together, the subject System Design goes on from here. It is optional, and it starts from the beginning.</p>
''', kw=['recap', 'summary', 'troubleshooting Fastify', 'troubleshooting Hono', 'framework comparison']),
]

INFO = {'title': 'Two other kitchens', 'panels': [
    panel([['e', '📮'], ['t', 'schema: { body }', {'b': 1, 'size': 11}]], 'The counter', 'Checked before your code.', 'null becomes 0, unless you forbid it.'),
    panel([['e', '🎨'], ['t', 'schema: { response }', {'b': 1, 'size': 11}]], 'The stencil', 'Only named fields go out.', 'For every status, not only 200.'),
    panel([['e', '🍱'], ['t', 'app.fetch(request)', {'b': 1, 'size': 11}]], 'The box', 'A Request in, a Response out.', 'In a test, on a server, at the edge.'),
    panel([['e', '🧭'], ['t', 'who, where, what exists', {'b': 1, 'size': 11}]], 'The choice', 'People first, then the place.', 'Speed comes last.')],
    'remember': 'Check what comes in and hold back what goes out. Put shared things into fp() and leave the rest behind walls. Turn requests per second into time for each request. Keep your rules in files that know no framework, and the choice of the framework stays small.'}

REAL = [
    ['⚡', 'A piece of advice that expired', 'On 4 August 2025 the V8 team explained how <a href="https://v8.dev/blog/json-stringify" target="_blank" rel="noopener">JSON.stringify became more than twice as fast</a>. Since Node.js 25, a list of plain objects is written faster without a schema than with one.'],
    ['🔤', 'One capital letter, April 2025', 'In Fastify, a schema can be given for each content type. Whoever wrote the type with a capital letter or a space could pass by the check. <a href="https://github.com/advisories/GHSA-mg2h-6x62-wpwc" target="_blank" rel="noopener">CVE-2025-32442</a> was repaired in 5.3.2 and 4.29.1. Routes with one plain schema were not affected.'],
    ['🪪', 'A stamp for the wrong door', 'Until version 4 of Hono, a signed cookie could be used under another name. The <a href="https://github.com/honojs/hono/blob/main/docs/MIGRATION.md" target="_blank" rel="noopener">migration guide to version 5</a> says that old cookies are refused after the upgrade.'],
]

SAY = [
    say('top', 'Welcome', 'We look at two other kitchens. One has a strict clerk at the counter, and the other fits into a van. Then we learn how to choose.',
        'हम दो और रसोइयाँ देखते हैं। एक के counter पर सख्त clerk है, दूसरी van में आ जाती है। फिर सीखेंगे कि कैसे चुनें।',
        'ನಾವು ಇನ್ನೆರಡು ಅಡುಗೆಮನೆ ನೋಡುತ್ತೇವೆ. ಒಂದರಲ್ಲಿ counter ನಲ್ಲಿ ಕಟ್ಟುನಿಟ್ಟಿನ clerk, ಇನ್ನೊಂದು van ನಲ್ಲಿ ಹಿಡಿಸುತ್ತದೆ. ನಂತರ ಹೇಗೆ ಆರಿಸುವುದು ಕಲಿಯುತ್ತೇವೆ.',
        'ଆମେ ଆଉ ଦୁଇଟି ରୋଷେଇଘର ଦେଖିବା। ଗୋଟିକର counter ରେ କଡ଼ା clerk ଅଛି, ଅନ୍ୟଟି van ରେ ଧରିଯାଏ। ତାପରେ କିପରି ବାଛିବା ଶିଖିବା।',
        'ننظر إلى مطبخين آخرين. في أحدهما موظف صارم عند الشباك، والآخر يتسع له صندوق سيارة. ثم نتعلم كيف نختار.',
        'Wir sehen uns zwei andere Küchen an. In der einen steht ein strenger Beamter am Schalter, die andere passt in einen Lieferwagen. Danach lernen wir, wie man wählt.'),
    say('setup', 'Setup', 'You need Fastify, Hono and zod. Node.js runs the TypeScript files itself, without a compiler.',
        'आपको Fastify, Hono और zod चाहिए। Node.js TypeScript की files खुद चलाता है, बिना compiler के।',
        'Fastify, Hono ಮತ್ತು zod ಬೇಕು. Node.js, TypeScript files ಅನ್ನು compiler ಇಲ್ಲದೆ ತಾನೇ ಓಡಿಸುತ್ತದೆ.',
        'Fastify, Hono ଓ zod ଦରକାର। Node.js, TypeScript file ଗୁଡ଼ିକୁ compiler ବିନା ନିଜେ ଚଲାଏ।',
        'تحتاج إلى Fastify و Hono و zod. يشغل Node.js ملفات TypeScript بنفسه من غير مترجم.',
        'Du brauchst Fastify, Hono und zod. Node.js führt die TypeScript-Dateien selbst aus, ohne Compiler.'),
    say('fastify', 'The counter', 'The clerk lays a frame over your form. A missing postcode comes back at once, and nobody walks to the storeroom.',
        'Clerk आपके form पर एक frame रखता है। Postcode न हो तो form तुरंत लौट आता है, और कोई godown तक नहीं जाता।',
        'Clerk ನಿಮ್ಮ form ಮೇಲೆ frame ಇಡುತ್ತಾನೆ. Postcode ಇಲ್ಲದಿದ್ದರೆ ತಕ್ಷಣ ಹಿಂತಿರುಗುತ್ತದೆ, ಯಾರೂ ಗೋದಾಮಿಗೆ ಹೋಗುವುದಿಲ್ಲ.',
        'Clerk ଆପଣଙ୍କ form ଉପରେ ଏକ frame ରଖେ। Postcode ନ ଥିଲେ ତୁରନ୍ତ ଫେରିଆସେ, କେହି ଗୋଦାମକୁ ଯାଏ ନାହିଁ।',
        'يضع الموظف إطاراً فوق استمارتك. إذا نقص الرمز البريدي تعود إليك فوراً، ولا يذهب أحد إلى المخزن.',
        'Der Beamte legt einen Rahmen auf dein Formular. Fehlt die Postleitzahl, kommt es sofort zurück, und niemand läuft ins Lager.'),
    say('stencil', 'The stencil', 'The painter may have too much paint on the brush. On the box there is only what has a hole in the stencil.',
        'Painter के brush पर ज़्यादा रंग हो सकता है। डिब्बे पर सिर्फ़ वही आता है जिसका stencil में छेद है।',
        'Brush ನಲ್ಲಿ ಹೆಚ್ಚು ಬಣ್ಣ ಇರಬಹುದು. Stencil ನಲ್ಲಿ ರಂಧ್ರ ಇರುವುದು ಮಾತ್ರ ಪೆಟ್ಟಿಗೆ ಮೇಲೆ ಬರುತ್ತದೆ.',
        'Brush ରେ ଅଧିକ ରଙ୍ଗ ଥାଇପାରେ। Stencil ରେ ଯାହାର କଣା ଅଛି, କେବଳ ତାହା ବାକ୍ସ ଉପରେ ଆସେ।',
        'قد يكون على الفرشاة طلاء كثير. لا يظهر على الصندوق إلا ما له فتحة في القالب.',
        'Der Maler darf zu viel Farbe am Pinsel haben. Auf der Kiste ist nur, was in der Schablone ein Loch hat.'),
    say('walls', 'Rooms', 'What hangs in the hall can be read from every room. What hangs in the office stays in the office.',
        'जो hall में टँगा है वह हर कमरे से दिखता है। जो office में टँगा है वह office में रहता है।',
        'Hall ನಲ್ಲಿ ತೂಗಿರುವುದು ಎಲ್ಲಾ ಕೋಣೆಯಿಂದ ಕಾಣುತ್ತದೆ. Office ನಲ್ಲಿ ಇರುವುದು office ನಲ್ಲೇ ಉಳಿಯುತ್ತದೆ.',
        'Hall ରେ ଯାହା ଟଙ୍ଗା ହୋଇଛି ତାହା ସବୁ କୋଠରୀରୁ ଦେଖାଯାଏ। Office ର ଜିନିଷ office ରେ ରହେ।',
        'ما يعلق في القاعة يقرأ من كل غرفة. وما يعلق في المكتب يبقى في المكتب.',
        'Was in der Halle hängt, liest man aus jedem Zimmer. Was im Büro hängt, bleibt im Büro.'),
    say('hono', 'The box', 'A request goes into the box at the top, and an answer comes out at the bottom. It works at home, in the canteen and on the train.',
        'डिब्बे में ऊपर से request जाती है और नीचे से जवाब निकलता है। यह घर में, canteen में और train में चलता है।',
        'ಪೆಟ್ಟಿಗೆಗೆ ಮೇಲಿಂದ request ಹೋಗುತ್ತದೆ, ಕೆಳಗಿಂದ ಉತ್ತರ ಬರುತ್ತದೆ. ಮನೆ, canteen ಮತ್ತು train ನಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ.',
        'ବାକ୍ସରେ ଉପରୁ request ଯାଏ, ତଳୁ ଉତ୍ତର ବାହାରେ। ଏହା ଘରେ, canteen ରେ ଓ train ରେ ଚାଲେ।',
        'يدخل الطلب في الصندوق من الأعلى ويخرج الجواب من الأسفل. يعمل في البيت وفي المطعم وفي القطار.',
        'Oben geht eine Anfrage in die Box, unten kommt eine Antwort heraus. Das klappt zu Hause, in der Kantine und im Zug.'),
    say('hono5', 'The stamp', 'The ink of the stamp was real, but it was the wrong door. Now each stamp carries the name of its door.',
        'मुहर की स्याही असली थी, पर दरवाज़ा गलत था। अब हर मुहर पर उसके दरवाज़े का नाम है।',
        'ಮುದ್ರೆಯ ಶಾಯಿ ನಿಜವಾದದ್ದು, ಆದರೆ ಬಾಗಿಲು ತಪ್ಪು. ಈಗ ಪ್ರತಿ ಮುದ್ರೆಯಲ್ಲಿ ಅದರ ಬಾಗಿಲಿನ ಹೆಸರು ಇದೆ.',
        'ମୋହରର କାଳି ଅସଲି ଥିଲା, କିନ୍ତୁ ଦ୍ୱାର ଭୁଲ ଥିଲା। ଏବେ ପ୍ରତି ମୋହରରେ ତାର ଦ୍ୱାରର ନାମ ଅଛି।',
        'كان حبر الختم حقيقياً لكن الباب كان خطأ. الآن يحمل كل ختم اسم بابه.',
        'Die Tinte des Stempels war echt, aber es war die falsche Tür. Jetzt trägt jeder Stempel den Namen seiner Tür.'),
    say('race', 'The race', 'In front of both runners walks an old man with a stick. The watch is right, but it has measured the old man.',
        'दोनों धावकों के आगे लाठी वाला एक बूढ़ा चलता है। घड़ी सही है, पर उसने बूढ़े को नापा है।',
        'ಇಬ್ಬರು ಓಟಗಾರರ ಮುಂದೆ ಕೋಲು ಹಿಡಿದ ಮುದುಕ ನಡೆಯುತ್ತಾನೆ. ಗಡಿಯಾರ ಸರಿ, ಆದರೆ ಅದು ಮುದುಕನನ್ನು ಅಳೆದಿದೆ.',
        'ଦୁଇ ଧାବକଙ୍କ ଆଗରେ ବାଡ଼ି ଧରି ଜଣେ ବୁଢ଼ା ଚାଲୁଛି। ଘଡ଼ି ଠିକ, କିନ୍ତୁ ସେ ବୁଢ଼ାକୁ ମାପିଛି।',
        'يمشي أمام العداءين رجل عجوز بعصا. الساعة صحيحة لكنها قاست الرجل العجوز.',
        'Vor beiden Läufern geht ein alter Mann mit Stock. Die Uhr stimmt, aber sie hat den alten Mann gemessen.'),
    say('choose', 'The choice', 'The seller talks about speed. The grandmother asks who will cook there, and whether the family will move.',
        'बेचने वाला speed की बात करता है। दादी पूछती है कि वहाँ कौन पकाएगा, और क्या परिवार घर बदलेगा।',
        'ಮಾರುವವನು ವೇಗದ ಬಗ್ಗೆ ಮಾತನಾಡುತ್ತಾನೆ. ಅಜ್ಜಿ ಯಾರು ಅಡುಗೆ ಮಾಡುತ್ತಾರೆ, ಕುಟುಂಬ ಮನೆ ಬದಲಿಸುತ್ತದೆಯೇ ಎಂದು ಕೇಳುತ್ತಾಳೆ.',
        'ବିକ୍ରେତା ବେଗ କଥା କହେ। ଜେଜେମା ପଚାରନ୍ତି ସେଠାରେ କିଏ ରାନ୍ଧିବ, ଏବଂ ପରିବାର ଘର ବଦଳାଇବ କି।',
        'يتحدث البائع عن السرعة. وتسأل الجدة من سيطبخ هناك، وهل ستنتقل العائلة.',
        'Der Verkäufer redet von Tempo. Die Großmutter fragt, wer dort kochen wird und ob die Familie umzieht.'),
    say('lab', 'Lab', 'Write your rules once and put them into two kitchens. Then send the same questions to both and note each difference.',
        'अपने नियम एक बार लिखें और दो रसोइयों में लगाएँ। फिर दोनों से वही सवाल पूछें और हर फ़र्क लिखें।',
        'ನಿಯಮಗಳನ್ನು ಒಮ್ಮೆ ಬರೆದು ಎರಡು ಅಡುಗೆಮನೆಯಲ್ಲಿ ಇಡಿ. ನಂತರ ಅದೇ ಪ್ರಶ್ನೆಗಳನ್ನು ಎರಡಕ್ಕೂ ಕೇಳಿ, ವ್ಯತ್ಯಾಸ ಬರೆಯಿರಿ.',
        'ନିୟମ ଥରେ ଲେଖି ଦୁଇ ରୋଷେଇଘରେ ରଖନ୍ତୁ। ତାପରେ ଦୁହିଁଙ୍କୁ ସମାନ ପ୍ରଶ୍ନ ପଚାରି ପ୍ରତି ପାର୍ଥକ୍ୟ ଲେଖନ୍ତୁ।',
        'اكتب قواعدك مرة واحدة وضعها في مطبخين. ثم أرسل الأسئلة نفسها إلى كليهما وسجل كل فرق.',
        'Schreib deine Regeln einmal und setz sie in zwei Küchen ein. Stell dann beiden dieselben Fragen und notiere jeden Unterschied.'),
    say('recap', 'Recap', 'A frame for what comes in, a stencil for what goes out, walls between rooms, a box for every place, a fair race and a calm choice.',
        'आने वाले के लिए frame, जाने वाले के लिए stencil, कमरों के बीच दीवारें, हर जगह के लिए डिब्बा, सही दौड़ और शांत चुनाव।',
        'ಒಳಬರುವುದಕ್ಕೆ frame, ಹೊರಹೋಗುವುದಕ್ಕೆ stencil, ಕೋಣೆಗಳ ನಡುವೆ ಗೋಡೆ, ಎಲ್ಲೆಡೆಗೆ ಪೆಟ್ಟಿಗೆ, ನ್ಯಾಯದ ಓಟ ಮತ್ತು ಶಾಂತ ಆಯ್ಕೆ.',
        'ଆସିବା ପାଇଁ frame, ଯିବା ପାଇଁ stencil, କୋଠରୀ ମଝିରେ କାନ୍ଥ, ସବୁ ସ୍ଥାନ ପାଇଁ ବାକ୍ସ, ଠିକ ଦୌଡ଼ ଓ ଶାନ୍ତ ବାଛିବା।',
        'إطار لما يدخل، وقالب لما يخرج، وجدران بين الغرف، وصندوق لكل مكان، وسباق عادل، واختيار هادئ.',
        'Ein Rahmen für das, was kommt, eine Schablone für das, was geht, Wände zwischen Zimmern, eine Box für jeden Ort, ein faires Rennen und eine ruhige Wahl.'),
    say('practice', 'Practice', 'Hold fields back, search through rooms, pick the most exact route and compare two answers.',
        'Fields रोकें, कमरों में खोजें, सबसे सटीक route चुनें और दो जवाबों की तुलना करें।',
        'Fields ತಡೆಯಿರಿ, ಕೋಣೆಗಳಲ್ಲಿ ಹುಡುಕಿ, ಅತ್ಯಂತ ನಿಖರವಾದ route ಆರಿಸಿ, ಎರಡು ಉತ್ತರ ಹೋಲಿಸಿ.',
        'Field ଅଟକାନ୍ତୁ, କୋଠରୀରେ ଖୋଜନ୍ତୁ, ସବୁଠୁ ସଠିକ route ବାଛନ୍ତୁ, ଦୁଇ ଉତ୍ତର ତୁଳନା କରନ୍ତୁ।',
        'احجز الحقول، وابحث عبر الغرف، واختر المسار الأدق، وقارن بين جوابين.',
        'Halte Felder zurück, suche durch Zimmer, wähle die genaueste Route und vergleiche zwei Antworten.'),
]

QUIZ = spread([
    quiz('e', 'When does Fastify check a request against the schema of the body?', ['Before the handler runs', 'After the handler has returned', 'Only in tests', 'When the server starts'], 0, 'Where does the clerk stand?', 'At the start the schema is only turned into a function. The function then runs for each request before your code, so your code never sees a bad body.'),
    quiz('e', 'What does a Hono app take and give back?', ['A Request and a Response', 'req and res of Node.js', 'A socket and a buffer', 'A class and a module'], 0, 'You know both from fetch.', 'They are the standard objects of the web. That is why the same app runs in a test, on Node.js and at the edge. req and res belong to the HTTP module of Node.js only.'),
    quiz('e', 'What is the job of a response schema?', ['Only the named fields leave the server', 'It checks the guest\'s password', 'It chooses the route', 'It compresses the answer'], 0, 'What does the cardboard hold back?', 'A new column in the table cannot slip out. It also makes the answer smaller, but by leaving fields out and not by compression.'),
    quiz('m', 'A dish is sent to Fastify with <code>price: null</code>, and the schema says <code>integer</code> with a minimum of 0. What is stored with the usual settings?', ['0', 'null', 'Nothing, the answer is 400', 'NaN'], 0, 'What does the friendly clerk do with his pen?', 'With coerceTypes, null becomes 0, and 0 is allowed. With coerceTypes set to false, or with a minimum of 1, the answer would be 400.'),
    quiz('m', 'A plugin calls <code>app.decorate("db", pool)</code>, and a route in another plugin finds <code>app.db</code> undefined. What is missing?', ['fp() around the database plugin', 'An await in the route', 'A schema', 'An export in the module'], 0, 'Where did the plugin hang it?', 'Without fp() a plugin gets a room of its own, and the decorator stays in it. Exports are the way of Nest, and Fastify does not know them.'),
    quiz('m', 'A route has a response schema for 200 and answers with 202. What is sent?', ['The whole object, with all fields', 'Only the fields of the schema for 200', 'A 500', 'An empty body'], 0, 'Is there cardboard for 202?', 'A schema counts only for its own status. Use "2xx" for all good answers. A 500 comes only if a schema exists and a required field is missing.'),
    quiz('m', 'Why do all signed cookies of Hono 4 fail after the change to Hono 5?', ['The name of the cookie is now part of what is signed', 'The secret is deleted', 'Cookies are no longer supported', 'The browser refuses them'], 0, 'What does the new stamp carry?', 'The old signature was made of the value alone, so it does not fit any more. The secret can stay the same.'),
    quiz('m', 'In a test of speed, five servers all reach about 33,000 requests per second, and the client uses 100 percent of its processor. What have you learned?', ['How much the client can send', 'That all five are equally fast', 'That the network is slow', 'How fast the slowest server is'], 0, 'Who is the old man with the stick?', 'The client is at its limit, so each server is at least this fast and could be much faster. Measure the servers while the client has room.'),
    quiz('h', 'An app at the edge counts visits in a variable and shows the number. What will the guests see?', ['Different numbers that sometimes start again', 'The exact number', 'Always 0', 'An error'], 0, 'How many copies are there, and how long do they live?', 'Each town has copies of its own, and a copy can be thrown away. The variable is real, so it is not always 0, but it is only true for one copy.'),
    quiz('h', 'JSON is sent without its content type to a Fastify route that has no schema. The handler reads <code>req.body.name</code>. What happens?', ['A dish without a name is stored, and the answer is 201', 'The answer is 415', 'The JSON is recognised and works', 'The server stops'], 0, 'What type does fetch send for a plain text?', 'fetch marks it as text/plain. Fastify knows this type and gives a text to the handler. A text has no name, so the value is undefined. A schema for the body would have refused it.'),
    quiz('h', 'A route of 6 ms is moved to a framework that saves 0.03 ms for each request. By how much does the guest\'s waiting time fall?', ['By half a percent', 'By 3 percent', 'By half', 'By 30 percent'], 0, 'Divide the two times.', '0.03 of 6 is 0.5 percent. An article would perhaps call the same change three times faster, because it looks at the framework alone.'),
    quiz('x', 'An old service is replaced part by part behind a door. Which part should go first?', ['A small one with clear edges and few writes', 'The most important one', 'All parts that read and write orders', 'The oldest code'], 0, 'What do you want to learn with the first move?', 'The first move tests the door, the deploy and the way back. For this a small part is enough. If the most important one goes first, all beginner mistakes hit it.'),
])

CALC = [
    calc('e', 'Each row of an answer has 240 bytes. With a response schema it has 60. A list has 500 rows. How many bytes are saved in one answer?', '90000', 'First the difference for one row.', ['<span class="eq">240 − 60 = 180</span>', '<span class="eq">180 × 500 = 90000</span>, that is 90 kB']),
    calc('e', 'A server on one core reaches 25,000 answers per second and is then at its limit. How many microseconds does it work for each answer?', '40', 'A second has 1,000,000 microseconds.', ['<span class="eq">1000000 ÷ 25000 = 40</span>']),
    calc('m', 'A request costs 40 µs in the framework and 160 µs in your own code. There are 2,000 requests per second. For how many percent of the time is the main thread busy?', '40', 'Work in one second, divided by one second.', ['<span class="eq">40 + 160 = 200</span> µs for each request', '<span class="eq">200 × 2000 = 400000</span> µs', '<span class="eq">400000 ÷ 1000000 = 0.4</span>, so 40 percent']),
    calc('m', 'The database needs 4 ms. Framework A adds 0.04 ms and framework B 0.01 ms. By how many percent is a guest served sooner with B? Round to one decimal.', '0.7', 'Compare the whole waiting times.', ['A: <span class="eq">4 + 0.04 = 4.04</span> ms, B: <span class="eq">4 + 0.01 = 4.01</span> ms', '<span class="eq">0.03 ÷ 4.04 = 0.0074</span>, about 0.7 percent'], alt=['0.74']),
    calc('m', 'After an upgrade, old cookies are renewed when a guest comes by. Each week 70 of 100 guests come. There are 50,000 guests. How many still have the old cookie after 3 weeks?', '1350', 'Each week 30 of 100 are left.', ['<span class="eq">50000 × 0.3 = 15000</span>', '<span class="eq">15000 × 0.3 = 4500</span>', '<span class="eq">4500 × 0.3 = 1350</span>']),
    calc('h', 'A client can send at most 33,000 requests per second. Server A works 10 µs for each answer. How many times as many requests could A answer as this test shows? Round to a whole number.', '3', 'First find the limit of A.', ['<span class="eq">1000000 ÷ 10 = 100000</span> per second', 'The test shows 33,000, because the client cannot send more.', '<span class="eq">100000 ÷ 33000 = 3.03</span>, about 3']),
]

EX = [
    ex('holdback', 'e', 'The stencil', '<p>Write <code>stencil(schema, value)</code>. <code>schema</code> has <code>fields</code>, a list of names that may go out, and <code>required</code>, a list of names that must be there. Return a new object with only the named fields that exist, in the order of <code>fields</code>. If a required field is missing in <code>value</code>, return <code>null</code>.</p>',
       'function stencil(schema, value) {\n  \n}\n',
       [('stencil({ fields: ["id", "name"], required: ["id"] }, { name: "Ravi", id: 7, hash: "x" })', {'id': 7, 'name': 'Ravi'}), ('stencil({ fields: ["id", "name"], required: ["name"] }, { id: 7 })', None), ('stencil({ fields: ["id", "points"], required: [] }, { id: 7, phone: "98" })', {'id': 7}), ('stencil({ fields: ["points"], required: ["points"] }, { points: 0 })', {'points': 0})],
       'function stencil(schema, value) {\n  if (schema.required.some(name => value[name] === undefined)) return null;\n  const out = {};\n  for (const name of schema.fields) if (value[name] !== undefined) out[name] = value[name];\n  return out;\n}',
       hint='Go through the names of the schema and not through the keys of the value.', why='The last test catches those who write <code>if (!value[name])</code>. The number 0 is a value.'),
    ex('rooms', 'm', 'Through the rooms', '<p>Write <code>find(rooms, room, name)</code>. <code>rooms</code> is an object. Each room has <code>parent</code>, the name of the room around it or <code>null</code>, and <code>has</code>, an object with its decorators. Search in the room, then in its parent and so on. Return the value, or <code>null</code> if nobody has it.</p>',
       'function find(rooms, room, name) {\n  \n}\n',
       [('find({ hall: { parent: null, has: { db: "pool" } }, kitchen: { parent: "hall", has: {} } }, "kitchen", "db")', 'pool'), ('find({ hall: { parent: null, has: {} }, office: { parent: "hall", has: { till: 4200 } }, kitchen: { parent: "hall", has: {} } }, "kitchen", "till")', None), ('find({ hall: { parent: null, has: { log: "all" } }, office: { parent: "hall", has: { log: "office" } }, safe: { parent: "office", has: {} } }, "safe", "log")', 'office'), ('find({ hall: { parent: null, has: {} } }, "hall", "toString")', None)],
       'function find(rooms, room, name) {\n  for (let at = room; at !== null; at = rooms[at].parent) {\n    if (Object.hasOwn(rooms[at].has, name)) return rooms[at].has[name];\n  }\n  return null;\n}',
       hint='A loop that goes from a room to its parent until there is none.', why='The nearest room wins. In the last test, <code>in</code> would find something that every object inherits, and <code>Object.hasOwn</code> does not.'),
    ex('route', 'm', 'The most exact route', '<p>Write <code>pick(routes, path)</code>. A route is a text such as <code>/menu/:name</code>. A part with a colon fits any one part that is not empty. Return the route that fits. If several fit, the one with a fixed word at the first place where they differ wins, whatever the order of the list. If none fits, return <code>null</code>.</p>',
       'function pick(routes, path) {\n  \n}\n',
       [('pick(["/menu/:name", "/menu/today"], "/menu/today")', '/menu/today'), ('pick(["/menu/:name", "/menu/today"], "/menu/idli")', '/menu/:name'), ('pick(["/:a/today", "/menu/:b"], "/menu/today")', '/menu/:b'), ('pick(["/menu/:name"], "/menu/")', None), ('pick(["/menu"], "/menu/today")', None)],
       'function pick(routes, path) {\n  const parts = path.split("/");\n  const fits = routes.filter(route => {\n    const r = route.split("/");\n    return r.length === parts.length && r.every((p, i) => p.startsWith(":") ? parts[i] !== "" : p === parts[i]);\n  });\n  const key = route => route.split("/").map(p => (p.startsWith(":") ? "1" : "0")).join("");\n  return fits.sort((a, b) => (key(a) < key(b) ? -1 : 1))[0] ?? null;\n}',
       hint='Filter first. Then give each route a key such as 001, with a 1 for each open part.', why='Express would take the first one in the list. A tree takes the most exact one, and so the order in your file does not matter.'),
    ex('compare', 'h', 'Two answers side by side', '<p>Before a move, the same request goes to the old and to the new service. Write <code>differences(old, fresh)</code>. Both are values from JSON. Return the sorted list of all paths at which they differ, such as <code>"dish.price"</code> or <code>"tags.1"</code>. Something that exists on only one side is one difference, at its own path. A difference at the very top has the path <code>""</code>.</p>',
       'function differences(old, fresh) {\n  \n}\n',
       [('differences({ id: 1, dish: { name: "Idli", price: 60 } }, { id: 1, dish: { name: "Idli", price: "60" } })', ['dish.price']), ('differences({ tags: ["hot", "new"] }, { tags: ["hot"], extra: null })', ['extra', 'tags.1']), ('differences({ a: [1, { b: 2 }] }, { a: [1, { b: 2 }] })', []), ('differences([], {})', ['']), ('differences({ a: null }, { a: { b: 1 } })', ['a'])],
       'function differences(old, fresh, path = []) {\n  const box = v => v !== null && typeof v === "object";\n  if (!box(old) || !box(fresh) || Array.isArray(old) !== Array.isArray(fresh)) return old === fresh ? [] : [path.join(".")];\n  const out = [];\n  for (const key of new Set([...Object.keys(old), ...Object.keys(fresh)])) {\n    const here = [...path, key];\n    if (!Object.hasOwn(old, key) || !Object.hasOwn(fresh, key)) out.push(here.join("."));\n    else out.push(...differences(old[key], fresh[key], here));\n  }\n  return out.sort();\n}',
       hint='If both are objects or both are lists, go into them. Otherwise compare directly.', why='The first test is the most frequent finding after a move, a number that has become a text. In a page it looks the same.'),
]

T = {
    'slug': 'js-node-alt', 'title': 'Fastify and Hono: schemas, walls, one function for every place, and how to choose', 'short': 'Fastify and Hono', 'emoji': '🧭',
    'module': MODULE, 'minutes': 80, 'css': ['spring.css'], 'widgets': ['nodeviz.js', 'nodeviz3.js'], 'added': '2026-12-25',
    'lead': 'You know one kitchen well. Now you see two others with the same menu. You will meet a clerk who makes a free dish out of null, a password hash that a piece of cardboard holds back, advice about speed that was right until last year, a cookie that opened the wrong door, and a race in which we measured the wrong runner. At the end you put the same rules into three frameworks and find out what makes a good choice.',
    'desc': 'Fastify 5 and Hono 5 beside Express and NestJS: JSON Schema validation and coercion, response schemas and fast-json-stringify against JSON.stringify on Node.js 26, plugins, encapsulation and fastify-plugin, Hono on Web Standards, app.fetch, typed clients, edge limits, Hono 4 to 5, honest benchmarks, contract tests, and a move with a proxy in front.',
    'summary': 'Seven forms at a counter, a pen that corrects null to 0, a stencil for answers, a duel with JSON.stringify, rooms with walls, a box that takes a request, a phone that notices a typing mistake, one cookie on Hono 4 and 5, five servers in a fair race, eight questions to three frameworks, one shape for errors, a fingerprint for the menu and a door in front of an old service.',
    'keywords': ['Fastify', 'Hono', 'Fastify vs Express', 'Hono vs Fastify', 'NestJS vs Fastify', 'JSON Schema', 'Ajv', 'fast-json-stringify', 'fastify-plugin', 'encapsulation', 'Web Standards', 'edge', 'Hono 5', 'benchmark', 'choose a Node.js framework', 'strangler fig'],
    'qa_intro': 'This chapter shows where frameworks differ in cases that no test covers. Read the parts on the counter, on the stencil and on the choice first, and collect the eight questions for your own service.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
