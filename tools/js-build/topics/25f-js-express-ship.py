# Chapter: production Express. JWT access tokens with jose (claims, algorithm allowlist, expiry, tampering), helmet
# security headers, express-rate-limit with standard RateLimit headers and Retry-After, structured logs with pino and
# pino-http (request ids, redaction), in-process API tests with supertest and node:test, graceful shutdown that drains
# requests on SIGTERM, a production checklist, and the 2022 jsonwebtoken advisories. Every run below is real.
from kit import part, run, show, say, quiz, calc, ex, panel, srv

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

    'helmet': srv({'package.json': PKG, 'server.mjs': r'''
import express from "express";
import helmet from "helmet";

const plain = express();
plain.get("/", (req, res) => res.send("hi"));

const safe = express();
safe.use(helmet());                                   // a set of security headers with safe defaults
safe.get("/", (req, res) => res.send("hi"));

const port = Number(process.env.PORT ?? 3000);
plain.listen(port + 100);
safe.listen(port);
''', 'client.mjs': r'''
const skip = new Set(["date", "connection", "keep-alive", "content-length", "etag", "content-type"]);
for (const [name, port] of [["plain Express", Number(process.env.PORT) + 100], ["with helmet()", Number(process.env.PORT)]]) {
  const res = await fetch(`http://localhost:${port}/`);
  console.log(`--- ${name}`);
  for (const [k, v] of res.headers) if (!skip.has(k)) console.log(`${k}: ${v}`);
}
'''}, 'The headers helmet adds, next to plain Express', start='node server.mjs', client='node client.mjs'),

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
  if (stopping) return;
  stopping = true;
  ready = false;                                   // 1. tell the load balancer to stop sending new traffic
  log(`${signal} received: no new connections, finishing the requests in flight`);
  const force = setTimeout(() => { log("grace period over, forcing exit"); process.exit(1); }, 10_000);
  force.unref();
  server.close(async () => {                       // 2. stop accepting, wait for requests in flight
    log("all requests finished");
    await pool.end();                              // 3. close the database pool last
    log("database pool closed, exiting with code 0");
    process.exit(0);
  });
  server.closeIdleConnections();                   // idle keep-alive sockets would hold the server open
}
process.on("SIGTERM", () => shutdown("SIGTERM"));
process.on("SIGINT", () => shutdown("SIGINT"));
''', 'client.mjs': r'''
const pause = ms => new Promise(r => setTimeout(r, ms));

const report = fetch(process.env.BASE + "/report").then(async r => console.log("report request:", r.status, await r.text()));
await pause(200);
process.kill(Number(process.env.SERVER_PID), "SIGTERM");       // what Kubernetes or systemd sends when it stops a pod
console.log("SIGTERM sent while the report is running");
await pause(100);
try { await fetch(process.env.BASE + "/readyz"); }
catch (e) { console.log("a new request:", e.cause.code); }
await report;
'''}, 'Graceful shutdown: SIGTERM in the middle of a slow request', start='node server.mjs', client='node client.mjs', db=True, log=True, scode=0),
}

LANES = {
    'jwt': {'t': 'What jwtVerify checks, in order',
            'code': 'const { payload } = await jwtVerify(token, secret, {\n  algorithms: ["HS256"],\n  issuer: "https://auth.shop.test",\n  audience: "orders-api",\n  clockTolerance: 5,\n});',
            'lanes': ['Token part', 'Check', 'Result'], 'tone': [1, 2, 4],
            'steps': [
                {'l': 1, 'v': [['header.payload.signature'], ['split into 3 parts'], ['ok']], 'm': 'A JWT is three base64url parts joined by dots. Anyone can decode the first two.'},
                {'l': 2, 'v': [['header: alg HS256'], ['alg in the allowlist'], ['ok, none is refused']], 'm': 'The algorithm in the header must be one you allowed. A token that says alg none is refused here.'},
                {'l': 1, 'v': [['signature'], ['HMAC of header and payload with the secret'], ['ok, nothing changed']], 'm': 'The signature is recomputed with your secret. One changed character in the payload gives a different signature.'},
                {'l': [3, 4], 'v': [['iss, aud'], ['issuer and audience match'], ['ok, meant for this API']], 'm': 'The issuer and audience must match, so a token made for another API cannot be replayed here.'},
                {'l': 5, 'v': [['exp, nbf'], ['now is before exp, with 5 s tolerance'], ['ok, still valid']], 'm': 'The expiry time is checked against the clock, with a little tolerance for clock drift between servers.'},
                {'l': 6, 'v': [['payload'], ['all checks passed'], ['req.user = payload']], 'm': 'Only after every check passes are the claims trusted. Decoding alone proves nothing.'}]},
}

PARTS = [
    part('prod', '🛫', 'From your laptop to production', '''
<p>An airport has a passport desk, a security scanner, staff who control the queues, cameras that record everything, and a careful routine at closing time so nobody is left on the runway. A production web server needs the same five things.</p>
<div class="tw"><table class="jt"><tr><th>Airport</th><th>Server</th><th>Tool in this chapter</th></tr>
<tr><td>Passport desk</td><td>Who is calling, and what may they do</td><td>JWT access tokens with <b>jose</b></td></tr>
<tr><td>Security scanner</td><td>Safe response headers for browsers</td><td><b>helmet</b></td></tr>
<tr><td>Queue control</td><td>Stop one client from using up the server</td><td><b>express-rate-limit</b></td></tr>
<tr><td>Cameras</td><td>Structured logs with a request id</td><td><b>pino</b> and <b>pino-http</b></td></tr>
<tr><td>Closing routine</td><td>Finish requests in flight, then stop</td><td>graceful shutdown on <code>SIGTERM</code></td></tr></table></div>
<p>The app comes from {{ch:js-express}} and {{ch:js-express-data}}. Every example below ran for real, including a real <code>SIGTERM</code> sent to a server in the middle of a slow database query.</p>
''', kw=['production', 'hardening', 'security', 'JWT', 'helmet', 'rate limit', 'logging', 'graceful shutdown']),

    'setup' and part('setup', '💻', 'Set up the production packages', '''
<p>Five runtime packages and one test package. They are plain JavaScript, so the commands are the same on Windows, macOS and Linux.</p>
[[setup]]
''', kw=['npm install jose', 'helmet', 'express-rate-limit', 'pino', 'supertest', 'JWT_SECRET', 'pino-pretty']),

    part('jwt', '🎫', 'Access tokens with jose', '''
<p>A <b>JWT</b> (JSON Web Token) is like a festival wristband: it says who you are and what you may enter, and it is hard to fake because it carries a signature. The login route checks the password once and hands out a short lived token. Every later request shows the token, and the server checks the signature instead of looking the user up again.</p>
<p><b>jose</b> is a small, dependency free library for JWTs that runs on Node.js, Deno, Bun and in browsers. The OAuth and OpenID Connect side of tokens is taught in the Zero Trust subject: <a href="../zero-trust/zt-jwt.html">JWTs</a> and <a href="../zero-trust/zt-oauth.html">OAuth</a>. Here we focus on using them correctly in an Express API.</p>
[[jwt]]
<div class="viz" data-viz="lanes" data-k="jwt"></div>
<ul><li><b>Decoding is not verifying.</b> The payload is only base64url, so never put secrets in it, and never trust it before <code>jwtVerify</code> succeeds.</li>
<li><b>Pin the algorithm.</b> <code>algorithms: ["HS256"]</code> means a token cannot choose a weaker check, and <code>alg: none</code> is refused.</li>
<li><b>Check issuer and audience,</b> so a token made for another service is useless here.</li>
<li><b>Keep tokens short lived</b> (minutes) and use a refresh flow, because a stolen JWT works until it expires.</li></ul>
[[guard]]
<p><b>401</b> means "I do not know who you are" and comes with a <code>WWW-Authenticate</code> header. <b>403</b> means "I know who you are, and you may not do this". Mixing them up confuses clients and hides security bugs.</p>
''', qa=True, qa_why='Token tests are some of the most important security tests: missing, malformed, expired, tampered, wrong audience and alg none must all fail, and roles must be enforced.',
        kw=['JWT', 'jose', 'SignJWT', 'jwtVerify', 'access token', 'claims', 'iss', 'aud', 'exp', 'alg none', 'algorithm allowlist', 'Bearer token', '401 vs 403', 'WWW-Authenticate']),

    part('helmet', '⛑️', 'Security headers with helmet', '''
<p>Browsers obey a set of response headers that switch on extra protection: do not guess content types, only load scripts from here, never show this page inside a frame on another site, always use HTTPS. <b>helmet</b> sets sensible values for all of them with one line, and removes <code>X-Powered-By</code>, which tells attackers you run Express.</p>
[[helmet]]
<p>For a pure JSON API most of these headers cost nothing and protect the odd HTML error page. For an app that serves HTML, tune the <code>Content-Security-Policy</code> to the scripts and styles you really load. <code>Strict-Transport-Security</code> only takes effect over HTTPS, so test it behind your real load balancer. CORS is a different topic, covered in {{ch:js-http-node}}.</p>
''', qa=True, qa_why='Security scanners such as OWASP ZAP report missing headers first. Checking them in a test keeps a refactor from silently removing helmet.',
        kw=['helmet', 'security headers', 'Content-Security-Policy', 'Strict-Transport-Security', 'HSTS', 'X-Content-Type-Options', 'X-Frame-Options', 'X-Powered-By', 'Cross-Origin-Opener-Policy']),

    part('ratelimit', '🚦', 'Rate limiting with express-rate-limit', '''
<p>A login form without a limit lets a script try thousands of passwords a minute. A rate limiter counts requests per client in a time window and answers <b>429 Too Many Requests</b> when the budget is spent, with <code>Retry-After</code> saying how many seconds to wait.</p>
[[limit]]
<p>The <code>RateLimit</code> header follows the IETF draft format (<code>standardHeaders: "draft-8"</code>), so well behaved clients can slow down before they hit the wall. The client is identified by IP address, which is why <code>app.set("trust proxy", 1)</code> matters: behind a load balancer every request seems to come from the balancer, and without the setting all users share one budget. Set it to the exact number of proxies you have, because trusting more lets a caller fake <code>X-Forwarded-For</code> and pick a fresh budget.</p>
<div class="note">The default store keeps counts in the memory of one process. With several servers, each has its own counts, so a client gets several times the budget. Use a shared store such as Redis in production. The algorithms behind limiters (token bucket, sliding window) are taught in the System Design subject.</div>
''', qa=True, qa_why='Testers check that limits exist on login, signup and password reset, that 429 carries Retry-After, and that one client cannot reset its budget with a forged header.',
        kw=['rate limit', 'express-rate-limit', '429 Too Many Requests', 'Retry-After', 'RateLimit header', 'trust proxy', 'X-Forwarded-For', 'brute force', 'login throttling']),

    part('logging', '📝', 'Structured logs with pino', '''
<p><code>console.log("user logged in")</code> is fine on a laptop. In production, thousands of lines a second from many servers end up in one log system, and you need to search them: every error for request <code>req-abc</code>, every 500 in the last hour. <b>pino</b> writes one JSON object per line, fast, and <b>pino-http</b> adds one line per request with its status and response time.</p>
[[logs]]
<p>Read the log closely. The request id from the <code>x-request-id</code> header is on every line of that request, including the one written inside the handler with <code>req.log</code>. The authorization header and the password are replaced by <code>[hidden]</code>, because logs are read by many people and kept for a long time. A 404 is logged as <code>warn</code> and the crash as <code>error</code> with its stack, so alerts can watch only the levels that matter.</p>
<ul><li>Log to stdout and let the platform collect it. Do not write log files from the app.</li>
<li>Use <code>pino-pretty</code> on your laptop only. In production keep the raw JSON.</li>
<li>Pass the same request id to the services you call, so one id follows the request everywhere.</li></ul>
''', qa=True, qa_why='When a test fails in a shared environment, the request id in the response lets you find every server log line for that exact request.',
        kw=['pino', 'pino-http', 'structured logging', 'JSON logs', 'request id', 'x-request-id', 'redact', 'log levels', 'child logger', 'pino-pretty']),

    part('testing', '🧪', 'Testing the API with supertest', '''
<p><b>supertest</b> takes the app object, starts it on a free port for each request, sends the request and lets you assert the status, the headers and the body in one chain. Because the app is built by <code>createApp()</code> and not started by the test, every test can make a fresh app with its own settings, such as a tiny login limit.</p>
[[supertest]]
<p>These tests talk real HTTP to the real middleware, so they catch the bugs that unit tests of single functions miss: a route registered before the auth check, a missing helmet, a limiter that never triggers. The API testing chapter ({{ch:js-api-testing}}) goes deeper into contract tests and mocking outside services.</p>
''', qa=['supertest', 'node:test'], qa_why='This is the standard way to test a Node.js API in CI: no deployed server, real HTTP, fast enough to run on every commit.',
        kw=['supertest', 'node:test', 'API testing', 'integration test', 'createApp', 'expect status', 'auth test', 'rate limit test']),

    part('shutdown', '🛑', 'Graceful shutdown: finish what you started', '''
<p>Servers are stopped all the time: every deploy, every scale down, every machine restart. The platform sends <b>SIGTERM</b> and waits for a grace period before it sends <b>SIGKILL</b>, which cannot be caught. On Kubernetes that grace period is <a href="https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination" target="_blank" rel="noopener">30 seconds by default</a>. A server that simply dies on SIGTERM cuts off every request in flight, so users see errors on every deploy.</p>
<div class="viz" data-viz="jsdrain"></div>
<p>A graceful shutdown has three steps in a fixed order. Mark the instance as not ready, so the load balancer stops sending new traffic. Call <code>server.close()</code>, which stops accepting new connections and waits for the requests in flight. Then close the database pool and exit with code 0. A timer forces the exit if something hangs, well before the platform's SIGKILL.</p>
[[drain]]
<p>The report request was in the middle of a database query when SIGTERM arrived. It finished with 200, a new request was refused, and only then did the pool close. In Kubernetes there is one more detail: the pod is removed from the load balancer at about the same time as SIGTERM arrives, so many teams keep serving for a few seconds (a <code>preStop</code> sleep) before calling <code>server.close()</code>.</p>
''', qa=True, qa_why='Deploys under load are where shutdown bugs show up. A load test that keeps running through a rolling deploy should see zero failed requests.',
        kw=['graceful shutdown', 'SIGTERM', 'SIGKILL', 'server.close', 'closeIdleConnections', 'readiness probe', 'pool.end', 'Kubernetes termination', 'terminationGracePeriodSeconds', 'preStop', 'zero downtime deploy']),

    part('checklist', '✅', 'The production checklist', '''
<div class="tw"><table class="jt"><tr><th>Item</th><th>Why</th></tr>
<tr><td><code>NODE_ENV=production</code></td><td>Express caches view templates and hides error details only in production mode</td></tr>
<tr><td>Body size limits and timeouts</td><td><code>express.json({ limit })</code>, plus <code>server.requestTimeout</code> and <code>server.headersTimeout</code> against slow clients</td></tr>
<tr><td><code>trust proxy</code> set exactly</td><td>correct client IPs for logs and rate limits, no forged <code>X-Forwarded-For</code></td></tr>
<tr><td>Liveness and readiness endpoints</td><td>liveness: the process works. Readiness: it can serve now (database reachable, not shutting down)</td></tr>
<tr><td>Crash on unexpected errors</td><td>on <code>uncaughtException</code>, log and exit, and let the platform restart a clean process</td></tr>
<tr><td>Secrets from the environment</td><td>JWT secret and database URL never in git, rotated without a code change</td></tr>
<tr><td><code>npm ci</code> and <code>npm audit</code></td><td>exact versions from the lock file, and known vulnerable packages flagged in CI</td></tr>
<tr><td>Run several instances</td><td>one Node.js process uses one CPU core for JavaScript, so scale out with more processes or containers</td></tr></table></div>
''', kw=['production checklist', 'NODE_ENV', 'requestTimeout', 'headersTimeout', 'liveness', 'readiness', 'uncaughtException', 'secrets', 'npm audit', 'scaling Node.js']),

    part('incidents', '📰', 'Real incidents: tokens that verified when they should not', '''
<div class="tw"><table class="jt"><tr><th>When</th><th>What happened</th><th>The lesson</th></tr>
<tr><td>22 December 2022</td><td><a href="https://github.com/auth0/node-jsonwebtoken/security/advisories/GHSA-qwph-4952-7xr6" target="_blank" rel="noopener">CVE-2022-23540</a>: in jsonwebtoken 8.5.1 and older, calling <code>jwt.verify()</code> with no algorithm list and a falsy secret could fall back to the <code>none</code> algorithm, so an unsigned token passed. Version 9.0.0 removed that default.</td><td>Always pass an explicit algorithm list, as <code>algorithms: ["HS256"]</code> does above, and fail loudly when the secret is missing.</td></tr>
<tr><td>22 December 2022</td><td><a href="https://github.com/auth0/node-jsonwebtoken/security/advisories/GHSA-8cf7-32gw-wr33" target="_blank" rel="noopener">CVE-2022-23539</a>: the same library could be configured so that legacy, insecure key types were used, such as a DSA key with RS256.</td><td>Let the library check that the key type matches the algorithm, and keep it updated.</td></tr></table></div>
<p>Both bugs share one root cause: the token or the configuration was allowed to decide how the token is checked. jose refuses <code>none</code> unless you ask for unsecured tokens by name, and the server above pins the algorithm, the issuer and the audience.</p>
''', qa=True, qa_why='Sending an unsigned token with alg none, and a token signed for another audience, are standard checks in any API security test plan.',
        kw=['CVE-2022-23540', 'CVE-2022-23539', 'jsonwebtoken', 'alg none', 'signature bypass', 'security advisory', 'algorithm confusion']),

    part('lab', '🧪', 'Hands on lab: ship the notes API', '''
<ol><li>Add <code>POST /login</code> that returns a jose token with a 15 minute expiry, and protect every <code>/api/notes</code> route with <code>requireAuth()</code>. Only the role <code>admin</code> may delete.</li>
<li>Add <code>helmet()</code> and a login limiter of 5 attempts per minute with <code>standardHeaders: "draft-8"</code>.</li>
<li>Replace every <code>console.log</code> with pino and pino-http, redact the authorization header, and return <code>x-request-id</code>.</li>
<li>Add <code>/livez</code> and <code>/readyz</code>. Readiness runs <code>select 1</code> on the pool and returns 503 while shutting down.</li>
<li>Add the graceful shutdown from this chapter and prove it: start a slow request, send <code>kill -TERM</code> to the server, and check that the request still gets 200.</li>
<li>Write supertest tests for 401, 403, 429 and the helmet headers, and run them with <code>node --test</code>.</li></ol>
<p>On Windows, <code>Ctrl+C</code> in the terminal sends <code>SIGINT</code>, which the same shutdown function handles. Stretch goal: add a refresh token stored in an <code>HttpOnly</code> cookie and rotate it on every use.</p>
''', qa=True, qa_why='The lab produces the test suite most API teams run in CI: auth, limits, headers and a shutdown check.',
        kw=['lab', 'JWT login', 'helmet', 'rate limit', 'pino', 'readyz', 'graceful shutdown', 'supertest', 'refresh token']),
]

INFO = {'title': 'The airport of a web server', 'panels': [
    panel([['e', '🎫'], ['t', 'jwtVerify(token, key)', {'b': 1, 'size': 11}]], 'Passport', 'Verify, never just decode.', 'Pin alg, iss and aud.'),
    panel([['e', '⛑️'], ['t', 'app.use(helmet())', {'b': 1, 'size': 11}]], 'Scanner', 'Safe headers by default.', 'No X-Powered-By.'),
    panel([['e', '🚦'], ['t', '429 Retry-After: 60', {'b': 1, 'size': 11}]], 'Queue', 'Limit logins per client.', 'Trust the right proxy.'),
    panel([['e', '🛑'], ['t', 'server.close()', {'b': 1, 'size': 11}]], 'Closing time', 'Drain, then close the pool.', 'Exit 0 before SIGKILL.')],
    'remember': 'Verify JWTs with a pinned algorithm, issuer and audience, add helmet and a login limiter, log JSON with a request id and redaction, test over HTTP with supertest, and drain requests on SIGTERM before closing the pool.'}

REAL = [
    ['🎫', 'jsonwebtoken, December 2022', 'The <a href="https://github.com/auth0/node-jsonwebtoken/security/advisories/GHSA-qwph-4952-7xr6" target="_blank" rel="noopener">CVE-2022-23540</a> advisory is why every verify call should name its algorithms.'],
    ['🚀', 'A team deploying ten times a day', 'Saw a burst of 502 errors on every deploy until the server handled SIGTERM, failed readiness first and drained requests.'],
    ['🔎', 'An on call engineer', 'Found the one failing payment among millions of log lines by searching the request id the customer saw in the error body.'],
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
    say('jwt', 'JWT', 'A JWT is a signed wristband. Verify it with a pinned algorithm, issuer and audience, and answer 401 without a valid token and 403 without the role.',
        'JWT एक signed wristband है। उसे तय algorithm, issuer और audience से verify करें, valid token के बिना 401 और role के बिना 403 दें।',
        'JWT signed wristband. Algorithm, issuer, audience ಪರಿಶೀಲಿಸಿ.',
        'JWT signed wristband। Algorithm, issuer, audience ଯାଞ୍ଚ କରନ୍ତୁ।',
        'رمز JWT سوار موقّع، فتحقق منه بخوارزمية ومُصدر وجمهور محددين، وأجب بـ 401 دون رمز صالح و403 دون الدور.',
        'Ein JWT ist ein signiertes Armband. Prüfe es mit festem Algorithmus, Aussteller und Zielgruppe, 401 ohne gültiges Token, 403 ohne Rolle.'),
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
    say('checklist', 'Checklist', 'Production mode, limits and timeouts, exact trust proxy, health endpoints, crash and restart, secrets from the environment and several instances.',
        'Production mode, limits और timeouts, सही trust proxy, health endpoints, crash और restart, environment से secrets और कई instances।',
        'Production checklist ನೆನಪಿಡಿ.',
        'Production checklist ମନେ ରଖନ୍ତୁ।',
        'وضع الإنتاج والحدود والمهل وtrust proxy الدقيق ونقاط الصحة والانهيار ثم إعادة التشغيل والأسرار من البيئة وعدة نسخ.',
        'Produktionsmodus, Limits und Timeouts, genaues trust proxy, Health-Endpunkte, Absturz und Neustart, Geheimnisse aus der Umgebung, mehrere Instanzen.'),
    say('incidents', 'Incidents', 'Two jsonwebtoken advisories from December 2022 show why the server, not the token, must decide how a token is checked.',
        'दिसंबर 2022 की दो jsonwebtoken advisories दिखाती हैं कि token कैसे जांचा जाए यह server तय करे, token नहीं।',
        'ಡಿಸೆಂಬರ್ 2022 ರ ಎರಡು advisories.',
        'ଡିସେମ୍ବର 2022 ର ଦୁଇଟି advisories।',
        'تُظهر نشرتان من ديسمبر 2022 لمكتبة jsonwebtoken لماذا يجب أن يقرر الخادم لا الرمز طريقة الفحص.',
        'Zwei jsonwebtoken Hinweise vom Dezember 2022 zeigen, warum der Server und nicht das Token über die Prüfung entscheidet.'),
    say('lab', 'Lab', 'Ship the notes API with login tokens, helmet, a login limiter, pino logs, health endpoints, graceful shutdown and supertest tests.',
        'Notes API को login tokens, helmet, login limiter, pino logs, health endpoints, graceful shutdown और supertest tests के साथ ship करें।',
        'Notes API ಅನ್ನು ship ಮಾಡಿ.',
        'Notes API କୁ ship କରନ୍ତୁ।',
        'اشحن واجهة الملاحظات مع رموز الدخول وhelmet ومحدد الدخول وسجلات pino ونقاط الصحة والإيقاف اللطيف واختبارات supertest.',
        'Liefere die Notiz-API mit Login-Tokens, helmet, Login-Limiter, pino-Logs, Health-Endpunkten, sauberem Herunterfahren und supertest-Tests aus.'),
    say('practice', 'Hands-on', 'Practise reading a bearer header, a fixed window limiter, a log redactor and a shutdown planner.',
        'Bearer header पढ़ना, fixed window limiter, log redactor और shutdown planner का अभ्यास करें।',
        'Bearer, limiter, redactor, shutdown ಅಭ್ಯಾಸ.',
        'Bearer, limiter, redactor, shutdown ଅଭ୍ୟାସ।',
        'تدرّب على قراءة ترويسة Bearer ومحدد نافذة ثابتة ومخفي سجلات ومخطط إيقاف.',
        'Übe das Lesen eines Bearer-Headers, einen Fixed-Window-Limiter, einen Log-Redaktor und einen Shutdown-Planer.'),
]

QUIZ = [
    quiz('e', 'What does <code>helmet()</code> add?', ['Security headers for the browser', 'Login with passwords', 'Rate limiting', 'JSON parsing'], 0, 'Headers.', 'It also removes X-Powered-By.'),
    quiz('e', 'Which status means "too many requests"?', ['429', '403', '503', '418'], 0, 'Four hundred and twenty nine.', 'It should come with Retry-After.'),
    quiz('e', 'Which signal does a platform send first when it stops a server?', ['SIGTERM', 'SIGKILL', 'SIGHUP', 'SIGSTOP'], 0, 'It can be caught.', 'SIGKILL follows after the grace period and cannot be caught.'),
    quiz('m', 'What does <code>decodeJwt(token)</code> prove?', ['Nothing about who made it, it only reads the payload', 'That the signature is valid', 'That the token is not expired', 'That the issuer is right'], 0, 'Decoding is not verifying.', 'Only jwtVerify checks the signature and the claims.'),
    quiz('m', 'A valid customer token calls a route that needs the admin role. Which status?', ['403', '401', '404', '429'], 0, 'Known user, not allowed.', '401 is for a missing or bad token.'),
    quiz('m', 'Why set <code>algorithms: ["HS256"]</code> in jwtVerify?', ['So the token cannot choose a weaker or no algorithm', 'To make tokens shorter', 'Because HS256 is the only algorithm', 'To skip the expiry check'], 0, 'The server decides.', 'This is the lesson of CVE-2022-23540.'),
    quiz('m', 'Behind one load balancer, what happens to IP rate limits without <code>trust proxy</code>?', ['All users share the balancer\'s budget', 'Each user gets two budgets', 'Nothing changes', 'Requests are refused'], 0, 'Whose IP is it.', 'Every request seems to come from the balancer.'),
    quiz('m', 'Why does pino write JSON instead of plain text?', ['So log tools can search and filter fields such as the request id', 'JSON is shorter', 'Browsers need JSON', 'To hide the logs'], 0, 'Structured.', 'One object per line, one field per fact.'),
    quiz('h', 'What does <code>server.close()</code> do?', ['Stops accepting new connections and calls back when the open ones finish', 'Kills every request at once', 'Restarts the server', 'Closes the database pool'], 0, 'Drain.', 'Close the pool yourself, after it calls back.'),
    quiz('h', 'In which order should a graceful shutdown run?', ['Fail readiness, close the server, wait, close the pool, exit', 'Close the pool, then the server', 'Exit at once', 'Close the server, exit, then close the pool'], 0, 'Database last.', 'Requests in flight still need the pool.'),
    quiz('h', 'Why should an app with several servers not use the default memory store for rate limits?', ['Each process counts alone, so a client gets the budget several times', 'It is too slow', 'It leaks passwords', 'It only works with HTTPS'], 0, 'Shared counts.', 'Use a shared store such as Redis.'),
    quiz('x', 'A token is tampered with: the payload says role superadmin, the signature is the old one. What does jose report?', ['A signature verification failure', 'An expired token', 'Nothing, it is accepted', 'A wrong audience'], 0, 'Look at the real output.', 'ERR_JWS_SIGNATURE_VERIFICATION_FAILED.'),
    quiz('x', 'Kubernetes gives 30 seconds by default. Your slowest request can take 25 s and shutdown work takes 3 s. Is the default enough?', ['Yes, just: 28 s of 30', 'No', 'Only with SIGKILL', 'It does not matter'], 0, 'Add them up.', 'Leave margin: raise terminationGracePeriodSeconds or shorten the slow request.'),
]

CALC = [
    calc('e', 'A login limiter allows 5 attempts per minute. How many wrong passwords can a script try in one hour from one IP?', '300', 'Per minute times minutes.', ['<span class="eq">5 × 60 = 300</span>']),
    calc('e', 'A token expires 15 minutes after it is issued. How many seconds is that?', '900', 'Minutes times 60.', ['<span class="eq">15 × 60 = 900</span>']),
    calc('m', 'A 4 digit PIN has 10,000 values. With 5 tries per minute, how many hours does trying them all take, to the nearest whole hour?', '33', 'Minutes first, then hours.', ['<span class="eq"><span class="fr"><i>10000</i><i>5</i></span> = 2000 minutes</span>', '<span class="eq"><span class="fr"><i>2000</i><i>60</i></span> ≈ 33 hours</span>']),
    calc('m', 'Three servers each keep their own memory store with a limit of 10 per minute. A load balancer spreads one client evenly. How many requests per minute does the client really get?', '30', 'Each server counts alone.', ['<span class="eq">3 × 10 = 30</span>']),
    calc('h', 'A server serves 200 requests per second, each taking 150 ms. On SIGTERM, about how many requests are in flight to drain?', '30', 'Little\'s law: L = λ × W.', ['<span class="eq">200 × 0.15 = 30</span>']),
    calc('h', 'A service deploys 8 times a day. Without graceful shutdown each deploy fails 30 requests. How many failed requests in a 30 day month?', '7200', 'Per day, then per month.', ['<span class="eq">8 × 30 = 240</span> per day', '<span class="eq">240 × 30 = 7200</span> per month']),
    calc('x', 'An HS256 key should be at least 256 bits. How many characters of base64url does a random 32 byte key take, without padding? (each character holds 6 bits)', '43', '256 bits divided by 6, rounded up.', ['<span class="eq">32 × 8 = 256</span> bits', '<span class="eq"><span class="fr"><i>256</i><i>6</i></span> = 42.7</span>, so 43 characters']),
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
    'module': MODULE, 'minutes': 36, 'added': '2026-12-25',
    'lead': 'An app that works on your laptop is not yet ready for real users. This chapter adds the five things every production Express service needs: JWT access tokens checked properly with jose, security headers with helmet, a rate limiter that answers 429 with Retry-After, structured JSON logs with pino and a request id, and a graceful shutdown that finishes the requests in flight on SIGTERM. Tests run with supertest, and every output is real, including a real SIGTERM in the middle of a slow database query.',
    'desc': 'Production Express: JWT sign and verify with jose, algorithm, issuer and audience checks, expired, tampered and alg none tokens, 401 against 403, helmet security headers, express-rate-limit with draft-8 RateLimit headers and Retry-After, trust proxy, pino and pino-http with request ids and redaction, supertest with node:test, graceful shutdown with server.close and pool.end, a production checklist, CVE-2022-23540 and CVE-2022-23539.',
    'summary': 'jose tokens with five forged or broken tokens rejected for real, role checks with 401 and 403, the exact headers helmet adds, a login limiter answering 429 with Retry-After, pino JSON logs with request ids and redaction, a supertest suite, a real SIGTERM drained during a database query, the production checklist and the 2022 jsonwebtoken advisories.',
    'keywords': ['production', 'JWT', 'jose', 'jwtVerify', 'helmet', 'rate limit', 'express-rate-limit', '429', 'pino', 'pino-http', 'request id', 'supertest', 'graceful shutdown', 'SIGTERM', 'CVE-2022-23540'],
    'qa_intro': 'Most of this chapter is a security and reliability test plan: forged and expired tokens, missing roles, missing headers, brute force limits, log redaction and zero failed requests during a deploy.',
    'parts': PARTS, 'codes': CODES, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
