# Chapter: production Express. Password hashes with scrypt, JWT access tokens with jose, guards for roles and owners,
# helmet, express-rate-limit with trust proxy and a shared store, pino logs with request ids and redaction,
# supertest, and a graceful shutdown on SIGTERM. Every run below is real. Widgets: assets/nodeviz.js.
from kit import part, run, show, say, quiz, calc, ex, panel, srv, spread

MODULE = ('🚂', 'Node backends: Express and NestJS', 'js-node-backends',
          'Real servers on Node.js: Express 5 done properly, Postgres with pg and Drizzle, production hardening, then NestJS 12 from modules and dependency injection to shipping.')

PKG = ('{\n  "type": "module",\n  "dependencies": {\n    "express": "5.3.0", "jose": "6.3.1", "helmet": "9.0.0", "express-rate-limit": "8.7.6",\n'
       '    "pino": "10.4.0", "pino-http": "11.0.0", "pg": "8.23.1"\n  },\n  "devDependencies": { "supertest": "7.3.2" }\n}')

CALL = r'''
export async function call(method, path, { headers = {}, show = [] } = {}) {
  const res = await fetch(process.env.BASE + path, { method, headers });
  const extra = show.map(h => `${h}=${res.headers.get(h)}`).join(" ");
  console.log(`${method} ${path}`.padEnd(22), res.status, (await res.text()).slice(0, 70), extra);
  return res;
}
'''

AUTH = r'''
import { SignJWT, jwtVerify } from "jose";

// HS256 needs a secret of at least 256 bits. In production it comes from a secret store, never from git.
const secret = new TextEncoder().encode(process.env.JWT_SECRET ?? "dev-only-secret-that-is-long-enough-32b");
const ISSUER = "https://auth.shop.test", AUDIENCE = "orders-api";

export async function issueToken(user, { expiresIn = "15m" } = {}) {
  return new SignJWT({ role: user.role })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(String(user.id))
    .setIssuer(ISSUER)
    .setAudience(AUDIENCE)
    .setIssuedAt()
    .setExpirationTime(expiresIn)
    .sign(secret);
}

export async function verifyToken(token) {
  // Pin the algorithm, the issuer and the audience. Never let the token choose how it is checked.
  const { payload } = await jwtVerify(token, secret, { algorithms: ["HS256"], issuer: ISSUER, audience: AUDIENCE, clockTolerance: 5 });
  return payload;
}

// Express middleware: 401 when the token is missing or bad, 403 when the role is not enough
export const requireAuth = (...roles) => async (req, res, next) => {
  const [scheme, token] = (req.get("authorization") ?? "").split(" ");
  if (scheme !== "Bearer" || !token) return res.status(401).set("WWW-Authenticate", "Bearer").json({ error: "token required" });
  try {
    req.user = await verifyToken(token);
  } catch (e) {
    return res.status(401).set("WWW-Authenticate", 'Bearer error="invalid_token"').json({ error: e.code });
  }
  if (roles.length && !roles.includes(req.user.role)) return res.status(403).json({ error: "forbidden" });
  next();
};
'''

APP = r'''
import express from "express";
import helmet from "helmet";
import { rateLimit } from "express-rate-limit";
import { requireAuth, issueToken } from "./auth.mjs";

// createApp builds the app without listening: the server and the tests both use it
export function createApp({ loginLimit = 3 } = {}) {
  const app = express();
  app.set("trust proxy", 1);                       // one proxy in front: read the client IP from X-Forwarded-For
  app.use(helmet());
  app.use(express.json({ limit: "10kb" }));

  const loginLimiter = rateLimit({ windowMs: 60_000, limit: loginLimit, standardHeaders: "draft-8", legacyHeaders: false,
    message: { error: "too many login attempts, try again later" } });

  app.post("/login", loginLimiter, async (req, res) => {
    const { user, password } = req.body ?? {};
    if (password !== "correct horse") return res.status(401).json({ error: "wrong user or password" });
    res.json({ token: await issueToken({ id: 7, role: user === "asha" ? "admin" : "customer" }) });
  });
  app.get("/orders", requireAuth(), (req, res) => res.json({ user: req.user.sub, orders: ["dosa"] }));
  app.delete("/orders/:id", requireAuth("admin"), (req, res) => res.sendStatus(204));
  return app;
}
'''

CODES = {
    'setup': show(r'''
npm install jose@6.3.1 helmet@9.0.0 express-rate-limit@8.7.6 pino@10.4.0 pino-http@11.0.0
npm install --save-dev supertest@7.3.2
npm install --save-dev pino-pretty             # optional: readable logs on your laptop only

# make a strong secret once and keep it outside git
node -e "console.log(require('node:crypto').randomBytes(32).toString('base64url'))"
# Windows PowerShell: $env:JWT_SECRET = "..."    macOS and Linux: export JWT_SECRET=...
NODE_ENV=production node server.mjs | npx pino-pretty
''', 'Install the production packages', lang='bash', note='Commands to type on your own computer',
        result='The same packages work on Windows, macOS and Linux, because they are plain JavaScript. The random secret is 32 bytes, which is the 256 bits HS256 needs.'),

    'jwt': srv({'package.json': PKG, 'auth.mjs': AUTH, 'tokens.mjs': r'''
import { issueToken, verifyToken } from "./auth.mjs";
import { decodeJwt, decodeProtectedHeader, SignJWT, UnsecuredJWT } from "jose";

const token = await issueToken({ id: 7, role: "admin" });
console.log("token parts:", token.split(".").length, "| header:", decodeProtectedHeader(token));
const claims = decodeJwt(token);                     // decoding is NOT verifying: anyone can read a JWT
console.log("claims:", { ...claims, iat: "(now)", exp: `iat + ${claims.exp - claims.iat} s` });
console.log("verified sub:", (await verifyToken(token)).sub);

const attempt = async (name, t) => {
  try { await verifyToken(t); console.log(name.padEnd(24), "accepted"); }
  catch (e) { console.log(name.padEnd(24), "rejected:", e.code); }
};
const [h, p, s] = token.split(".");
const evil = Buffer.from(JSON.stringify({ ...claims, role: "superadmin" })).toString("base64url");
await attempt("payload changed", `${h}.${evil}.${s}`);
await attempt("expired", await issueToken({ id: 7, role: "admin" }, { expiresIn: "-1m" }));
await attempt("alg none", new UnsecuredJWT({ ...claims }).encode());
await attempt("other secret", await new SignJWT(claims).setProtectedHeader({ alg: "HS256" }).sign(new TextEncoder().encode("x".repeat(32))));
await attempt("wrong audience", await new SignJWT({ ...claims, aud: "billing-api" }).setProtectedHeader({ alg: "HS256" })
  .sign(new TextEncoder().encode("dev-only-secret-that-is-long-enough-32b")));
'''}, 'Sign, read and verify a JWT with jose, and five tokens that must fail', client='node tokens.mjs', show=['auth.mjs', 'tokens.mjs']),

    'guard': srv({'package.json': PKG, 'auth.mjs': AUTH, 'app.mjs': APP, 'http.mjs': CALL, 'server.mjs': r'''
import { createApp } from "./app.mjs";
createApp().listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
import { call } from "./http.mjs";

const login = async user => (await (await fetch(process.env.BASE + "/login", { method: "POST",
  headers: { "content-type": "application/json" }, body: JSON.stringify({ user, password: "correct horse" }) })).json()).token;
const ravi = await login("ravi"), asha = await login("asha");

await call("GET", "/orders");
await call("GET", "/orders", { headers: { authorization: "Bearer not.a.token" } });
await call("GET", "/orders", { headers: { authorization: `Bearer ${ravi}` } });
await call("DELETE", "/orders/1", { headers: { authorization: `Bearer ${ravi}` } });
await call("DELETE", "/orders/1", { headers: { authorization: `Bearer ${asha}` } });
'''}, 'Protecting routes: 401 without a valid token, 403 without the role', start='node server.mjs', client='node client.mjs',
        show=['app.mjs', 'client.mjs']),

    'helmet': srv({'package.json': PKG,'server.mjs':r'''
import express from "express";
import helmet from "helmet";
const app = express();
app.get("/plain", (req, res) => res.send("hi"));      // registered before helmet, so it gets no protection
app.use(helmet());
app.get("/safe", (req, res) => res.send("hi"));
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs':r'''
const skip = new Set(["date", "connection", "keep-alive", "content-length", "etag", "content-type"]);
for (const path of ["/plain", "/safe"]) {
  const res = await fetch(process.env.BASE + path);
  console.log(`--- ${path}`);
  for (const [k, v] of res.headers) if (!skip.has(k)) console.log(`${k}: ${v}`);
}
'''},'The headers of a route above helmet and of one below it', start='node server.mjs', client='node client.mjs'),

    'limit': srv({'package.json': PKG, 'auth.mjs': AUTH, 'app.mjs': APP, 'http.mjs': CALL, 'server.mjs': r'''
import { createApp } from "./app.mjs";
createApp({ loginLimit: 3 }).listen(Number(process.env.PORT ?? 3000));
''', 'client.mjs': r'''
const tryLogin = async (n, ip) => {
  const res = await fetch(process.env.BASE + "/login", { method: "POST",
    headers: { "content-type": "application/json", "x-forwarded-for": ip }, body: JSON.stringify({ user: "ravi", password: "guess" + n }) });
  console.log(`attempt ${n} from ${ip}:`, res.status, (await res.json()).error.padEnd(40),
    "RateLimit:", res.headers.get("ratelimit"), res.status === 429 ? "| Retry-After: " + res.headers.get("retry-after") : "");
};
for (let n = 1; n <= 5; n++) await tryLogin(n, "203.0.113.9");
await tryLogin(6, "198.51.100.4");       // another client has its own budget
'''}, 'Five wrong passwords: the limiter answers 429 with Retry-After', start='node server.mjs', client='node client.mjs',
        show=['client.mjs'], replace=[(r'Retry-After: \d+', 'Retry-After: 60'), (r'(t=)\d+', r'\g<1>60')]),

    'logs': srv({'package.json': PKG, 'server.mjs': r'''
import express from "express";
import { pino } from "pino";
import { pinoHttp } from "pino-http";
import { randomUUID } from "node:crypto";

// One JSON object per line: easy to search, filter and graph in any log tool
const logger = pino({
  level: process.env.LOG_LEVEL ?? "info",
  base: { service: "orders-api" },
  timestamp: pino.stdTimeFunctions.isoTime,
  redact: { paths: ["req.headers.authorization", "req.headers.cookie", "*.password"], censor: "[hidden]" },
});

const app = express();
app.use(pinoHttp({
  logger,
  genReqId: (req, res) => { const id = req.headers["x-request-id"] ?? randomUUID(); res.setHeader("x-request-id", id); return id; },
  serializers: { req: r => ({ id: r.id, method: r.method, url: r.url, headers: { authorization: r.headers.authorization } }), res: r => ({ statusCode: r.statusCode }) },
  customLogLevel: (req, res, err) => (err || res.statusCode >= 500 ? "error" : res.statusCode >= 400 ? "warn" : "info"),
}));

app.get("/orders/:id", (req, res) => {
  req.log.info({ orderId: req.params.id, user: { name: "asha", password: "secret" } }, "order looked up");   // child logger with the request id
  res.json({ id: req.params.id });
});
app.get("/boom", () => { throw new Error("payment provider timed out"); });
app.use((err, req, res, next) => { res.err = err; res.status(500).json({ error: "internal error" }); });

app.listen(Number(process.env.PORT ?? 3000), () => logger.info({ port: Number(process.env.PORT ?? 3000) }, "listening"));
''', 'client.mjs': r'''
await fetch(process.env.BASE + "/orders/42", { headers: { "x-request-id": "req-abc", authorization: "Bearer eyJhbGciOi.secret.token" } });
await fetch(process.env.BASE + "/nope");
await fetch(process.env.BASE + "/boom");
console.log("3 requests sent, see the server log");
'''}, 'Structured JSON logs with pino and pino-http', start='node server.mjs', client='node client.mjs', log=True,
        log_replace=[(r'"time":"[^"]+"', '"time":"…"'), (r'"responseTime":\d+', '"responseTime":…'), (r'"pid":\d+', '"pid":…'), (r'"hostname":"[^"]+"', '"hostname":"…"'),
                     (r'"id":"[0-9a-f-]{36}"', '"id":"(uuid)"'), (r'"port":\d+', '"port":3000'), (r'"stack":"[^"]*"', '"stack":"Error: payment provider timed out\\\\n    at …"')]),

    'supertest': srv({'package.json': PKG, 'auth.mjs': AUTH, 'app.mjs': APP, 'api.test.mjs': r'''
import { test, describe } from "node:test";
import assert from "node:assert/strict";
import request from "supertest";
import { createApp } from "./app.mjs";

// supertest starts the app on a random port for each request and closes it again. No listen() needed.
const app = createApp({ loginLimit: 2 });
const token = async user => (await request(app).post("/login").send({ user, password: "correct horse" }).expect(200)).body.token;

describe("orders API", () => {
  test("rejects a request without a token", async () => {
    const res = await request(app).get("/orders").expect(401).expect("www-authenticate", "Bearer");
    assert.equal(res.body.error, "token required");
  });

  test("a customer can read orders but not delete them", async () => {
    const t = await token("ravi");
    await request(app).get("/orders").auth(t, { type: "bearer" }).expect(200, { user: "7", orders: ["dosa"] });
    await request(app).delete("/orders/1").auth(t, { type: "bearer" }).expect(403);
  });

  test("an admin can delete", async () => {
    await request(app).delete("/orders/1").auth(await token("asha"), { type: "bearer" }).expect(204);
  });

  test("helmet headers are on every response", async () => {
    const res = await request(app).get("/orders");
    assert.equal(res.headers["x-content-type-options"], "nosniff");
    assert.equal(res.headers["x-powered-by"], undefined);
  });

  test("the login limiter answers 429 after the limit", async () => {
    const fresh = createApp({ loginLimit: 2 });
    for (let i = 0; i < 2; i++) await request(fresh).post("/login").send({ password: "no" }).expect(401);
    const res = await request(fresh).post("/login").send({ password: "no" }).expect(429);
    assert.ok(Number(res.headers["retry-after"]) > 0);
  });
});
'''}, 'API tests with supertest and node:test, no server to start', client='node --test --test-reporter=spec api.test.mjs',
        show=['api.test.mjs'], replace=[(r'\(\d+(\.\d+)?ms\)', '(… ms)'), (r'duration_ms [\d.]+', 'duration_ms …')]),

    'drain': srv({'package.json': PKG, 'server.mjs': r'''
import express from "express";
import pg from "pg";

const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 5 });
const t0 = performance.now();
const log = msg => console.log(`${String(Math.round((performance.now() - t0) / 100) * 100).padStart(5)} ms  ${msg}`);

const pause = ms => new Promise(r => setTimeout(r, ms));

let ready = true;
const app = express();
app.get("/readyz", (req, res) => res.status(ready ? 200 : 503).json({ ready }));
app.get("/report", async (req, res) => {
  log("report started");
  const { rows } = await pool.query("select count(*)::int as n from generate_series(1, 1000), pg_sleep(0.8)");
  log("report finished");
  res.json({ rows: rows[0].n });
});

const server = app.listen(Number(process.env.PORT ?? 3000), () => log("listening"));

let stopping = false;
async function shutdown(signal) {
  if (stopping) return;                            // a second signal changes nothing
  stopping = true;
  ready = false;                                   // 1. the sign at the door: /readyz answers 503
  log(`${signal} received, not ready any more`);
  setTimeout(() => { log("grace period over"); process.exit(1); }, 10_000).unref();
  await pause(300);                                // 2. give the balancer time to notice
  log("closing the door");
  server.close(async () => {                       // 3. no new connections, wait for the running requests
    log("all requests finished");
    await pool.end();                              // 4. the database goes last
    log("pool closed, exit code 0");
    process.exit(0);
  });
  setInterval(() => server.closeIdleConnections(), 50).unref();
}
process.on("SIGTERM", () => shutdown("SIGTERM"));
process.on("SIGINT", () => shutdown("SIGINT"));
''', 'client.mjs': r'''
const pause = ms => new Promise(r => setTimeout(r, ms));

const report = fetch(process.env.BASE + "/report").then(async r => console.log("the report:", r.status, await r.text()));
await pause(200);
process.kill(Number(process.env.SERVER_PID), "SIGTERM");       // what Kubernetes or systemd sends
await pause(100);
console.log("/readyz after the signal:", (await fetch(process.env.BASE + "/readyz")).status);
await pause(300);
try { await fetch(process.env.BASE + "/readyz"); }
catch (e) { console.log("a new request after closing:", e.cause.code); }
await report;
'''}, 'Graceful shutdown: SIGTERM in the middle of a slow request', start='node server.mjs', client='node client.mjs', db=True, log=True, scode=0),
}


CODES['hash'] = srv({'package.json': PKG,'passwords.mjs':r'''
import { scrypt, randomBytes, timingSafeEqual } from "node:crypto";
import { promisify } from "node:util";
const scryptAsync = promisify(scrypt);
const COST = { N: 2 ** 17, r: 8, p: 1, maxmem: 256 * 1024 * 1024 };      // about 128 MB of memory per hash

export async function hashPassword(password) {
  const salt = randomBytes(16);                                        // a new random salt for every user
  const key = await scryptAsync(password, salt, 32, COST);
  return `${salt.toString("base64url")}.${key.toString("base64url")}`;
}
export async function checkPassword(password, stored) {
  const [salt, key] = stored.split(".").map(part => Buffer.from(part, "base64url"));
  return timingSafeEqual(await scryptAsync(password, salt, key.length, COST), key);
}
''', 'demo.mjs':r'''
import { hashPassword, checkPassword } from "./passwords.mjs";
import { createHash } from "node:crypto";

const asha = await hashPassword("correct horse"), ravi = await hashPassword("correct horse");
console.log("stored for Asha:", asha);
console.log("same password, same text?", asha === ravi);
console.log("right password:", await checkPassword("correct horse", asha));
console.log("wrong password:", await checkPassword("correct horsE", asha));

let t = performance.now();
for (let i = 0; i < 5; i++) await checkPassword("guess", asha);
const slow = (performance.now() - t) / 5;
t = performance.now();
for (let i = 0; i < 100000; i++) createHash("sha256").update("guess" + i).digest();
const fast = (performance.now() - t) / 100000;
console.log(`one scrypt check: ${slow.toFixed(0)} ms, one SHA-256: ${(fast * 1000).toFixed(1)} microseconds`);
'''},'Store a password with scrypt, check it, and measure', client='node demo.mjs')

CODES['nosecret'] = srv({'package.json': PKG, 'secrets.mjs': r'''
import { SignJWT, jwtVerify, generateKeyPair } from "jose";

for (const secret of ["", "short"]) {
  try {
    await new SignJWT({}).setProtectedHeader({ alg: "HS256" }).sign(new TextEncoder().encode(secret));
    console.log(JSON.stringify(secret), "was accepted as a secret");
  } catch (e) { console.log(JSON.stringify(secret), "was refused:", e.message); }
}

// Two keys: the private one signs, the public one can only check
const { publicKey, privateKey } = await generateKeyPair("EdDSA");
const token = await new SignJWT({}).setProtectedHeader({ alg: "EdDSA" }).setSubject("7").sign(privateKey);
console.log("checked with the public key:", (await jwtVerify(token, publicKey, { algorithms: ["EdDSA"] })).payload);
try { await new SignJWT({}).setProtectedHeader({ alg: "EdDSA" }).sign(publicKey); }
catch (e) { console.log("signing with the public key:", e.message); }
'''}, 'An empty secret, a short secret, and a pair of keys', client='node secrets.mjs')

CODES['owner'] = srv({'package.json': PKG,'auth.mjs':AUTH,'server.mjs':r'''
import express from "express";
import { requireAuth, issueToken } from "./auth.mjs";
const orders = new Map([["1", { id: "1", owner: "7", dish: "dosa" }], ["2", { id: "2", owner: "8", dish: "idli" }]]);
const app = express();
app.get("/token/:id/:role", async (req, res) => res.send(await issueToken(req.params)));     // only for this demo
app.get("/loose/orders/:id", requireAuth(), (req, res) => res.json(orders.get(req.params.id)));
app.get("/orders/:id", requireAuth(), (req, res) => {
  const order = orders.get(req.params.id);
  const mine = order && (order.owner === req.user.sub || req.user.role === "admin");
  mine ? res.json(order) : res.status(404).json({ error: "order not found" });      // the same answer for not yours and not there
});
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs':r'''
const token = async (id, role) => (await fetch(`${process.env.BASE}/token/${id}/${role}`)).text();
const get = async (who, t, path) => {
  const res = await fetch(process.env.BASE + path, { headers: { authorization: `Bearer ${t}` } });
  console.log(who.padEnd(8), path.padEnd(18), res.status, await res.text());
};
const customer7 = await token(7, "customer"), admin = await token(1, "admin");
await get("user 7", customer7, "/loose/orders/2");
await get("user 7", customer7, "/orders/1");
await get("user 7", customer7, "/orders/2");
await get("user 7", customer7, "/orders/99");
await get("admin", admin, "/orders/2");
'''},'A valid token is not enough: whose order is it', start='node server.mjs', client='node client.mjs', show=['server.mjs','client.mjs'])

CODES['spoof'] = srv({'package.json': PKG,'server.mjs':r'''
import express from "express";
const show = trust => {
  const app = express();
  app.set("trust proxy", trust);
  app.get("/", (req, res) => res.json({ "trust proxy": trust, ip: req.ip }));
  return app;
};
const main = express();
main.use("/none", show(false));
main.use("/one", show(1));
main.use("/all", show(true));
main.listen(Number(process.env.PORT ?? 3000), "127.0.0.1");
''','client.mjs':r'''
// What the server receives when a caller invents an address and one real proxy adds the true one
const headers = { "x-forwarded-for": "1.2.3.4, 203.0.113.9" };
for (const path of ["/none/", "/one/", "/all/"]) console.log(await (await fetch(process.env.BASE + path, { headers })).text());
'''},'One header, three settings of trust proxy', start='node server.mjs', client='node client.mjs')

CODES['als'] = srv({'package.json': PKG,'context.mjs':r'''
import { AsyncLocalStorage } from "node:async_hooks";
import { pino } from "pino";
export const context = new AsyncLocalStorage();
// mixin runs for every line and adds what the current request put into the context
export const logger = pino({ base: null, timestamp: false, mixin: () => context.getStore() ?? {} });
''','server.mjs':r'''
import express from "express";
import { randomUUID } from "node:crypto";
import { context, logger } from "./context.mjs";

const app = express();
app.use((req, res, next) => context.run({ requestId: req.get("x-request-id") ?? randomUUID() }, next));

async function loadOrder(id) {                 // deep inside the app, no req in sight
  await new Promise(r => setTimeout(r, id === "1" ? 40 : 10));
  logger.info({ order: id }, "order loaded");
}
app.get("/orders/:id", async (req, res) => { logger.info("start"); await loadOrder(req.params.id); res.sendStatus(204); });
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs':r'''
const get = (id, requestId) => fetch(`${process.env.BASE}/orders/${id}`, { headers: { "x-request-id": requestId } });
await Promise.all([get(1, "req-A"), get(2, "req-B")]);
console.log("two requests at the same time are done");
'''},'The request id in every line, without passing it on', start='node server.mjs', client='node client.mjs', log=True)

CODES['nodrain'] = srv({'package.json': PKG,'server.mjs':r'''
import express from "express";
const app = express();
app.get("/report", (req, res) => setTimeout(() => res.json({ rows: 1000 }), 800));
app.listen(Number(process.env.PORT ?? 3000));
''','client.mjs':r'''
const report = fetch(process.env.BASE + "/report").then(r => r.text(), e => "no answer, " + e.cause.code);
await new Promise(r => setTimeout(r, 200));
process.kill(Number(process.env.SERVER_PID), "SIGTERM");
console.log("report request:", await report);
'''},'SIGTERM without a listener: the running request is cut off', start='node server.mjs', client='node client.mjs')

CODES['idle'] = srv({'package.json': PKG,'server.mjs':r'''
import express from "express";
const app = express();
app.get("/slow", (req, res) => setTimeout(() => res.json({ ok: true }), 300));
const server = app.listen(Number(process.env.PORT));

process.once("SIGTERM", () => {
  const t = performance.now();
  server.close(() => {
    const ms = performance.now() - t;
    console.log(process.env.SWEEP === "yes" ? "with sweeping:   " : "without sweeping:", "closed after", ms < 1000 ? "less than 1 second" : `about ${Math.round(ms / 1000)} seconds`);
    process.exit(0);
  });
  if (process.env.SWEEP === "yes") setInterval(() => server.closeIdleConnections(), 50);
});
''','client.mjs':r'''
import { spawn } from "node:child_process";
const wait = ms => new Promise(r => setTimeout(r, ms));
const base = `http://localhost:${process.env.PORT}`;

for (const SWEEP of ["no", "yes"]) {
  const server = spawn("node", ["server.mjs"], { env: { ...process.env, SWEEP }, stdio: "inherit" });
  while (!(await fetch(base).then(() => true, () => false))) await wait(20);       // wait until it is up
  const answer = fetch(base + "/slow").then(async r => r.status + " " + await r.text());
  await wait(100);
  server.kill("SIGTERM");                                                         // in the middle of the request
  await new Promise(done => server.once("exit", done));                           // this client stays, like a load balancer
  console.log("the client got:", await answer);
}
'''},'A connection that stays open after the answer', client='node client.mjs')

CODES['hang'] = srv({'package.json': PKG,'server.mjs':r'''
import express from "express";
const app = express();
app.get("/stuck", () => {});                                   // never answers, a bug that happens
app.get("/slow", (req, res) => setTimeout(() => res.json({ ok: true }), 300));
const server = app.listen(Number(process.env.PORT ?? 3000));

process.once("SIGTERM", () => {
  setInterval(() => server.closeIdleConnections(), 50).unref();
  setTimeout(() => {
    console.log("grace period over, a request never finished");
    process.exit(1);
  }, Number(process.env.GRACE_MS)).unref();
  server.close(() => { console.log("all requests finished"); process.exit(0); });
});
''','shutdown.mjs':r'''
import { spawn } from "node:child_process";
const wait = ms => new Promise(r => setTimeout(r, ms));
const base = `http://localhost:${process.env.PORT}`;

export async function stopDuring(path) {
  const child = spawn("node", ["server.mjs"], { env: { ...process.env, GRACE_MS: "800" }, stdio: "inherit" });
  while (!(await fetch(base).then(() => true, () => false))) await wait(20);
  const answer = fetch(base + path).then(r => r.status, e => e.cause.code);
  await wait(50);
  child.kill("SIGTERM");
  const code = await new Promise(done => child.once("exit", done));
  return { path, client: await answer, code };
}
console.log(await stopDuring("/slow"));
console.log(await stopDuring("/stuck"));
'''},'A slow request and a stuck one during shutdown', client='node shutdown.mjs')

CODES['rotate'] = srv({'package.json': PKG,'rotate.mjs':r'''
import { SignJWT, jwtVerify } from "jose";
import { randomBytes } from "node:crypto";

const keys = new Map([["2026-11", randomBytes(32)]]);          // key name -> secret
let current = "2026-11";                                       // the key that signs new tokens

const issue = sub => new SignJWT({}).setProtectedHeader({ alg: "HS256", kid: current })
  .setSubject(sub).setIssuedAt().setExpirationTime("15m").sign(keys.get(current));

async function verify(token) {
  const pick = header => {
    const key = keys.get(header.kid);                          // look the name up in OUR list, nothing else
    if (!key) throw new Error("unknown key " + header.kid);
    return key;
  };
  return (await jwtVerify(token, pick, { algorithms: ["HS256"] })).payload.sub;
}
const attempt = (name, token) => verify(token).then(sub => console.log(name, "accepted, user", sub), e => console.log(name, "refused,", e.message));

const old = await issue("7");
await attempt("before the change:      old token", old);

keys.set("2026-12", randomBytes(32));                          // 1. add the new key next to the old one
current = "2026-12";                                           // 2. sign with the new one from now on
const fresh = await issue("8");
await attempt("both keys are known:    old token", old);
await attempt("both keys are known:    new token", fresh);

keys.delete("2026-11");                                        // 3. after 15 minutes no old token is alive
await attempt("old key is taken away:  old token", old);
await attempt("old key is taken away:  new token", fresh);
'''},'Changing the secret while people are logged in', client='node rotate.mjs')

CODES['shared'] = srv({'package.json': PKG,'servers.mjs':r'''
import express from "express";
import { rateLimit } from "express-rate-limit";
import { Redis } from "ioredis";

const redis = new Redis(process.env.REDIS_URL);

// The smallest shared store: Redis counts, and forgets the key when the window is over
class RedisStore {
  init(options) { this.windowMs = options.windowMs; }
  async increment(ip) {
    const key = "login:" + ip;
    const [[, totalHits], , [, left]] = await redis.multi().incr(key).pexpire(key, this.windowMs, "NX").pttl(key).exec();
    return { totalHits, resetTime: new Date(Date.now() + left) };
  }
  async decrement(ip) { await redis.decr("login:" + ip); }
  async resetKey(ip) { await redis.del("login:" + ip); }
}

const makeServer = store => {
  const app = express();
  app.use(rateLimit({ windowMs: 60_000, limit: 3, store }));
  app.get("/", (req, res) => res.sendStatus(204));
  return new Promise(done => { const s = app.listen(0, "127.0.0.1", () => done(s)); });
};

for (const [name, store] of [["own memory", () => undefined], ["shared in Redis", () => new RedisStore()]]) {
  const servers = [await makeServer(store()), await makeServer(store())];
  const seen = [];
  for (let i = 0; i < 8; i++) {                                 // a balancer that takes turns
    const { port } = servers[i % 2].address();
    seen.push((await fetch(`http://127.0.0.1:${port}/`)).status);
  }
  console.log(name.padEnd(16), seen.join(" "), "| let through:", seen.filter(s => s === 204).length);
  servers.forEach(s => s.close());
}
await redis.quit();
'''},'A limit of 3 on two servers, counted apart and counted together', client='node servers.mjs', redis=True)

CODES['jwt']['notes'] = {'auth.mjs': [
    ('process.env.JWT_SECRET', 'The value after ?? is only for this demo. A real server should refuse to start without a secret.'),
    ('setAudience(AUDIENCE)', 'Written into the token here, and asked for again in verifyToken.'),
    ('algorithms: ["HS256"]', 'Our list. The token cannot add to it.'),
    ('export const requireAuth', 'The outer function takes the roles, the inner one runs for every request.')]}
CODES['guard']['notes'] = {'app.mjs': [
    ('app.set("trust proxy", 1)', 'Explained in the lesson about limits.'),
    ('password !== "correct horse"', 'Stands for: find the user, then checkPassword() from the lesson before.'),
    ('requireAuth("admin")', 'You can read in the line of the route who may use it.')]}
CODES['logs']['notes'] = {'server.mjs': [
    ('redact:', 'Places that are blanked out before the line is written.'),
    ('genReqId:', 'Takes the id of the caller or makes one, and sends it back.'),
    ('customLogLevel:', 'Decides how important a request is, by its status.'),
    ('req.log.info(', 'A logger that already knows the request.')]}
CODES['drain']['notes'] = {'server.mjs': [
    ('ready = false', 'From now on /readyz answers 503. The server itself still works.'),
    ('await pause(300)', 'In production about 5 to 10 seconds.'),
    ('server.close(async', 'Runs its function when the last connection is gone.'),
    ('server.closeIdleConnections()', 'Repeated, because a connection can become idle after close().'),
    ('process.on("SIGINT"', 'Ctrl+C on your laptop takes the same way.')]}

PARTS = [
    part('prod', '🛫', 'Why a finished program is not ready yet', '''
<p>A family cooks wonderful food at home, and one day friends say that they should open a restaurant. The recipes are ready. Then the real work begins, and none of it is about taste. Somebody must stand at the door. The kitchen needs a fire exit. There has to be a book in which the evening is written down, a rule for the guest who orders forty plates and pays for none, and a habit for closing time, so that nobody is locked in with half a dessert. The food has not changed. What changed is that strangers come in.</p>
<p>Your notes service is in the same place. It answers correctly, it keeps its data in Postgres, and on your laptop it has exactly one visitor, who is friendly and knows how it works. <b>Production</b> is the word for the place where a program serves real people. The people are strangers, some are in a hurry, and a few are not friendly. The comparison has a limit, and it matters for this chapter. A restaurant sees a troublemaker once in a while. A machine on the internet is found by automatic scanners soon after it is switched on, and they try the same doors on every address, day and night. They do not mean you. They mean everybody.</p>
<h3>What goes wrong without the work</h3>
<p>Imagine the service goes online as it is. Anybody can read every note, because no route asks who is calling. You add a password, and a script tries ten thousand common passwords in an afternoon, because nothing counts the tries. A customer writes that something failed at three in the afternoon, and your log holds the line <code>error</code> four hundred times. You correct a bug and restart the server, and at that moment eleven people lose what they were saving. None of these is a bug in a route. Each is a missing habit around the routes.</p>
<p>This chapter adds the habits one after another. They come in the order in which a request meets them.</p>
<div class="tw"><table class="jt"><tr><th>The restaurant</th><th>The server</th><th>What we use</th></tr>
<tr><td>who you are, checked once</td><td>passwords, stored so that a thief gains little</td><td><code>scrypt</code> from Node.js</td></tr>
<tr><td>the wristband for the evening</td><td>a signed token with a short life</td><td><b>jose</b> 6.3.1</td></tr>
<tr><td>staff only behind this door</td><td>roles, and whose order it is</td><td>a small middleware</td></tr>
<tr><td>the rules on the wall</td><td>headers that make browsers careful</td><td><b>helmet</b> 9.0.0</td></tr>
<tr><td>one plate at a time</td><td>limits on how often</td><td><b>express-rate-limit</b> 8.7.6</td></tr>
<tr><td>the book of the evening</td><td>logs that a machine can search</td><td><b>pino</b> 10.4.0</td></tr>
<tr><td>the walk through before opening</td><td>tests against the whole app</td><td><b>supertest</b> 7.3.2</td></tr>
<tr><td>closing time</td><td>finish what is running, then stop</td><td>the signal <code>SIGTERM</code></td></tr></table></div>
<h3>Three ideas that return in every lesson</h3>
<p>The first is <b>decide on the server</b>. Whatever arrives from outside is a claim. A request says who it is, where it comes from and what it wants, and all three can be typed by hand. You met this idea with zod in {{ch:js-express}}, where the body of a request was a claim about its own shape. In this chapter a token is a claim about a person, and a header is a claim about an address. Each time the question is the same. You look for something the sender cannot make up.</p>
<p>The second is <b>more than one wall</b>. Passwords are stored in a slow form although the database should never leak. The login is limited although the passwords are slow to check. It looks like double work. It is there because each wall has a hole on some day, and the holes are seldom in the same place.</p>
<p>The third is <b>fail loudly at the start</b>. A server without its secret should refuse to start. A server that starts and then uses an empty secret looks healthy and is open to everybody. When you have the choice between an error at eight in the morning and a silent mistake for three months, take the error.</p>
<h3>The setting called production</h3>
<p>Express itself has one switch for this. If the environment variable <code>NODE_ENV</code> is <code>production</code>, its built in error handler no longer sends the stack of an error to the client, and compiled templates are kept in memory. You saw the first effect in {{ch:js-express}}. Many other packages read the same variable. Set it in the place where the server is started and not inside the code, so that the same code can run in both ways.</p>
<h3>An order for the work</h3>
<p>If you have only one afternoon before a service goes online, use it in this order. First put a guard on every route, because an open route needs no skill to abuse. Then check that each row belongs to the person who asks for it. Then add the limit on the login and set the number of proxies. These steps decide whether a stranger can take something. Headers, logs and the clean shutdown come next. They decide how well you sleep. Logs are often left for last, because on the first day nothing seems to be missing. Put them in before the first visitor all the same. The lines of a bad night cannot be written afterwards.</p>
<p>It also helps to write down what you want to protect. For the notes service this is a list of three things, the texts of the notes, the passwords, and the time in which the service answers. Read each lesson with the list beside you, and ask which of the three it protects. A measure that protects none of them can wait.</p>
<h3>What it costs, and what you may leave out</h3>
<p>All packages of this chapter together are a few lines of setup. The running cost is small as well, with one exception that is slow on purpose, the check of a password. The real price is attention. Each part has one setting that must fit your own situation, and a wrong value is worse than a missing part because it feels safe. The lessons point at these settings.</p>
<p>A tool that only you use, on your own machine, needs none of this. A service inside a company still needs nearly all of it. The network inside is not a wall you can lean on, because one infected laptop stands behind it. The subject on Zero Trust is built around this thought.</p>
<p>A common belief is that small sites are not interesting for attackers. Think of the scanners again. They do not read your page to find out if it is worth the trouble. They try a list, and a server that gives in becomes part of somebody else's network or loses its data for a ransom. Being small protects you from a person who is angry with you. It does not protect you from a list.</p>
''', kw=['production', 'hardening', 'NODE_ENV', 'security', 'defence in depth', 'fail fast', 'JWT', 'helmet', 'rate limit', 'logging', 'graceful shutdown']),

    part('setup', '💻', 'Install the production packages', '''
<p>Five packages run with the server and one is for tests. All are plain JavaScript, so the first commands are the same on every system. Only the way to set an environment variable differs.</p>
[[setup]]
<p>The secret is the most valuable line of your whole project. Whoever has it can write tokens for any user. It lives in the environment of the server and in the secret store of your platform. It never lives in the code, in git, in a chat or in a screenshot. On your laptop you can put it into a file named <code>.env</code> and start with <code>node --env-file=.env server.mjs</code>, which works on all three systems. Write <code>.env</code> into <code>.gitignore</code> before you create the file. Once a secret has been in git, treat it as known and make a new one, because the old version stays in the history.</p>
''', kw=['npm install jose', 'helmet', 'express-rate-limit', 'pino', 'supertest', 'JWT_SECRET', '.env', '--env-file', 'Windows', 'macOS', 'Linux']),

    part('passwords', '🔑', 'Passwords: keep only what you need to recognise them', '''
<p>A cloakroom attendant wants to be sure that the right person collects a coat, so she could write down the house key code of every guest. It would work, and it would be a terrible idea. One lost notebook, and every house in town is open. A better attendant asks each guest to press a thumb into a piece of clay. When the guest comes back, she compares a new print with the old one. The clay is enough to recognise a guest. It is not enough to open a door.</p>
<p>A password is the key code. People use the same one in many places, so a list of passwords from your small service opens mailboxes and shops elsewhere. The print in clay is called a <b>hash</b>. A hash function turns any text into a string of fixed length, always the same for the same text, and nobody can compute the way back. You store the hash. At login you hash what the person typed and compare the two. The comparison with clay fails at one point. A thumb cannot be guessed, but a password can. A thief with a list of hashes does not need the way back. He takes a list of common passwords, hashes each one, and looks for a match.</p>
<h3>Slow on purpose</h3>
<p>So the important question is how many guesses per second the thief can make. An ordinary hash like SHA-256 is built to be fast, because it is used to check large files. For passwords that is exactly wrong. A <b>password hash</b> is a function that is slow by design and also needs much memory, so that a guess costs something. Node.js has <code>scrypt</code> built in. This program stores the same password for two people and then measures.</p>
[[hash]]
<p>Read the first two lines of the output. Asha and Ravi have the same password, and the stored texts are different. This comes from the <b>salt</b>, sixteen random bytes that are made fresh for every person and mixed into the hash. The salt is not secret. It is stored in front of the dot, and the check needs it. What it does is to spoil bulk work. Without it, a thief hashes a word once and compares it with a million rows. With it, he has to start again for every single row.</p>
<p>Then look at the last line. One check with scrypt takes some hundred milliseconds on this machine. One SHA-256 takes a few millionths of a second. Between them lies a factor of more than ten thousand. A person who logs in once in the morning does not notice a third of a second. For somebody who wants to try a billion guesses, it is the difference between an evening and many years. A thief will use better hardware than this machine, and the memory is there for that case, because memory is much harder to make cheap than arithmetic.</p>
<h3>How the settings work</h3>
<p>The object <code>COST</code> holds three numbers. <code>N</code> is the work, and it must be a power of two. <code>r</code> is the size of a block. Memory for one hash is 128 times <code>N</code> times <code>r</code> bytes, so here it is 128 × 131,072 × 8, which is 134,217,728 bytes or 128 MB. <code>p</code> is how many such runs are done. Node.js refuses to use that much memory by default, and that is why <code>maxmem</code> is raised. The values are the first choice for scrypt in the <a href="https://github.com/OWASP/CheatSheetSeries/blob/master/cheatsheets/Password_Storage_Cheat_Sheet.md" target="_blank" rel="noopener">OWASP cheat sheet on password storage</a>. The same page prefers a newer function named Argon2id where it is available, and names scrypt as the next choice.</p>
<p>The check does not compare with <code>===</code>. It uses <code>timingSafeEqual</code>, which always looks at every byte. An ordinary comparison may stop at the first difference, so its duration tells a patient observer a little about how much was right. With a salted hash the danger is small. The safe function costs nothing, so use it for every secret and forget the question.</p>
<p>One day these numbers will be too small, because computers become faster. You cannot compute the new hash from the old one, since you do not have the password. But once in a while you do have it for a moment, when the person logs in. So store the settings together with each hash, for example as <code>scrypt.17.8.1</code> in front of the salt. At a successful login, compare the stored settings with the current ones, and if they are older, hash the password again and save the new text. After some months, nearly all active users have been moved without noticing.</p>
<h3>What it costs your server</h3>
<p>The heavy work does not run on the main thread. <code>scrypt</code> without <code>Sync</code> in its name is given to a small group of helper threads, four by default, so other requests go on while it runs. But only four logins can be computed at a time. If each takes about 320 milliseconds, the whole process manages some twelve logins per second, and four at once hold 512 MB of memory. That is plenty for people. It also means that a script can keep your server busy simply by sending wrong passwords, and this is one more reason for the limit in a later lesson.</p>
<p>Two habits belong to the login route. Give the same answer for an unknown user and for a wrong password, for example <code>wrong user or password</code>. Two different texts would tell a stranger which addresses have an account. And compute a hash in both cases. If the answer for an unknown user comes back at once and the other one after 300 milliseconds, the clock tells what the text hides.</p>
<h3>When to leave it out</h3>
<p>The best password table is the one you do not have. If your users already have an account with a company login or with a large provider, let that provider check the password, and receive only the result. The chapters on OAuth and OpenID Connect in the Zero Trust subject explain how. Passkeys go one step further and need no password at all. Write your own password check when you have a reason, and then write it as above.</p>
<p>Many people say that they encrypt passwords. Listen to the word. What is encrypted can be decrypted by whoever has the key, and the key lies on the same server that was just broken into. A hash has no key. If a service can send you your old password by mail, it has stored it in a form that it can read, and you should not trust it with one that you use elsewhere.</p>
''', qa=True, qa_why='Two users with the same password must have different stored values, and login must answer the same way for an unknown user and for a wrong password. Both are quick checks.',
        kw=['password hashing', 'scrypt', 'salt', 'argon2id', 'SHA-256', 'timingSafeEqual', 'OWASP', 'user enumeration', 'libuv thread pool', 'maxmem']),

    part('jwt', '🎫', 'Tokens: a wristband that cannot be copied', '''
<p>At a festival you show your ticket once, at the main gate. Somebody looks at it carefully, perhaps with your passport, and then you get a wristband. For the rest of the day nobody asks for the ticket. The people at the stages glance at your wrist. They do not phone the office, and they do not know your name. They know what a real wristband of today looks like, and that is enough.</p>
<p>Checking a password is the main gate. It is slow, and we made it slower on purpose, so it must not happen at every request. After the login the server hands out a <b>token</b>, a piece of text that the client sends along with each later request. The most common form is the <b>JWT</b>, short for JSON Web Token. The comparison holds well with one exception. Everybody can see that a wristband is coloured cloth and try to paint one. A token carries a <b>signature</b>, a number that is computed from its text and from a secret key. Without the key, nobody can paint one that fits.</p>
<h3>Look inside one</h3>
<p>A JWT has three parts with dots between them. The first is the header, which names the way of signing. The second holds the <b>claims</b>, small facts such as who this is and until when it counts. The third is the signature. The first two are ordinary JSON, written with letters that survive in a header. This is called base64url, and it hides nothing. The program makes a token with the library jose, opens it, and then tries five ways of cheating.</p>
[[jwt]]
<p>Read the claims in the output. <code>sub</code> is the subject, so the user with the number 7. <code>iss</code> is the issuer, the service that made the token. <code>aud</code> is the audience, the service it was made for. <code>iat</code> is the time of issue, and <code>exp</code> is the end, 900 seconds or 15 minutes later. The names are short because a token travels with every request. <code>role</code> is our own addition. Notice that <code>decodeJwt</code> showed all of this without any key. Whoever holds a token can read it, so nothing secret belongs inside.</p>
<h3>Five ways to cheat</h3>
<p>Now the five attempts. In the first one the role was changed to <code>superadmin</code> and the old signature was left in place. The server computes the signature of the new text, gets a different number, and refuses. The second token was real and its time has passed. The third says <code>alg: none</code>, a way that exists in the standard and means that there is no signature. The fourth was signed by somebody with another key. The fifth is the most interesting. It was signed with the right key, but for the billing service. Without the check of the audience, a token from one service would open all others that share the key.</p>
<p>All of these checks happen in one call, and three of its settings are up to you. <code>algorithms</code> is the list of ways you accept. <code>issuer</code> and <code>audience</code> say who and for whom. <code>clockTolerance</code> allows five seconds of difference, because two machines never show exactly the same time. Try it yourself, and look at what happens when a server only decodes.</p>
<div class="viz" data-viz="ndjwt"></div>
<h3>The mistake that became famous</h3>
<p>These settings are not decoration. In December 2022 the authors of <b>jsonwebtoken</b>, a widely used library for this on Node.js, published a <a href="https://github.com/auth0/node-jsonwebtoken/security/advisories/GHSA-qwph-4952-7xr6" target="_blank" rel="noopener">warning with the number CVE-2022-23540</a>. In version 8.5.1 and older, a call without a list of algorithms and with an empty secret could fall back to <code>none</code>. A token without a signature was then accepted. The empty secret sounds unlikely until you think of a server that starts without its environment variable. A second <a href="https://github.com/auth0/node-jsonwebtoken/security/advisories/GHSA-8cf7-32gw-wr33" target="_blank" rel="noopener">warning on the same day</a> dealt with keys of the wrong type. Version 9.0.0 closed both. In both cases the token or a missing setting had a say in how the token was checked. The server alone must decide that.</p>
<p>How jose behaves with bad secrets can be tried.</p>
[[nosecret]]
<p>An empty secret is refused, and that is good. The secret <code>short</code> is accepted without a word. A thief who has one of your tokens can guess such a secret on his own computer, at full speed and without asking your server. The library cannot help you here, so check the length when the server starts, and make the secret from 32 random bytes as in the setup. The last lines show another way of signing with two keys. The private key signs and the public key can only check. It is the right choice when several services check tokens, because a service that can only check cannot make tokens when it is broken into.</p>
<h3>Where the client keeps it</h3>
<p>A mobile app or another server sends the token in the header <code>Authorization</code>, with the word <code>Bearer</code> in front. The word means the one who carries it, and it is meant literally. Whoever carries the token is let in. For a website the choice matters more. If JavaScript can read the token, for example from <code>localStorage</code>, then a script that somebody has smuggled into your page can read it too and send it away. A cookie with the settings <code>HttpOnly</code>, <code>Secure</code> and <code>SameSite=Lax</code> is out of reach for scripts and travels only over HTTPS. The browser sends it by itself, so the server must not change data in answer to a simple link. For a website of your own, the cookie is the safer place.</p>
<h3>What a token costs</h3>
<p>The great advantage is that no database is asked. The great disadvantage is the same fact. If a laptop is stolen, or a person loses the role of admin, the tokens that are already out there stay valid until they expire. You cannot call a wristband back. This is why they live only for minutes. The client then uses a second, longer lived secret, the refresh token, to get a new one, and that one is kept in the database, where it can be deleted. If you need every logout to work at once, a plain <b>session</b> is simpler. It is a random number in a cookie with a row in the database or in Redis behind it, and it costs one quick question per request.</p>
<p>For a website with one server and one database, a session is usually the better choice. Tokens are worth their trouble when many services have to recognise the same person without asking a central place. A widespread belief says that a JWT is the modern way and a session is the old one. They are two answers to the question where the knowledge is kept. The Zero Trust subject has a chapter on sessions and one on JSON Web Tokens if you want to go deeper.</p>
''', qa=True, qa_why='Token tests are among the most important security tests: missing, malformed, expired, changed, wrong audience and alg none must all fail with 401.',
        kw=['JWT', 'jose', 'SignJWT', 'jwtVerify', 'decodeJwt', 'access token', 'refresh token', 'session', 'claims', 'iss', 'aud', 'exp', 'alg none', 'CVE-2022-23540', 'CVE-2022-23539', 'jsonwebtoken', 'EdDSA', 'clockTolerance']),

    part('guards', '🚪', 'Guards: who you are, what you may do, and whose it is', '''
<p>In a hospital a nurse wears a badge. The badge opens the staff entrance, so nobody has to ask who she is. It does not open the medicine store, because that needs another right. And even a doctor with every right on the ward should not read the file of a neighbour who lies in another department and is not her patient. These are three different questions. The first is who you are. The second is what a person in your job may do. The third is whether this particular thing is any of your business.</p>
<p>The first question is called <b>authentication</b>. The other two are <b>authorization</b>. The words look alike, and they are mixed up all the time. In a service, the first question is answered once for every request, by the token. The second is often answered for a whole route, by a role. The third depends on the row in the database, so it can only be answered after the row has been read. The hospital has one advantage over you. A person who opens the wrong file might be seen by a colleague. A server has no colleague who looks up.</p>
<h3>A guard as middleware</h3>
<p>A guard is an ordinary middleware from {{ch:js-express}}. It either answers the request itself or calls <code>next()</code>. Here is an app with a login, a route for every user, and a route only for admins. Two people log in, Ravi with the role customer and Asha as admin.</p>
[[guard]]
<p>Follow the five lines of the output. Without a token the answer is <b>401</b>, and the header <code>WWW-Authenticate</code> tells the client which kind of proof is missing. A text that is no token at all gives 401 too. With a real token Ravi reads his orders. When he tries to delete one, he gets <b>403</b>, and Asha gets 204 for the same request. The two numbers have different meanings. 401 says that the server does not know who you are, and logging in may help. 403 says that it knows you very well, and logging in again will change nothing. A good client shows a login page for the first and a sentence for the second.</p>
<p>Look at how the guard is used. <code>requireAuth()</code> stands in the line of the route, before the handler, so you can see for every route who may use it. The function returns a function. The outer one receives the roles when the app is built, and the inner one runs for each request. The guard puts the claims into <code>req.user</code>, and later code never touches the token again.</p>
<h3>The third question is the one that is forgotten</h3>
<p>Now a service with two orders. Order 1 belongs to user 7 and order 2 to user 8. The first route asks only for a valid token. The second also asks whose order it is.</p>
[[owner]]
<p>The first line of the output is a data leak. User 7 is logged in, the token is perfect, and the route happily hands over the order of somebody else. All that was needed was to write a 2 instead of a 1 in the address. No tool raises an alarm, because every single request looks normal. This mistake has a name, broken object level authorization, and it leads the <a href="https://github.com/OWASP/API-Security/blob/master/editions/2023/en/0xa1-broken-object-level-authorization.md" target="_blank" rel="noopener">OWASP list of API risks from 2023</a>. It is so common because the route works in every test that a friendly developer writes. You test with your own account and see your own orders.</p>
<p>The careful route reads the order and then compares its owner with <code>req.user.sub</code>. For an order of somebody else it answers 404, the same as for an order that does not exist. A 403 would also be correct, but it would confirm that order 2 exists. In a real service, put the owner into the question itself, as in <code>where id = $1 and owner_id = $2</code>. Then a forgotten comparison cannot happen, because a foreign row never reaches your code. You could write a <code>getOrder(id)</code> and hope that everybody compares afterwards. A <code>getOrderOf(user, id)</code> does not leave the choice.</p>
<h3>How this works inside, and what can slip</h3>
<p>Express runs middleware in the order in which you wrote it. A route that is registered above the guard is never guarded. For a group of routes, hang the guard on the router, so that a new route is protected without anybody thinking of it. Then list the public routes by hand. A forgotten entry on a list of public routes locks somebody out, and you hear about it in an hour. A forgotten guard lets somebody in, and you hear about it in a year or never.</p>
<p>A second weak point is the role inside the token. It was true when the token was made. If Asha loses her job at noon, her token still says admin until it expires. For most actions fifteen minutes are fine. For the few that really hurt, such as paying out money or deleting an account, read the role from the database at that moment.</p>
<p>A third weak point is a list. The route for one order is careful, and next to it stands <code>GET /orders</code>, which returns all orders because somebody wrote it for the admin page. Search results, exports and counters are the same kind of route. When you add the owner to your queries, start with the routes that return many rows, since one mistake there leaks everything at once. Changing data has a variant of the problem. If a body may contain <code>owner_id</code>, a user can give an order to somebody else or take one. The strict schema from {{ch:js-express}} refuses such a field, and the owner is always taken from the token.</p>
<h3>What it costs, and when it is too little</h3>
<p>Checking an HS256 signature takes a tiny part of a millisecond, so do it on every request without a second thought. The check of the owner needs no extra question to the database when it is part of the query. As the rules grow, with teams, shared folders and guests, roles in a token are no longer enough, and the rules deserve a place of their own. The System Design subject has a chapter on authorization in an architecture. It is an optional read.</p>
<p>A belief that causes much damage is that a number nobody can guess protects a record. Long random ids are a fine habit, and they do make it harder to try one after another. But ids travel. They stand in links, in logs, in mails and in screenshots. An id says which record you mean. It never proves that you may see it.</p>
''', qa=True, qa_why='Test every route with two ordinary users and swap their ids. It is the cheapest security test there is, and it finds the most common serious API bug.',
        kw=['authentication', 'authorization', '401 vs 403', 'role', 'requireAuth', 'middleware', 'Bearer token', 'WWW-Authenticate', 'BOLA', 'IDOR', 'object level authorization', 'owner check', 'OWASP API Security']),

    part('helmet', '⛑️', 'Headers that make the browser careful', '''
<p>A browser is a very obliging guest. It runs scripts from anywhere, it lets your page be shown inside another page, and if a file has an odd type, it guesses. These habits come from a time when the web was more trusting, and they cannot be changed for everybody without breaking old sites. So a server has to ask for stricter manners, with headers in its answer. <b>helmet</b> is a middleware that sends a sensible set of them. The app below has one route before helmet and one after it.</p>
[[helmet]]
<p>The first route has only <code>x-powered-by: Express</code>, which tells every scanner what you use. The second has lost that line and gained twelve others. You do not have to know them all. Four do most of the work.</p>
<div class="tw"><table class="jt"><tr><th>Header</th><th>What it asks of the browser</th></tr>
<tr><td><code>content-security-policy</code></td><td>run scripts only from this site, and none that stand inside the page. If somebody manages to put a script into a note, it does not run</td></tr>
<tr><td><code>strict-transport-security</code></td><td>for the next year, 31,536,000 seconds, use only HTTPS here, even if a link says http. Browsers ignore it over plain http</td></tr>
<tr><td><code>x-content-type-options</code></td><td>believe the type I send and do not guess</td></tr>
<tr><td><code>x-frame-options</code></td><td>do not show this page inside a page of another site, where an invisible button could lie on top</td></tr></table></div>
<p>The order counts, as with every middleware. The route <code>/plain</code> stands above <code>app.use(helmet())</code> and gets nothing. For a service that only sends JSON, the default values fit and you are finished. For real pages the content security policy needs work, because it blocks scripts from other sites, such as a map or a payment form, until you name them. Open the console of the browser. It says exactly what was blocked. Do not switch the policy off because one script fails. Add the one address that is missing.</p>
<p>helmet is not a shield around the server. It does not stop a single request, and a script that uses <code>fetch</code> from Node.js ignores all of it. It protects the people who use your site with a browser. It also has nothing to do with CORS, which decides which other sites may read your answers. That is explained in {{ch:js-http-node}}.</p>
''', qa=True, qa_why='A test that checks two or three of these headers keeps a later change from removing helmet without anybody noticing.',
        kw=['helmet', 'security headers', 'Content-Security-Policy', 'Strict-Transport-Security', 'HSTS', 'X-Content-Type-Options', 'X-Frame-Options', 'X-Powered-By', 'clickjacking', 'XSS']),

    part('ratelimit', '🚦', 'Limits: a fair share for everybody', '''
<p>A baker sells warm rolls on Saturday. One morning a man buys all three hundred, and the forty people behind him go home with nothing. The next week there is a sign that says ten for each customer. The sign is not an insult to anybody. Nearly every customer wants six and never notices it. It exists for the one case that ruins the morning for the rest.</p>
<p>A <b>rate limit</b> is this sign for a server. It counts how many requests one caller has made within a period, and when the share is used up, it answers <b>429 Too Many Requests</b> and says when to come back. Two things are harder than at the bakery. The baker sees who is standing in front of him, and the server sees only an address, which can stand for a whole office or be one of a thousand used by the same person. And the baker loses rolls, while a server that checks passwords loses something else. Each try is a chance to guess right.</p>
<h3>Five wrong passwords</h3>
<p>The login route of our app has a limit of 3 tries per minute, small enough to watch. A script guesses five times. Then somebody else tries once.</p>
[[limit]]
<p>The first three tries were checked and refused with 401. The fourth and the fifth got 429, and here is the important part. Their password was never looked at. Even the right one would have been refused. The caller also gets help. The header <code>RateLimit</code> says how many tries remain in <code>r</code> and how many seconds are left in <code>t</code>, and <code>Retry-After</code> says how long to wait. A well made client reads this and waits by itself. The last line shows that another address has its own share.</p>
<p>Three per minute sounds strict. Compare it with what a script can do otherwise. A PIN with four digits has 10,000 values. With 5 tries a minute, trying them all takes 2,000 minutes, about 33 hours. Without a limit, it is over before your coffee is ready. A limit does not make guessing impossible. It turns minutes into days, and in that time somebody can notice.</p>
<h3>Whose address is it</h3>
<p>The limiter needs to know who is calling, and by default it takes <code>req.ip</code>. Now remember that a real server rarely faces the internet by itself. A <b>proxy</b> stands before it, for example a load balancer, which takes the request and passes it on. For your server every request then comes from the same machine. The proxy knows this and writes the address it has seen into a header named <code>X-Forwarded-For</code>. If something is there already, it appends its own finding at the end. And something may be there already, because the caller can write the header too. Here a caller invents <code>1.2.3.4</code>, the proxy adds the true address, and three apps with different settings read it.</p>
[[spoof]]
<p>Each line is a different world. With <code>false</code>, Express ignores the header and sees the proxy, which here is <code>127.0.0.1</code>. All your visitors share one budget, and three wrong passwords of a stranger lock out everybody. With <code>1</code>, Express believes one machine, its direct neighbour, and takes the address that this neighbour has written. That is right. With <code>true</code>, it believes everybody and takes the far end of the list, which the caller has made up. The caller writes a new number each time and has a fresh budget for ever. The setting is one word, and two of its three values are holes.</p>
<div class="viz" data-viz="ndproxy"></div>
<p>So count the proxies between the internet and your server, and write that number. If you are not sure, add a temporary route that returns <code>req.ip</code> and call it from your phone. You should see the address of your phone.</p>
<h3>How the counting works, and where it breaks</h3>
<p>The limiter keeps a small table in memory with one row for each address, a count and a time at which the count starts again. This way is called a fixed window. It is simple and has a known weakness. A caller can use the whole share at the end of one window and again at the start of the next. For logins this does not matter much. Other ways, such as the token bucket, are explained in the System Design chapter on rate limiting and load shedding. It is an optional read.</p>
<p>The larger problem is the word memory. In {{ch:js-express-data}} the notes had to leave the memory of the process because there were two servers. The counts have the same problem.</p>
<div class="viz" data-viz="ndlimit"></div>
<p>The cure is a count that all servers share. Redis is a small, fast store in memory that is made for such things, and an assignment at the end of this chapter builds it.</p>
<p>There is one more trap in the window. The time starts with the first request of an address, so two callers have different windows. That is what you want. If all windows started at the full minute, every waiting script would come back at the same second, and your server would feel a small wave each minute. The same thought applies to the clients you write yourself. When you get 429, wait as long as <code>Retry-After</code> says and add a small random time, so that a thousand copies of your program do not return together.</p>
<h3>What it costs, and where to put it</h3>
<p>Counting in memory costs next to nothing. A shared count costs a trip to Redis for each request, so many services put a generous limit on everything in the proxy and a strict one only on the routes that need it. Those are the login, the reset of a password, the sending of mails and everything that costs you money. Think also about whom you count. For a login, count the address, and count the user name as well, because a patient attacker uses many addresses for one account. Do not lock an account for ever after some wrong tries. That would give any stranger a way to lock out your customers.</p>
<p>Some people think a rate limit protects against a flood of traffic from thousands of machines. It does not. Each refusal is still a request that your server has to receive and answer. A flood must be stopped in front of you, by the network of your provider. The limit inside the app is for the single caller who takes too much, by mistake or by intention.</p>
''', qa=True, qa_why='Testers check that login, signup and password reset have limits, that 429 carries Retry-After, and that a made up X-Forwarded-For does not give a new budget.',
        kw=['rate limit', 'express-rate-limit', '429 Too Many Requests', 'Retry-After', 'RateLimit header', 'draft-8', 'trust proxy', 'X-Forwarded-For', 'req.ip', 'brute force', 'fixed window', 'Redis store']),

    part('logging', '📝', 'Logs: a diary that a machine can search', '''
<p>Every ship has a logbook. At fixed times somebody writes down the position, the weather and what happened, always in the same columns. Nobody reads it on a good day. But if the ship arrives with a hole in its side, the book answers questions that nobody had thought of when the lines were written. A diary that said "a rough night" would be nicer to read and worth nothing.</p>
<p>The <b>log</b> of a server is this book. You cannot stop a program in production and look around with a debugger, because people are using it. All you will ever know about last Tuesday is what it wrote down on last Tuesday. The comparison is too comfortable in one respect. A ship has one book and one writer. Your service has several copies, each writes about hundreds of requests at the same time, and all the lines arrive in one large heap. So the writing has to be made for searching.</p>
<h3>From sentences to facts</h3>
<p>With <code>console.log("order 42 looked up")</code> a person can read the line and a machine cannot do much with it. To find all lines about order 42, you search for text and also find order 420. <b>Structured logging</b> means that each line is one JSON object with named fields. <b>pino</b> is a fast library that writes such lines, and <b>pino-http</b> adds one line for every request. The server below answers three requests. One works, one asks for something that does not exist, and one crashes.</p>
[[logs]]
<p>Take the lines one at a time. The number in <code>level</code> is the importance. 30 is info, 40 is a warning and 50 is an error. Because these are numbers, an alarm can say everything from 50 upwards. The 404 is a warning because it is the mistake of the caller. The crash is an error with its message and its stack. For the client the same crash was only <code>internal error</code>, as in {{ch:js-express}}. The details are in the book and not in the answer.</p>
<p>Now look for <code>req-abc</code>. The client sent this text in the header <code>x-request-id</code>, and it stands on both lines of its request, also on the one that was written inside the handler with <code>req.log</code>. This is the <b>request id</b>, and it is the most useful field of all. The server also sends it back, so a customer who saw an error can tell you the id, and you find the whole story of this one request among millions. If the caller sends no id, the server makes one. The other two requests show this.</p>
<h3>What must never be in the book</h3>
<p>The first request carried a token in its header, and the handler carelessly logged a user object with a password in it. Both appear as <code>[hidden]</code>. This is the setting <code>redact</code>, a list of places that pino blanks out before it writes. Logs are copied to other systems, kept for months and read by many people, so they are a favourite place for secrets to leak. The list is a safety net and no plan. It knows only the places you named, and a password in another field passes through. The plan is to log the few fields you need, <code>orderId</code> for example, and never a whole object because it is convenient.</p>
<h3>The id without passing it around</h3>
<p><code>req.log</code> knows the request because it hangs on <code>req</code>. A function deep inside, such as the repository, has no <code>req</code>, and you do not want to hand it through ten functions. Node.js has a tool for this, <code>AsyncLocalStorage</code>. It is like an invisible pocket. Everything that runs because of one request, also after an <code>await</code>, finds the same pocket.</p>
[[als]]
<p>Two requests run at the same time, and their lines are mixed. The order of the second is even loaded first. Still each line has the right id, although <code>loadOrder</code> never received one. The <code>mixin</code> function runs for every line and takes the id out of the pocket. Inside, Node.js notes for each promise which pocket was active when it was created, and restores it when the code after the <code>await</code> goes on. A plain global variable could not do this. The second request would overwrite the id while the first is waiting.</p>
<p>The id becomes even more useful when it travels. If your service calls another one, send the same id along in the header <code>x-request-id</code>. The other service writes it into its own lines, and one search then shows the way of a request through the whole house. Treat an id from outside like every other input. Accept it only if it is short and has plain letters, digits and dashes, and otherwise make your own. Our example takes whatever arrives, to keep the program short.</p>
<h3>What it costs</h3>
<p>Writing a line with pino costs the server very little. The expensive part comes later, because somebody stores all these lines, and the bill grows with every byte. A good start is one line per request and one for each decision that you would want to know about afterwards. Write to the standard output and let the platform collect it. A program that manages its own log files needs code for full disks and for old files, and the platform has that already. On your laptop, <code>pino-pretty</code> turns the JSON into coloured lines. In production, keep the JSON.</p>
<p>For a script that you run by hand, <code>console.log</code> is the right tool. There is nobody else to search the lines. For a server, change early, because the lines you need are always the ones from before.</p>
<p>It is easy to think that more logging gives more knowledge. After some time the important line is buried under a thousand that say that everything is fine, and nobody looks any more. Before you add a line, imagine the evening on which you would search for it. If you cannot imagine that evening, leave the line out. The System Design subject has a chapter on observability that puts logs next to metrics and traces. You can read it later.</p>
''', qa=True, qa_why='When a test fails in a shared environment, the request id from the answer leads to every server line of exactly that request.',
        kw=['pino', 'pino-http', 'structured logging', 'JSON logs', 'request id', 'x-request-id', 'redact', 'log levels', 'AsyncLocalStorage', 'mixin', 'pino-pretty', 'stdout']),

    part('testing', '🧪', 'A walk through the whole house before opening', '''
<p>Each part above works. What remains is the question if they work together, in the right order, on every route. A test of a single function cannot tell you. The guard may be perfect and stand below the route it should protect. So these tests knock at the door like a real client, with real HTTP.</p>
<p>The app was built for this from the start. <code>createApp()</code> returns the app and does not call <code>listen</code>. <b>supertest</b> takes such an app, opens a free port by itself for each request, sends it, and lets you write down what you expect.</p>
[[supertest]]
<p>Five tests, and each guards something that a small change could break. The first makes sure that the door is closed. The second and the third use the same route with two people, because a guard that refuses everybody would pass a test with only one. The fourth looks at two headers of helmet. The last one builds its own app with a fresh limiter. If it used the shared one, the tries of the other tests would already be counted, and the result would depend on the order of the tests. A function that builds the app makes this easy. An app that is created once in a file and shared by everybody makes it painful.</p>
<p>Notice what is tested. Nobody asks if <code>jwtVerify</code> was called. The tests ask what a stranger, a customer and an admin get. You could replace jose with another library tomorrow, and they would still be right.</p>
<p>These tests are fast enough for every commit, because nothing is deployed. They do not replace a look at the real environment. The number of proxies, the HTTPS of your platform and the real secret exist only there. Tests of other services and of agreements between teams are the topic of {{ch:js-api-testing}}.</p>
''', qa=['supertest', 'node:test'], qa_why='No deployed server, real HTTP, and the whole chain of middleware is under test. This runs on every commit.',
        kw=['supertest', 'node:test', 'API testing', 'integration test', 'createApp', 'auth test', 'rate limit test', 'test isolation']),

    part('shutdown', '🛑', 'Closing time: finish, then switch off the light', '''
<p>A small restaurant closes at ten. At ten sharp the owner could switch off the light and lock the door, and the couple at table four would sit in the dark with half a dessert. No restaurant does this. At a quarter to ten the sign at the door is turned to closed. Whoever is inside finishes the meal and pays. Then the kitchen is cleaned, and only at the very end does somebody turn off the gas.</p>
<p>A server is stopped far more often than you may think. Every new version means that the old process ends. A platform that needs fewer copies at night stops some of them. A machine gets an update. In each case the operating system sends a <b>signal</b>, a tiny message to a process. The polite one is <b>SIGTERM</b>, please finish. After some time follows <b>SIGKILL</b>, which no program can catch. The time between them is the <b>grace period</b>. In Kubernetes it is <a href="https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination" target="_blank" rel="noopener">30 seconds unless you change it</a>. The restaurant differs in one point. Its guests see the sign. The clients of a server do not, so somebody has to tell the balancer that sends them.</p>
<h3>What happens if you do nothing</h3>
<p>A Node.js program without a listener for SIGTERM ends at once. This server has a report that takes 800 milliseconds. After 200 of them the signal arrives.</p>
[[nodrain]]
<p>The client got no status at all. The line was simply cut, and <code>UND_ERR_SOCKET</code> is what <code>fetch</code> says about it. The bad part is the doubt. Was the payment made or not. The client cannot know, and if it tries again, it may pay twice. Multiply this by the number of requests that are running and by the number of deploys in a week, and you have a small, steady stream of errors that nobody can explain, because each time they are gone after a second.</p>
<h3>The four steps</h3>
<p>A <b>graceful shutdown</b> does the same as the restaurant. The server says that it is not ready, so the balancer sends no new guests. It waits a moment, because the news needs time to arrive. It closes the door and lets the running requests finish. At the end it closes the database and leaves. Here it is with a real SIGTERM during a real query.</p>
[[drain]]
<p>Put the two outputs next to each other. The report started at 100 milliseconds and the signal came at 300. Shortly after, <code>/readyz</code> answers 503. That is the sign on the door, and it is for the balancer. The server itself still works. After a pause the door closes, and a new request gets <code>ECONNREFUSED</code>. The report is untouched by all this. It ends with 200, and only then the pool is closed. If the pool were closed first, the running query would lose its connection, and all the politeness would have been for nothing. The exit code is 0, which tells the platform that everything is in order.</p>
<p>The pause is 300 milliseconds here so that you do not have to wait. In real life take several seconds, longer than the time your balancer needs to notice. Play with the numbers.</p>
<div class="viz" data-viz="nddrain"></div>
<h3>The guest who has paid and does not leave</h3>
<p>There is a line in the program that looks unnecessary, the one with <code>setInterval</code>. HTTP connections are kept open after an answer, because the next request can use them again. You know this from {{ch:js-http-node}} as keep-alive. <code>server.close()</code> closes the connections that are idle at this moment. A connection that is busy at this moment becomes idle a little later, and then nobody closes it. The next program shows it with a client that stays, as a balancer does.</p>
[[idle]]
<p>Both times the client had its answer after a third of a second. The first server went on waiting for seconds, for a connection on which nothing happened any more. With many connections and an impatient platform, that can end in a SIGKILL after perfectly finished work. The sweeping closes such connections as soon as they are idle. The authors of Node.js have changed <code>server.close()</code> so that a future version does this by itself, but the version 26.15.1 that is used here does not.</p>
<h3>A limit for patience</h3>
<p>Some requests never end. A handler has forgotten to answer, or another service hangs. The program therefore sets a timer and ends with code 1 when it runs out. Choose a time shorter than the grace period of the platform, so that you can still write a line into the log. After a SIGKILL there is no last line. An assignment below tests this case.</p>
<p>The same care is needed at the other end. When a program throws an error that nobody catches, its state is unknown. Do not catch <code>uncaughtException</code> and carry on. Log it, end the process, and let the platform start a fresh one.</p>
<p>A word about two addresses that platforms ask for. <code>/livez</code> answers the question whether the process is alive. If it fails, the platform starts the process again. <code>/readyz</code> answers whether it can take work now. If it fails, the platform only sends the work elsewhere. Do not mix them. If <code>/livez</code> asks the database, then a short trouble in the database makes the platform restart all your healthy servers at the same time, and a small problem becomes a big one. The database belongs into <code>/readyz</code> at most.</p>
<h3>What it costs, and a wrong belief</h3>
<p>The code is some thirty lines, once per service. Each deploy takes some seconds longer. For a script or a job that can simply run again, you do not need it. For work that takes longer than the grace period, such as a report of ten minutes, no shutdown code can help. Such work belongs into a queue, where another worker can pick it up again.</p>
<p>Many believe that this is the task of the platform, since it can start the new version before it stops the old one. That is necessary, and it is only half. The platform can send new guests elsewhere. It cannot finish the dessert of those who are already sitting at your table.</p>
''', qa=True, qa_why='Keep a small load test running while a new version is deployed. The number of failed requests should be zero, and this test finds a missing shutdown at once.',
        kw=['graceful shutdown', 'SIGTERM', 'SIGKILL', 'server.close', 'closeIdleConnections', 'keep-alive', 'readiness probe', 'readyz', 'pool.end', 'Kubernetes termination', 'terminationGracePeriodSeconds', 'uncaughtException', 'zero downtime deploy']),

    part('lab', '🧪', 'Hands on lab and assignments', '''
<p>Take your notes service from the last two chapters and make it ready for strangers. Plan about two hours, and write the tests as you go.</p>
<div class="lab"><p><b>Lab: the notes API meets the public.</b></p>
<ol><li>Create a table <code>users</code> with a name, a role and the stored password hash. Add one user with a small script that calls <code>hashPassword</code>.</li>
<li>Add <code>POST /login</code>. It checks the password and returns a token that lives 15 minutes. Refuse to start when <code>JWT_SECRET</code> is missing or shorter than 32 characters.</li>
<li>Give the notes an owner. Put <code>requireAuth()</code> on the router, and add the owner to every query of the repository.</li>
<li>Add <code>helmet()</code> at the top and a limit of 5 tries per minute on the login.</li>
<li>Replace every <code>console.log</code> with pino. Hide the authorization header and return <code>x-request-id</code>.</li>
<li>Add <code>/livez</code>, which always answers 200, and <code>/readyz</code>, which asks the database <code>select 1</code> and answers 503 during shutdown.</li>
<li>Add the shutdown from the last lesson. Start a slow request, press <code>Ctrl+C</code>, and check that it still gets its answer. On all three systems <code>Ctrl+C</code> sends <code>SIGINT</code>, which our function handles as well. On macOS and Linux you can also send <code>kill -TERM</code> with the process id. Windows has no such signal between processes, so use <code>Ctrl+C</code> there.</li>
<li>Write tests for 401, 403 or 404 with two users, and 429.</li></ol></div>
<h3>Assignments</h3>
<p>Each solution was run for this page.</p>
<div class="assign">
<div><b class="lv">Medium</b>A request never answers. Prove that your server still stops in time and tells the platform that something was wrong. Write a program that starts the server, sends SIGTERM during a slow request and then during a stuck one, and reads the exit codes.
<details class="sol"><summary>Solution</summary>[[hang]]<p>The slow request is finished and the code is 0. The stuck one is cut after the time that you allow, and the code is 1. The timers are marked with <code>unref()</code>, which means that a waiting timer alone does not keep the process alive. Signals between processes work this way on macOS and Linux. On Windows run it in WSL or in a container.</p></details></div>
<div><b class="lv">Hard</b>The secret for the tokens must be changed, perhaps because a colleague leaves. If you simply replace it, every logged in user is thrown out. Change it so that nobody notices.
<details class="sol"><summary>Solution</summary>[[rotate]]<p>Each key has a name, and the token carries it in the header as <code>kid</code>, short for key id. For a while the server knows two keys, signs with the new one and still accepts the old one. After 15 minutes no token of the old key is alive, and it can go. The name comes from outside, so it is used only to look into our own list. Never use it as a file name or put it into SQL. If the key was stolen, there is no gentle way. Remove it at once and let everybody log in again.</p></details></div>
<div><b class="lv">Hard</b>Two copies of your server run behind a balancer. Show that a limit of 3 lets 6 requests through, and then make both copies share one count.
<details class="sol"><summary>Solution</summary>[[shared]]<p>With their own memory, each server allowed three, so six got through. With Redis it was three. The store is a small class with the methods that the limiter calls. <code>INCR</code> adds one and returns the new number in a single step, so two servers can never read the same count. This is the lesson about races from {{ch:js-express-data}} in another place. <code>PEXPIRE</code> with <code>NX</code> sets the end of the window only on the first request. For real use there is a ready made package from the authors of the limiter, <code>rate-limit-redis</code>. Decide also what should happen when Redis is down, whether everybody passes or nobody does.</p></details></div>
</div>
''', qa=True, qa_why='Exit codes, two users with swapped ids and a deploy under load are three tests that most teams do not have and every team needs.',
        kw=['lab', 'JWT login', 'key rotation', 'kid', 'Redis', 'rate limit store', 'livez', 'readyz', 'exit code', 'assignments', 'solutions']),

    part('recap', '🧭', 'The chapter in one walk', '''
<p>A stranger knocks. The proxy passes the request on and writes down the address it saw, and Express believes exactly as many proxies as there are. helmet adds its polite requests for the browser. If the stranger wants to log in, the limiter counts the tries before anybody looks at the password. The password is compared with a slow, salted hash, and the answer is a token that lives for fifteen minutes.</p>
<p>The next request brings the token along. The guard checks the algorithm, the signature, the issuer, the audience and the age, and only then believes the name in it. The route checks the role, and the query asks for a row that belongs to this person. All the while the log receives one line for each request, with an id that connects them and without a single secret. When SIGTERM arrives, the server turns its sign, waits, closes the door, finishes, closes the pool and ends.</p>
<div class="tw"><table class="jt"><tr><th>Before you go online</th><th>How you can see it</th></tr>
<tr><td><code>NODE_ENV</code> is <code>production</code></td><td>an error page shows no stack</td></tr>
<tr><td>the secret has 32 random bytes and is not in git</td><td>the server refuses to start without it</td></tr>
<tr><td>every route has a guard or stands on the public list</td><td>a test calls each one without a token</td></tr>
<tr><td>rows belong to somebody</td><td>a test with two users and swapped ids gives 404</td></tr>
<tr><td><code>trust proxy</code> is the number of your proxies</td><td><code>req.ip</code> shows the address of your phone</td></tr>
<tr><td>bodies have a size limit</td><td>a large body gives 413</td></tr>
<tr><td>unused packages are gone and known holes are closed</td><td><code>npm ci</code> in the build, and <code>npm audit</code> once a week</td></tr>
<tr><td>a deploy loses no request</td><td>a small load runs during the deploy, with zero errors</td></tr></table></div>
<p>You have now built the guard, the order of the middleware, the way of handing the pool to the repository and the tests by hand. In a team of twenty people, everybody would do it a little differently. The next chapter shows a framework that has an opinion about all of this.</p>
''', kw=['recap', 'summary', 'production checklist', 'go live', 'npm audit', 'npm ci']),
]

INFO = {'title': 'Before strangers come in', 'panels': [
    panel([['e', '🎫'], ['t', 'jwtVerify(token, key)', {'b': 1, 'size': 11}]], 'Passport', 'Verify, never just decode.', 'Pin alg, iss and aud.'),
    panel([['e', '⛑️'], ['t', 'app.use(helmet())', {'b': 1, 'size': 11}]], 'Scanner', 'Safe headers by default.', 'No X-Powered-By.'),
    panel([['e', '🚦'], ['t', '429 Retry-After: 60', {'b': 1, 'size': 11}]], 'Queue', 'Limit logins per client.', 'Trust the right proxy.'),
    panel([['e', '🛑'], ['t', 'server.close()', {'b': 1, 'size': 11}]], 'Closing time', 'Drain, then close the pool.', 'Exit 0 before SIGKILL.')],
    'remember': 'Verify JWTs with a pinned algorithm, issuer and audience, add helmet and a login limiter, log JSON with a request id and redaction, test over HTTP with supertest, and drain requests on SIGTERM before closing the pool.'}

REAL = [
    ['🎫', 'jsonwebtoken, 22 December 2022', 'Without a list of algorithms and with an empty secret, a token without a signature could pass. The <a href="https://github.com/auth0/node-jsonwebtoken/security/advisories/GHSA-qwph-4952-7xr6" target="_blank" rel="noopener">advisory CVE-2022-23540</a> is the reason to name your algorithms in every call.'],
    ['🚪', 'OWASP API Security, 2023', 'The <a href="https://github.com/OWASP/API-Security/blob/master/editions/2023/en/0xa1-broken-object-level-authorization.md" target="_blank" rel="noopener">first entry of the list</a> is a route that checks who you are and forgets to check whose record it is.'],
    ['🛑', 'Kubernetes, at every deploy', 'A pod gets SIGTERM and then has <a href="https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination" target="_blank" rel="noopener">30 seconds by default</a> before SIGKILL. A server that ignores the first signal loses its running requests.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter makes Express ready for production: JWTs with jose, helmet, rate limits, pino logs, supertest and graceful shutdown.',
        'यह अध्याय Express को production के लिए तैयार करता है: jose से JWT, helmet, rate limits, pino logs, supertest और graceful shutdown।',
        'ಈ ಅಧ್ಯಾಯ Express ಅನ್ನು production ಗೆ ಸಿದ್ಧಗೊಳಿಸುತ್ತದೆ: JWT, helmet, rate limit, logs, shutdown.',
        'ଏହି ଅଧ୍ୟାୟ Express କୁ production ପାଇଁ ପ୍ରସ୍ତୁତ କରେ: JWT, helmet, rate limit, logs, shutdown।',
        'يجهّز هذا الفصل Express للإنتاج: رموز JWT مع jose وhelmet وتحديد المعدل وسجلات pino وsupertest والإيقاف اللطيف.',
        'Dieses Kapitel macht Express produktionsreif: JWTs mit jose, helmet, Rate Limits, pino-Logs, supertest und sauberes Herunterfahren.'),
    say('prod', 'Production', 'Like an airport, a production server needs a passport desk, a scanner, queue control, cameras and a closing routine.',
        'हवाई अड्डे की तरह production server को passport desk, scanner, queue control, cameras और closing routine चाहिए।',
        'ವಿಮಾನ ನಿಲ್ದಾಣದಂತೆ server ಗೆ ಐದು ವಿಷಯ ಬೇಕು.',
        'ବିମାନବନ୍ଦର ପରି server କୁ ପାଞ୍ଚଟି ଜିନିଷ ଦରକାର।',
        'مثل المطار يحتاج خادم الإنتاج مكتب جوازات وجهاز فحص وتنظيم طوابير وكاميرات وروتين إغلاق.',
        'Wie ein Flughafen braucht ein Produktionsserver Passkontrolle, Scanner, Warteschlangen, Kameras und eine Schließroutine.'),
    say('setup', 'Setup', 'Install jose, helmet, express-rate-limit, pino and pino-http, plus supertest for tests, and keep the JWT secret outside git.',
        'jose, helmet, express-rate-limit, pino और pino-http, और tests के लिए supertest install करें, और JWT secret git से बाहर रखें।',
        'jose, helmet, rate limit, pino, supertest install ಮಾಡಿ.',
        'jose, helmet, rate limit, pino, supertest install କରନ୍ତୁ।',
        'ثبّت jose وhelmet وexpress-rate-limit وpino وpino-http وsupertest للاختبارات، واحفظ سر JWT خارج git.',
        'Installiere jose, helmet, express-rate-limit, pino, pino-http und supertest, und halte das JWT-Geheimnis aus git heraus.'),
    say('passwords', 'Passwords', 'Store a slow, salted hash and never the password. The same password gives a different text for every user.',
        'Password नहीं, उसका धीमा और salt वाला hash रखें। एक ही password का हर user के लिए अलग text बनता है।',
        'Password ಅಲ್ಲ, salt ಇರುವ ನಿಧಾನ hash ಇಡಿ. ಒಂದೇ password ಗೆ ಪ್ರತಿ user ಗೆ ಬೇರೆ text.',
        'Password ନୁହେଁ, salt ଥିବା ଧୀର hash ରଖନ୍ତୁ। ସମାନ password ର ପ୍ରତି user ପାଇଁ ଅଲଗା text।',
        'خزّن تجزئة بطيئة مع ملح ولا تخزّن كلمة المرور أبداً. الكلمة نفسها تعطي نصاً مختلفاً لكل مستخدم.',
        'Speichere einen langsamen Hash mit Salt und nie das Passwort. Dasselbe Passwort ergibt für jeden einen anderen Text.'),
    say('jwt', 'JWT', 'A JWT is a signed wristband. Verify it with a pinned algorithm, issuer and audience, and answer 401 without a valid token and 403 without the role.',
        'JWT एक signed wristband है। उसे तय algorithm, issuer और audience से verify करें, valid token के बिना 401 और role के बिना 403 दें।',
        'JWT signed wristband. Algorithm, issuer, audience ಪರಿಶೀಲಿಸಿ.',
        'JWT signed wristband। Algorithm, issuer, audience ଯାଞ୍ଚ କରନ୍ତୁ।',
        'رمز JWT سوار موقّع، فتحقق منه بخوارزمية ومُصدر وجمهور محددين، وأجب بـ 401 دون رمز صالح و403 دون الدور.',
        'Ein JWT ist ein signiertes Armband. Prüfe es mit festem Algorithmus, Aussteller und Zielgruppe, 401 ohne gültiges Token, 403 ohne Rolle.'),
    say('guards', 'Guards', 'Three questions: who you are, what your role may do, and whether this record is yours. The last one is forgotten most often.',
        'तीन सवाल: आप कौन हैं, आपका role क्या कर सकता है, और क्या यह record आपका है। आखिरी अक्सर छूट जाता है।',
        'ಮೂರು ಪ್ರಶ್ನೆ: ನೀವು ಯಾರು, ನಿಮ್ಮ role ಏನು ಮಾಡಬಹುದು, ಈ record ನಿಮ್ಮದೇ. ಕೊನೆಯದು ಹೆಚ್ಚು ಮರೆಯುತ್ತದೆ.',
        'ତିନି ପ୍ରଶ୍ନ: ଆପଣ କିଏ, ଆପଣଙ୍କ role କଣ କରିପାରେ, ଏହି record ଆପଣଙ୍କର କି। ଶେଷଟି ବେଶି ଭୁଲିଯାଏ।',
        'ثلاثة أسئلة: من أنت، وماذا يسمح لك دورك، وهل هذا السجل لك. الأخير هو الأكثر نسياناً.',
        'Drei Fragen: wer du bist, was deine Rolle darf und ob dieser Datensatz dir gehört. Die letzte wird am häufigsten vergessen.'),
    say('helmet', 'helmet', 'helmet adds safe security headers and removes X-Powered-By with one line.',
        'helmet एक line में सुरक्षित security headers जोड़ता है और X-Powered-By हटाता है।',
        'helmet ಒಂದು ಸಾಲಿನಲ್ಲಿ security headers ಸೇರಿಸುತ್ತದೆ.',
        'helmet ଗୋଟିଏ ଧାଡ଼ିରେ security headers ଯୋଡ଼େ।',
        'يضيف helmet ترويسات أمان آمنة ويزيل X-Powered-By بسطر واحد.',
        'helmet setzt mit einer Zeile sichere Security-Header und entfernt X-Powered-By.'),
    say('ratelimit', 'Rate limits', 'A limiter answers 429 with Retry-After when a client spends its budget. Set trust proxy exactly and share counts in Redis across servers.',
        'Client का budget खत्म होने पर limiter Retry-After के साथ 429 देता है। trust proxy सही रखें और servers के बीच counts Redis में रखें।',
        'Limiter 429 ಮತ್ತು Retry-After ಕೊಡುತ್ತದೆ.',
        'Limiter 429 ଓ Retry-After ଦିଏ।',
        'يجيب المحدد بـ 429 مع Retry-After عند نفاد الميزانية، فاضبط trust proxy بدقة وشارك العدادات في Redis.',
        'Ein Limiter antwortet mit 429 und Retry-After. Setze trust proxy genau und teile die Zähler über Redis.'),
    say('logging', 'Logging', 'pino writes one JSON line per event with the request id, redacts secrets, and pino-http logs every request with its status and time.',
        'pino हर event के लिए request id के साथ एक JSON line लिखता है, secrets छुपाता है, और pino-http हर request status और समय के साथ log करता है।',
        'pino JSON lines ಬರೆಯುತ್ತದೆ, secrets ಮರೆಮಾಡುತ್ತದೆ.',
        'pino JSON lines ଲେଖେ, secrets ଲୁଚାଏ।',
        'يكتب pino سطر JSON لكل حدث مع معرّف الطلب ويخفي الأسرار، ويسجل pino-http كل طلب بحالته وزمنه.',
        'pino schreibt eine JSON-Zeile pro Ereignis mit Request-ID und schwärzt Geheimnisse, pino-http loggt jede Anfrage mit Status und Zeit.'),
    say('testing', 'Testing', 'supertest runs the app on a free port per request, so tests check status, headers and body over real HTTP without a deployed server.',
        'supertest हर request के लिए app को free port पर चलाता है, ताकि tests बिना deployed server असली HTTP पर status, headers और body जांचें।',
        'supertest ನಿಜವಾದ HTTP ಮೂಲಕ ಪರೀಕ್ಷಿಸುತ್ತದೆ.',
        'supertest ପ୍ରକୃତ HTTP ରେ ପରୀକ୍ଷା କରେ।',
        'يشغّل supertest التطبيق على منفذ حر لكل طلب، فتفحص الاختبارات الحالة والترويسات والجسم عبر HTTP حقيقي.',
        'supertest startet die App pro Anfrage auf einem freien Port, so prüfen Tests Status, Header und Body über echtes HTTP.'),
    say('shutdown', 'Shutdown', 'On SIGTERM, fail readiness, stop accepting, let requests in flight finish, close the pool and exit before the grace period ends.',
        'SIGTERM पर readiness fail करें, नए connections रोकें, चल रहे requests पूरे होने दें, pool बंद करें और grace period से पहले exit करें।',
        'SIGTERM ನಲ್ಲಿ requests ಮುಗಿಸಿ, pool ಮುಚ್ಚಿ.',
        'SIGTERM ରେ requests ଶେଷ କରି pool ବନ୍ଦ କରନ୍ତୁ।',
        'عند SIGTERM أفشل الجاهزية وأوقف القبول ودع الطلبات الجارية تنتهي ثم أغلق المجمع واخرج قبل انتهاء المهلة.',
        'Bei SIGTERM Readiness abschalten, keine neuen Verbindungen, laufende Anfragen beenden, Pool schließen und vor Ablauf der Frist beenden.'),
    say('lab', 'Lab', 'Ship the notes API with login tokens, helmet, a login limiter, pino logs, health endpoints, graceful shutdown and supertest tests.',
        'Notes API को login tokens, helmet, login limiter, pino logs, health endpoints, graceful shutdown और supertest tests के साथ ship करें।',
        'Notes API ಅನ್ನು ship ಮಾಡಿ.',
        'Notes API କୁ ship କରନ୍ତୁ।',
        'اشحن واجهة الملاحظات مع رموز الدخول وhelmet ومحدد الدخول وسجلات pino ونقاط الصحة والإيقاف اللطيف واختبارات supertest.',
        'Liefere die Notiz-API mit Login-Tokens, helmet, Login-Limiter, pino-Logs, Health-Endpunkten, sauberem Herunterfahren und supertest-Tests aus.'),
    say('recap', 'Recap', 'Count the tries, check the token, check the owner, write one line with an id, and finish the running requests before you stop.',
        'कोशिशें गिनें, token जाँचें, owner जाँचें, id के साथ एक line लिखें, और रुकने से पहले चल रहे requests पूरे करें।',
        'ಪ್ರಯತ್ನ ಎಣಿಸಿ, token ಮತ್ತು owner ಪರೀಕ್ಷಿಸಿ, id ಜೊತೆ ಒಂದು line ಬರೆಯಿರಿ, ನಿಲ್ಲುವ ಮೊದಲು requests ಮುಗಿಸಿ.',
        'ଚେଷ୍ଟା ଗଣନ୍ତୁ, token ଓ owner ଯାଞ୍ଚ କରନ୍ତୁ, id ସହ ଗୋଟିଏ line ଲେଖନ୍ତୁ, ବନ୍ଦ ପୂର୍ବରୁ requests ଶେଷ କରନ୍ତୁ।',
        'عُدّ المحاولات، وافحص الرمز والمالك، واكتب سطراً بمعرّف، وأنهِ الطلبات الجارية قبل التوقف.',
        'Versuche zählen, Token prüfen, Besitzer prüfen, eine Zeile mit Kennung schreiben und laufende Anfragen beenden, bevor du stoppst.'),
    say('practice', 'Hands-on', 'Practise reading a bearer header, a fixed window limiter, a log redactor and a shutdown planner.',
        'Bearer header पढ़ना, fixed window limiter, log redactor और shutdown planner का अभ्यास करें।',
        'Bearer, limiter, redactor, shutdown ಅಭ್ಯಾಸ.',
        'Bearer, limiter, redactor, shutdown ଅଭ୍ୟାସ।',
        'تدرّب على قراءة ترويسة Bearer ومحدد نافذة ثابتة ومخفي سجلات ومخطط إيقاف.',
        'Übe das Lesen eines Bearer-Headers, einen Fixed-Window-Limiter, einen Log-Redaktor und einen Shutdown-Planer.'),
]

QUIZ = spread([
    quiz('e', 'What does <code>helmet()</code> do?', ['It adds headers that ask the browser to be careful', 'It checks passwords', 'It stops requests from attackers', 'It limits the number of requests'], 0, 'It is about the answer, not the request.', 'helmet writes headers into the answer and removes X-Powered-By. It never refuses a request, so it is neither a login nor a limiter nor a wall.'),
    quiz('e', 'Which status tells a caller that it has made too many requests?', ['429', '403', '503', '401'], 0, 'It comes with Retry-After.', '403 means that this person may not do it, even with a single request. 503 says that the server cannot serve now, and 401 that it does not know the caller.'),
    quiz('e', 'Which signal does a platform send first when it wants to stop a server?', ['SIGTERM', 'SIGKILL', 'SIGINT', 'SIGSTOP'], 0, 'The polite one.', 'SIGKILL comes after the grace period and cannot be caught. SIGINT is what Ctrl+C sends.'),
    quiz('m', 'Two users choose the same password. Why are the stored texts different?', ['A random salt is mixed into each hash', 'scrypt gives a random result each time', 'The user name is encrypted with it', 'They are not, equal passwords give equal hashes'], 0, 'Sixteen bytes in front of the dot.', 'The salt is random, the function is not. With the same salt, scrypt always gives the same result, and that is how the check works.'),
    quiz('m', 'What does <code>decodeJwt(token)</code> prove?', ['Nothing, it only reads the text', 'That the signature is right', 'That the token has not expired', 'That the user exists'], 0, 'It works without any key.', 'Decoding turns base64url into JSON. Signature, age and audience are checked only by jwtVerify.'),
    quiz('m', 'A customer with a valid token calls a route that needs the role admin. Which status fits?', ['403', '401', '429', '400'], 0, 'The server knows who it is.', '401 would mean that logging in could help. Here it cannot, because the person is known and has no right to do this.'),
    quiz('m', 'User 7 is logged in, changes the number in the address and reads the order of user 8. What is missing?', ['A check of the owner of the row', 'A longer token', 'A rate limit', 'The header WWW-Authenticate'], 0, 'The third question.', 'The token is fine and says truthfully that this is user 7. Only a comparison with the owner of the row can refuse. Longer ids or limits make it slower, not impossible.'),
    quiz('m', 'Your server stands behind one load balancer and <code>trust proxy</code> is not set. What happens to the login limit?', ['All visitors share one budget', 'Every visitor gets a double budget', 'The limiter is switched off', 'Nothing, addresses are always right'], 0, 'Whose line ends at your server?', 'Without the setting Express sees only the balancer, so everybody seems to have the same address. A stranger with wrong passwords then locks out all others.'),
    quiz('h', 'In which order does a clean shutdown go?', ['Not ready, short pause, close the server, finish, close the pool, end', 'Close the pool, close the server, end', 'Close the server, end, close the pool', 'End at once, the platform repeats the requests'], 0, 'The gas is turned off last.', 'Running requests still need the database, so the pool comes after them. Nothing can run after the end of the process, and no platform repeats a request for you by itself.'),
    quiz('h', 'A token is stolen. It has 9 minutes left. The server checks only the signature and the claims. What can the thief do?', ['Use it for 9 minutes', 'Nothing, tokens are bound to a computer', 'Use it for ever', 'Change the role in it to admin'], 0, 'Nobody can call a wristband back.', 'An ordinary token works for whoever holds it, until it expires. Changing a claim breaks the signature. To end it earlier, the server would have to ask a database.'),
    quiz('h', 'Three servers each keep their own counts with a limit of 5. A balancer takes turns. How many tries can one caller make in a minute?', ['15', '5', '3', '8'], 0, 'Each server counts alone.', 'Three times five. With a shared count in Redis it would be 5, whatever the number of servers.'),
    quiz('x', 'After SIGTERM every request got its answer, but the process stays for some more seconds and is then killed. What is the likely reason?', ['Connections kept open by the client after the answer', 'The database is too slow', 'The exit code is wrong', 'SIGTERM arrived twice'], 0, 'The guest who has paid.', 'In Node.js 26.15.1 server.close() closes the idle connections of that moment. One that was busy then becomes idle later and stays open. Closing idle connections again and again cures it.'),
    quiz('x', 'You must replace the secret for tokens without throwing anybody out. What do you do?', ['Accept the old and the new key for the life of a token, and sign only with the new one', 'Replace it at night', 'Sign with both keys in one token', 'Accept tokens without a signature for 15 minutes'], 0, 'Each key has a name.', 'After the longest life of a token no old one is left, and the old key can go. At night people are thrown out as well, only fewer. Tokens without a signature could be written by anybody.'),
])

CALC = [
    calc('e', 'A login allows 5 tries per minute. How many passwords can a script try in one hour from one address?', '300', 'Tries per minute times minutes.', ['<span class="eq">5 × 60 = 300</span>']),
    calc('e', 'A token lives for 15 minutes. What is the difference between <code>exp</code> and <code>iat</code>, which are counted in seconds?', '900', 'Minutes times 60.', ['<span class="eq">15 × 60 = 900</span>']),
    calc('m', 'A PIN has 4 digits, so 10,000 values. With 5 tries per minute, how many hours does it take to try all of them? Round to whole hours.', '33', 'First the minutes, then the hours.', ['<span class="eq"><span class="fr"><i>10000</i><i>5</i></span> = 2000</span> minutes', '<span class="eq"><span class="fr"><i>2000</i><i>60</i></span> ≈ 33</span> hours']),
    calc('m', 'scrypt needs 128 × N × r bytes. How many MB (1 MB is 1,048,576 bytes) does one hash need with N = 65,536 and r = 8?', '64', 'Half of the N in the chapter.', ['<span class="eq">128 × 65536 × 8 = 67108864</span> bytes', '<span class="eq"><span class="fr"><i>67108864</i><i>1048576</i></span> = 64</span> MB']),
    calc('m', 'One password check takes 250 ms on one helper thread, and there are 4 threads. How many logins per second can the process check?', '16', 'One thread first.', ['<span class="eq"><span class="fr"><i>1000</i><i>250</i></span> = 4</span> per second on one thread', '<span class="eq">4 × 4 = 16</span>']),
    calc('h', 'A server answers 200 requests per second, and each takes 150 ms. How many requests are running on average when SIGTERM arrives?', '30', 'Arrivals per second times the time in seconds.', ['<span class="eq">200 × 0.15 = 30</span>']),
    calc('h', 'You deploy 8 times a day, and each deploy without a clean shutdown breaks 30 requests. How many are broken in 30 days?', '7200', 'Per day first.', ['<span class="eq">8 × 30 = 240</span> per day', '<span class="eq">240 × 30 = 7200</span>']),
    calc('x', 'A secret has 32 random bytes. How many characters has it in base64url without filling signs, if each character holds 6 bits?', '43', 'Count the bits, divide, round up.', ['<span class="eq">32 × 8 = 256</span> bits', '<span class="eq"><span class="fr"><i>256</i><i>6</i></span> ≈ 42.7</span>, so 43 characters']),
]

EX = [
    ex('bearer', 'e', 'Read a Bearer header', '<p>Write <code>bearer(header)</code> that returns the token from a header such as <code>"Bearer abc.def.ghi"</code>. Return <code>null</code> when the header is missing, the scheme is not <code>Bearer</code> (any case), or the token is empty.</p>',
       'function bearer(header) {\n  \n}\n',
       [('bearer("Bearer abc.def.ghi")', 'abc.def.ghi'), ('bearer("bearer x.y.z")', 'x.y.z'), ('bearer("Basic dXNlcg==")', None), ('bearer(undefined)', None), ('bearer("Bearer ")', None)],
       'function bearer(header) {\n  const [scheme, token] = String(header ?? "").split(" ");\n  return scheme.toLowerCase() === "bearer" && token ? token : null;\n}',
       hint='Split on one space and compare the scheme in lower case.', why='Every auth middleware starts with this, and edge cases such as an empty token must give 401, not a crash.'),
    ex('window', 'm', 'A fixed window limiter', '<p>Write <code>makeLimiter(limit, windowMs)</code> that returns <code>hit(key, now)</code>. It returns <code>{ ok, remaining }</code>. Each key gets <code>limit</code> hits per window. A window starts at the first hit and lasts <code>windowMs</code>. After it ends, the count starts again.</p>',
       'function makeLimiter(limit, windowMs) {\n  \n}\n',
       [('(() => { const hit = makeLimiter(2, 1000); return [hit("a", 0), hit("a", 10), hit("a", 20)]; })()', [{'ok': True, 'remaining': 1}, {'ok': True, 'remaining': 0}, {'ok': False, 'remaining': 0}]),
        ('(() => { const hit = makeLimiter(1, 1000); hit("a", 0); return [hit("b", 5).ok, hit("a", 1000).ok]; })()', [True, True]),
        ('(() => { const hit = makeLimiter(1, 1000); hit("a", 0); return hit("a", 999).ok; })()', False)],
       'function makeLimiter(limit, windowMs) {\n  const seen = new Map();\n  return function hit(key, now) {\n    let w = seen.get(key);\n    if (!w || now - w.start >= windowMs) { w = { start: now, count: 0 }; seen.set(key, w); }\n    if (w.count >= limit) return { ok: false, remaining: 0 };\n    w.count++;\n    return { ok: true, remaining: limit - w.count };\n  };\n}',
       hint='Keep <code>{ start, count }</code> per key in a Map, and reset when <code>now - start &gt;= windowMs</code>.', why='This is the memory store of express-rate-limit in a few lines, and it shows why each process has its own counts.'),
    ex('redact', 'h', 'Redact a log object', '<p>Write <code>redact(obj, keys)</code> that returns a deep copy of <code>obj</code> where every property whose name is in <code>keys</code>, at any depth, has the value <code>"[hidden]"</code>. Arrays and nested objects are copied too.</p>',
       'function redact(obj, keys) {\n  \n}\n',
       [('redact({ user: { name: "asha", password: "x" } }, ["password"])', {'user': {'name': 'asha', 'password': '[hidden]'}}),
        ('redact({ headers: { authorization: "Bearer t" }, list: [{ token: 1 }] }, ["authorization", "token"])', {'headers': {'authorization': '[hidden]'}, 'list': [{'token': '[hidden]'}]}),
        ('redact({ a: 1 }, [])', {'a': 1})],
       'function redact(obj, keys) {\n  if (Array.isArray(obj)) return obj.map(x => redact(x, keys));\n  if (obj && typeof obj === "object") {\n    return Object.fromEntries(Object.entries(obj).map(([k, v]) => [k, keys.includes(k) ? "[hidden]" : redact(v, keys)]));\n  }\n  return obj;\n}',
       hint='Recurse: arrays map, objects rebuild with <code>Object.fromEntries</code>, everything else is returned as it is.', why='pino redacts by path for speed, but the idea is the same: secrets never reach the log store.'),
    ex('drainplan', 'x', 'Plan a shutdown', '<p>Write <code>shutdownLog(inFlight, graceMs)</code>. <code>inFlight</code> is a list of remaining durations in milliseconds of the requests running when SIGTERM arrives. Return a list of strings: <code>"not ready"</code>, <code>"closed"</code>, then <code>"finished N"</code> for each request that ends within the grace period in order of time (N is the duration), then <code>"pool closed"</code> and <code>"exit 0"</code> if all finished, or <code>"forced exit 1"</code> if any would run past <code>graceMs</code>.</p>',
       'function shutdownLog(inFlight, graceMs) {\n  \n}\n',
       [('shutdownLog([300, 100], 1000)', ['not ready', 'closed', 'finished 100', 'finished 300', 'pool closed', 'exit 0']),
        ('shutdownLog([200, 5000], 1000)', ['not ready', 'closed', 'finished 200', 'forced exit 1']),
        ('shutdownLog([], 1000)', ['not ready', 'closed', 'pool closed', 'exit 0'])],
       'function shutdownLog(inFlight, graceMs) {\n  const log = ["not ready", "closed"];\n  const sorted = [...inFlight].sort((a, b) => a - b);\n  for (const ms of sorted) if (ms <= graceMs) log.push(`finished ${ms}`);\n  if (sorted.some(ms => ms > graceMs)) log.push("forced exit 1");\n  else log.push("pool closed", "exit 0");\n  return log;\n}',
       hint='Sort a copy, push the ones that fit, then decide between the clean and the forced ending.', why='Writing the order down makes the rule clear: the database closes only after the last request that can finish has finished.'),
]

T = {
    'slug': 'js-express-ship', 'title': 'Production Express: JWT with jose, helmet, rate limits, pino, supertest and graceful shutdown', 'short': 'Production Express', 'emoji': '🛫',
    'module': MODULE, 'minutes': 75, 'css': ['spring.css'], 'widgets': ['nodeviz.js'], 'added': '2026-12-25',
    'lead': 'A program that works on your laptop is not ready for strangers. This chapter adds what is missing, one habit at a time: passwords stored as slow hashes, signed tokens that live for minutes, guards that also ask whose record it is, careful headers, limits against guessing, logs that a machine can search, tests of the whole app, and a clean ending when the server is told to stop. Every output is real, also the SIGTERM in the middle of a database query.',
    'desc': 'Production Express: JWT sign and verify with jose, algorithm, issuer and audience checks, expired, tampered and alg none tokens, 401 against 403, helmet security headers, express-rate-limit with draft-8 RateLimit headers and Retry-After, trust proxy, pino and pino-http with request ids and redaction, supertest with node:test, password hashing with scrypt, owner checks against broken object level authorization, AsyncLocalStorage, key rotation, a shared limit in Redis, graceful shutdown with server.close and pool.end, CVE-2022-23540 and CVE-2022-23539.',
    'summary': 'jose tokens with five forged or broken tokens rejected for real, role checks with 401 and 403, the exact headers helmet adds, a login limiter answering 429 with Retry-After, pino JSON logs with request ids and redaction, a supertest suite, a real SIGTERM drained during a database query, scrypt password hashes, owner checks, a shared limit in Redis, key rotation and the 2022 jsonwebtoken advisories.',
    'keywords': ['production', 'JWT', 'jose', 'jwtVerify', 'helmet', 'rate limit', 'express-rate-limit', '429', 'pino', 'pino-http', 'request id', 'supertest', 'graceful shutdown', 'SIGTERM', 'CVE-2022-23540'],
    'qa_intro': 'Most of this chapter is a security and reliability test plan: forged and expired tokens, missing roles, missing headers, brute force limits, log redaction and zero failed requests during a deploy.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
