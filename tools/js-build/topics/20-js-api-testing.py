# Chapter 20: automated API testing in JavaScript: a live server, CRUD flows, schema checks, negative and data driven tests,
# auth, Playwright's request fixture, response times, and a full order flow.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🧪', 'Testing with JavaScript', 'js-testing', 'Unit tests, API tests and browser automation with node:test, Jest, Vitest, Mocha, supertest, Playwright, Selenium and Cypress.')

NT = [(r'duration_ms [\d.]+', 'duration_ms 245.1'), (r' \(\d+(\.\d+)?ms\)', '')]
JEST = [(r'Time:\s+[\d.]+ m?s.*', 'Time:        0.92 s'), (r' \(\d+ ms\)', ''), (r'Ran all test suites.*', 'Ran all test suites.')]
PW = [(r' \(\d+(\.\d+)?m?s\)', ''), (r'\(([\d.]+)m?s\)$', '(1.2s)')]

# A small shop API used by every example on this page.
SHOP_API = '''
import express from "express";
import { randomUUID } from "node:crypto";

export function createShopApi() {
  const app = express();
  app.use(express.json());
  const users = new Map([["asha@shop.example", { id: 1, email: "asha@shop.example", password: "s3cret", role: "customer" }]]);
  const sessions = new Map();
  const products = new Map([
    [1, { id: 1, name: "Gel pen", price: 20, stock: 100 }],
    [2, { id: 2, name: "Coffee mug", price: 199, stock: 3 }],
  ]);
  const orders = new Map();
  let nextProduct = 3, nextOrder = 1001;

  const auth = (req, res, next) => {
    const user = sessions.get(req.get("authorization")?.replace(/^Bearer /, ""));
    if (!user) return res.status(401).json({ error: "Log in first" });
    req.user = user;
    next();
  };

  app.post("/api/login", (req, res) => {
    const user = users.get(req.body?.email);
    if (!user || user.password !== req.body.password) return res.status(401).json({ error: "Invalid credentials" });
    const token = randomUUID();
    sessions.set(token, user);
    res.json({ token, user: { id: user.id, email: user.email } });
  });

  app.get("/api/products", (req, res) => {
    let list = [...products.values()];
    if (req.query.q) list = list.filter(p => p.name.toLowerCase().includes(String(req.query.q).toLowerCase()));
    res.set("Cache-Control", "max-age=60").json({ items: list, total: list.length });
  });
  app.get("/api/products/:id", (req, res) => {
    const p = products.get(Number(req.params.id));
    p ? res.json(p) : res.status(404).json({ error: "Product not found" });
  });
  app.post("/api/products", (req, res) => {
    const { name, price, stock = 0 } = req.body ?? {};
    const problems = [];
    if (typeof name !== "string" || !name.trim()) problems.push("name is required");
    if (typeof price !== "number" || !(price > 0)) problems.push("price must be a positive number");
    if (!Number.isInteger(stock) || stock < 0) problems.push("stock must be a whole number, 0 or more");
    if (problems.length) return res.status(400).json({ error: "Validation failed", problems });
    const p = { id: nextProduct++, name: name.trim(), price, stock };
    products.set(p.id, p);
    res.status(201).location(`/api/products/${p.id}`).json(p);
  });
  app.patch("/api/products/:id", (req, res) => {
    const p = products.get(Number(req.params.id));
    if (!p) return res.status(404).json({ error: "Product not found" });
    if ("price" in req.body && !(req.body.price > 0)) return res.status(400).json({ error: "Validation failed", problems: ["price must be a positive number"] });
    Object.assign(p, req.body, { id: p.id });
    res.json(p);
  });
  app.delete("/api/products/:id", (req, res) => {
    products.delete(Number(req.params.id)) ? res.sendStatus(204) : res.status(404).json({ error: "Product not found" });
  });

  app.post("/api/orders", auth, (req, res) => {
    const lines = req.body?.items ?? [];
    for (const { productId, qty } of lines) {
      const p = products.get(productId);
      if (!p) return res.status(400).json({ error: `Unknown product ${productId}` });
      if (qty > p.stock) return res.status(409).json({ error: `Only ${p.stock} left of ${p.name}` });
    }
    for (const { productId, qty } of lines) products.get(productId).stock -= qty;
    const total = lines.reduce((s, l) => s + products.get(l.productId).price * l.qty, 0);
    const order = { id: nextOrder++, userId: req.user.id, items: lines, total, status: "placed" };
    orders.set(order.id, order);
    res.status(201).json(order);
  });
  app.get("/api/orders/:id", auth, (req, res) => {
    const o = orders.get(Number(req.params.id));
    if (!o) return res.status(404).json({ error: "Order not found" });
    if (o.userId !== req.user.id) return res.status(403).json({ error: "Not your order" });
    res.json(o);
  });
  return app;
}
'''

SERVER = '''
import { createShopApi } from "./shop-api.js";
const port = Number(process.env.PORT ?? 3000);
createShopApi().listen(port, () => console.log(`shop api on ${port}`));
'''

CODES = {
    'live': test({
        'package.json': pkg('api-live', 'module', {'test': 'node --test --test-reporter=spec'}),
        'src/shop-api.js': SHOP_API,
        'test/products.test.js': '''
import { describe, it, before, after } from "node:test";
import assert from "node:assert/strict";
import { createShopApi } from "../src/shop-api.js";

let server, base;
before(async () => {
  server = createShopApi().listen(0);              // port 0: any free port, so parallel runs never clash
  await new Promise(r => server.once("listening", r));
  base = `http://127.0.0.1:${server.address().port}/api`;
});
after(() => server.close());

const json = (method, body) => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

describe("products CRUD", () => {
  let created;

  it("POST creates a product (201, Location, body)", async () => {
    const res = await fetch(`${base}/products`, json("POST", { name: "  Desk lamp ", price: 1299, stock: 5 }));
    assert.equal(res.status, 201);
    created = await res.json();
    assert.equal(res.headers.get("location"), `/api/products/${created.id}`);
    assert.deepEqual(created, { id: created.id, name: "Desk lamp", price: 1299, stock: 5 });
  });

  it("GET returns what was created", async () => {
    const res = await fetch(`${base}/products/${created.id}`);
    assert.equal(res.status, 200);
    assert.match(res.headers.get("content-type"), /application\\/json/);
    assert.equal((await res.json()).name, "Desk lamp");
  });

  it("PATCH changes one field and keeps the rest", async () => {
    const res = await fetch(`${base}/products/${created.id}`, json("PATCH", { price: 999 }));
    assert.deepEqual(await res.json(), { ...created, price: 999 });
  });

  it("search finds it, case insensitive", async () => {
    const body = await (await fetch(`${base}/products?q=LAMP`)).json();
    assert.equal(body.total, 1);
    assert.equal(body.items[0].id, created.id);
  });

  it("DELETE removes it, then GET is 404", async () => {
    assert.equal((await fetch(`${base}/products/${created.id}`, { method: "DELETE" })).status, 204);
    const res = await fetch(`${base}/products/${created.id}`);
    assert.equal(res.status, 404);
    assert.deepEqual(await res.json(), { error: "Product not found" });
  });
});
''',
    }, 'npm test', 'A CRUD flow against a running server', show=['test/products.test.js'], replace=NT),
    'schema': run('''
import Ajv from "ajv";

const productSchema = {
  type: "object",
  required: ["id", "name", "price", "stock"],
  additionalProperties: false,
  properties: {
    id: { type: "integer", minimum: 1 },
    name: { type: "string", minLength: 1, maxLength: 120 },
    price: { type: "number", exclusiveMinimum: 0 },
    stock: { type: "integer", minimum: 0 },
  },
};
const listSchema = {
  type: "object",
  required: ["items", "total"],
  properties: { items: { type: "array", items: productSchema }, total: { type: "integer" } },
};

const ajv = new Ajv({ allErrors: true });
const validateList = ajv.compile(listSchema);

const today = { items: [{ id: 1, name: "Gel pen", price: 20, stock: 100 }], total: 1 };
console.log("today:", validateList(today));

// A backend change: price became a string, stock was renamed, and a field was added
const afterRelease = { items: [{ id: 1, name: "Gel pen", price: "20.00", qty: 100, internalCost: 7 }], total: 1 };
console.log("after release:", validateList(afterRelease));
for (const e of validateList.errors) console.log(" ", e.instancePath || "(root)", e.message, e.params.additionalProperty ?? e.params.missingProperty ?? "");
''', 'Validate a response with JSON Schema', play=False),
    'negative': test({
        'package.json': pkg('api-negative', 'module', {'test': 'vitest run'}),
        'src/shop-api.js': SHOP_API,
        'test/validation.test.js': '''
import { describe, it, expect } from "vitest";
import request from "supertest";
import { createShopApi } from "../src/shop-api.js";

const app = createShopApi();

describe("POST /api/products rejects bad input with 400", () => {
  it.each([
    ["no body", undefined, "name is required"],
    ["empty name", { name: " ", price: 10 }, "name is required"],
    ["price as text", { name: "Pen", price: "10" }, "price must be a positive number"],
    ["zero price", { name: "Pen", price: 0 }, "price must be a positive number"],
    ["negative stock", { name: "Pen", price: 10, stock: -1 }, "stock must be a whole number, 0 or more"],
    ["decimal stock", { name: "Pen", price: 10, stock: 1.5 }, "stock must be a whole number, 0 or more"],
  ])("%s", async (_, body, problem) => {
    const res = await request(app).post("/api/products").send(body);
    expect(res.status).toBe(400);
    expect(res.body.problems).toContain(problem);
  });

  it("lists every problem at once", async () => {
    const res = await request(app).post("/api/products").send({ price: -1, stock: "a" });
    expect(res.body.problems).toHaveLength(3);
  });
});

describe("boundaries and odd input", () => {
  it("accepts the smallest positive price", async () => {
    await request(app).post("/api/products").send({ name: "Sticker", price: 0.01 }).expect(201);
  });

  it("ignores an id sent by the client", async () => {
    const res = await request(app).post("/api/products").send({ id: 1, name: "Clip", price: 2 }).expect(201);
    expect(res.body.id).not.toBe(1);
  });

  it("handles broken JSON with a 400, not a crash", async () => {
    await request(app).post("/api/products").set("Content-Type", "application/json").send("{ name: ").expect(400);
  });

  it("returns 404 JSON for an id that is not a number", async () => {
    await request(app).get("/api/products/abc").expect(404).expect("Content-Type", /json/);
  });
});
''',
    }, 'npx vitest run --reporter=verbose', 'Negative and boundary tests, data driven', show=['test/validation.test.js'],
        replace=[(r'Start at\s+[\d:]+', 'Start at  09:00:00'), (r'Duration\s+[\d.]+m?s.*', 'Duration  540ms'), (r'(✓|×) (.*?) \d+ms', r'\1 \2')]),
    'auth': test({
        'package.json': pkg('api-auth', 'module', {'test': 'NODE_OPTIONS=--experimental-vm-modules jest'}),
        'jest.config.js': 'export default { transform: {} };   // run ES modules as they are, no Babel',
        'src/shop-api.js': SHOP_API,
        'test/orders.test.js': '''
import { describe, test, expect, beforeAll } from "@jest/globals";
import request from "supertest";
import { createShopApi } from "../src/shop-api.js";

const app = createShopApi();
let token;

beforeAll(async () => {
  const res = await request(app).post("/api/login").send({ email: "asha@shop.example", password: "s3cret" }).expect(200);
  token = res.body.token;
});

describe("authentication", () => {
  test("wrong password is 401", () =>
    request(app).post("/api/login").send({ email: "asha@shop.example", password: "nope" }).expect(401));

  test("no token is 401", () => request(app).post("/api/orders").send({ items: [] }).expect(401));

  test("a made up token is 401", () =>
    request(app).post("/api/orders").set("Authorization", "Bearer not-a-real-token").send({ items: [] }).expect(401));
});

describe("orders", () => {
  test("placing an order lowers the stock", async () => {
    const order = await request(app).post("/api/orders").auth(token, { type: "bearer" })
      .send({ items: [{ productId: 2, qty: 2 }] }).expect(201);
    expect(order.body).toMatchObject({ total: 398, status: "placed" });
    const mug = await request(app).get("/api/products/2");
    expect(mug.body.stock).toBe(1);
  });

  test("ordering more than the stock is 409", async () => {
    const res = await request(app).post("/api/orders").auth(token, { type: "bearer" })
      .send({ items: [{ productId: 2, qty: 5 }] }).expect(409);
    expect(res.body.error).toBe("Only 1 left of Coffee mug");
  });
});
''',
    }, 'NODE_OPTIONS=--experimental-vm-modules npx jest --verbose', 'Auth, state changes and conflicts with Jest and supertest',
        show=['jest.config.js', 'test/orders.test.js'], replace=JEST + [(r'\(node:\d+\) ExperimentalWarning.*\n(\(Use .*\n)?', '')]),
    'playwright-api': test({
        'package.json': pkg('pw-api', 'module', {'test': 'playwright test'}),
        'src/shop-api.js': SHOP_API,
        'src/server.js': SERVER,
        'playwright.config.js': '''
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests",
  reporter: "list",
  workers: 1,
  use: { baseURL: "http://127.0.0.1:3917", extraHTTPHeaders: { Accept: "application/json" } },
  webServer: {                                   // Playwright starts the API and waits for it
    command: "node src/server.js",
    url: "http://127.0.0.1:3917/api/products",
    env: { PORT: "3917" },
    reuseExistingServer: !process.env.CI,
  },
});
''',
        'tests/shop.api.spec.js': '''
import { test, expect } from "@playwright/test";

test.describe("shop API", () => {
  let token;

  test.beforeAll(async ({ request }) => {
    const res = await request.post("/api/login", { data: { email: "asha@shop.example", password: "s3cret" } });
    expect(res.ok()).toBeTruthy();
    token = (await res.json()).token;
  });

  test("lists products with a cache header", async ({ request }) => {
    const res = await request.get("/api/products");
    expect(res.status()).toBe(200);
    expect(res.headers()["cache-control"]).toBe("max-age=60");
    const body = await res.json();
    expect(body.total).toBe(body.items.length);
    expect(body.items).toContainEqual(expect.objectContaining({ name: "Gel pen" }));
  });

  test("a customer cannot read another customer's order", async ({ request }) => {
    const res = await request.get("/api/orders/9999", { headers: { Authorization: `Bearer ${token}` } });
    expect(res.status()).toBe(404);
  });

  test("place an order and read it back", async ({ request }) => {
    const headers = { Authorization: `Bearer ${token}` };
    const created = await request.post("/api/orders", { headers, data: { items: [{ productId: 1, qty: 3 }] } });
    expect(created.status()).toBe(201);
    const order = await created.json();
    const again = await request.get(`/api/orders/${order.id}`, { headers });
    await expect(again).toBeOK();
    expect(await again.json()).toEqual(order);
  });
});
''',
    }, 'npx playwright test', 'API tests with Playwright, which starts the server itself', show=['playwright.config.js', 'tests/shop.api.spec.js'], replace=PW),
    'timing': run('''
import { createShopApi } from "./shop-api.mjs";

const server = createShopApi().listen(0);
await new Promise(r => server.once("listening", r));
const url = `http://127.0.0.1:${server.address().port}/api/products?q=pen`;

async function timed() {
  const t = performance.now();
  const res = await fetch(url);
  await res.arrayBuffer();
  return { ms: performance.now() - t, status: res.status };
}

// 200 requests, 20 at a time
const results = [];
for (let batch = 0; batch < 10; batch++) {
  results.push(...await Promise.all(Array.from({ length: 20 }, timed)));
}
const times = results.map(r => r.ms).sort((a, b) => a - b);
const pct = p => times[Math.ceil((p / 100) * times.length) - 1];

console.log("requests:", results.length, "| errors:", results.filter(r => r.status !== 200).length);
console.log("p50 under 50 ms:", pct(50) < 50, "| p95 under 200 ms:", pct(95) < 200);
console.log("slowest is the max:", Math.max(...times) === times.at(-1));
server.close();
''', 'Response times and percentiles', play=False, extra={'shop-api.mjs': SHOP_API}),
    'other-tools': show('''
// Cypress: cy.request in a spec file
it("creates a product", () => {
  cy.request("POST", "/api/products", { name: "Pen", price: 10 }).then(res => {
    expect(res.status).to.eq(201);
    expect(res.body).to.have.property("id");
  });
});

// Postman collections from the command line, for example in CI
// npx newman run shop.postman_collection.json -e staging.postman_environment.json --reporters cli,junit

// k6 load tests are also written in JavaScript
// import http from "k6/http";
// export const options = { vus: 50, duration: "1m", thresholds: { http_req_duration: ["p(95)<300"] } };
// export default () => http.get("https://staging.shop.example/api/products");
''', 'The same ideas in Cypress, Newman and k6', note='Reference'),
    'scenario': test({
        'package.json': pkg('order-flow', 'module', {'test': 'node --test --test-reporter=spec'}),
        'src/shop-api.js': SHOP_API,
        'test/order-flow.test.js': '''
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { createShopApi } from "../src/shop-api.js";

let server, api;
before(async () => {
  server = createShopApi().listen(0);
  await new Promise(r => server.once("listening", r));
  const base = `http://127.0.0.1:${server.address().port}/api`;
  // A tiny client: JSON in, JSON out, the token added when we have one
  let token;
  api = async (method, path, body) => {
    const res = await fetch(base + path, {
      method,
      headers: { "Content-Type": "application/json", ...(token && { Authorization: `Bearer ${token}` }) },
      body: body && JSON.stringify(body),
    });
    const data = res.status === 204 ? null : await res.json();
    if (path === "/login" && res.ok) token = data.token;
    return { status: res.status, data };
  };
});
after(() => server.close());

test("a customer buys the last two mugs", async t => {
  let productId, orderId;

  await t.test("admin adds stock: a new mug with 2 left", async () => {
    const r = await api("POST", "/products", { name: "Blue mug", price: 249, stock: 2 });
    assert.equal(r.status, 201);
    productId = r.data.id;
  });

  await t.test("customer logs in", async () => {
    assert.equal((await api("POST", "/login", { email: "asha@shop.example", password: "s3cret" })).status, 200);
  });

  await t.test("orders both mugs", async () => {
    const r = await api("POST", "/orders", { items: [{ productId, qty: 2 }] });
    assert.equal(r.status, 201);
    assert.equal(r.data.total, 498);
    orderId = r.data.id;
  });

  await t.test("stock is now 0", async () => {
    assert.equal((await api("GET", `/products/${productId}`)).data.stock, 0);
  });

  await t.test("a second order for the same mug is refused with 409", async () => {
    const r = await api("POST", "/orders", { items: [{ productId, qty: 1 }] });
    assert.equal(r.status, 409);
    assert.equal(r.data.error, "Only 0 left of Blue mug");
  });

  await t.test("the order can be read back", async () => {
    const r = await api("GET", `/orders/${orderId}`);
    assert.deepEqual([r.status, r.data.status, r.data.items], [200, "placed", [{ productId, qty: 2 }]]);
  });

  await t.test("clean up the test product", async () => {
    assert.equal((await api("DELETE", `/products/${productId}`)).status, 204);
  });
});
''',
    }, 'npm test', 'An end to end API flow with steps', show=['test/order-flow.test.js'], replace=NT),
}

DG = {
    'api-check': {'t': 'One API test, from request to the last check', 'w': 940, 'h': 250, 'n': [['test', 20, 95, 130, 56, 'test', {'c': 2, 'sh': 'screen'}], ['req', 190, 95, 150, 56, 'POST /orders', {'c': 0, 'sub': 'headers, token, JSON body'}], ['api', 380, 95, 140, 56, 'API server', {'c': 4, 'sub': 'routes, rules, auth'}], ['db', 380, 185, 140, 50, 'database', {'c': 3, 'sh': 'db'}], ['res', 560, 95, 150, 56, 'response', {'c': 1, 'sub': 'status, headers, body'}], ['chk', 750, 60, 170, 70, 'checks', {'c': 5, 'sh': 'note', 'sub': 'status, type, schema, values'}], ['side', 750, 175, 170, 56, 'GET /orders/7 again', {'c': 1, 'sub': 'side effect check'}]], 'e': [['test', 'req'], ['req', 'api'], ['api', 'db', {'t': 'insert'}], ['api', 'res'], ['res', 'chk'], ['chk', 'side', {'t': 'then'}], ['side', 'db', {'t': 'read', 'd': 1, 'fs': 'b', 'ts': 'b', 'via': [[835, 245], [450, 245]]}]], 'st': [[['test', 'req', 'test>req'], 'Arrange: the test builds the request with a token and a JSON body.'], [['api', 'req>api'], 'Act: the request goes to the running API, which checks the token and validates the body.'], [['db', 'api>db'], 'The API saves the order in the database.'], [['res', 'api>res'], 'The response comes back.'], [['chk', 'res>chk'], 'Assert, in order: the status code, the headers, the shape of the body (schema) and the important values.'], [['side', 'chk>side', 'side>db'], 'Finally check the side effect: read the order again, so you know it was really saved and not just echoed back.']]},
}

PARTS = [
    part('what', '🗺️', 'What an API test checks', '''
<h3>Ordering at the counter without seeing the kitchen</h3>
<p>An inspector tests restaurants for a guide. He does not go into the kitchen, and he does not look into the pots. He sits down, orders, and pays attention. Does what was ordered arrive. Is the bill right. What happens if he orders something that is not on the menu. What if he orders the last piece of cake and somebody at the next table orders it too.</p>
<p>An <b>API test</b> is this inspector. It sends real requests to a running service, just as an app or a web page would do, and judges by the answers. It does not know the code behind it. That is precisely its strength, for the code may be rebuilt as often as you like. As long as the answers are right, the test stays green.</p>
<p>It stands in the middle, between the unit test and the browser. Unit tests check single functions and do not notice when two of them misunderstand each other. Browser tests check everything but are slow and easily upset. An API test goes through the whole kitchen, with routes, rules, database and login, and still takes only a few milliseconds.</p>
<div class="tw"><table class="jt"><tr><th>Check</th><th>Example</th></tr>
<tr><td>Status code</td><td>201 after create, 404 for a missing id, 400 for bad input</td></tr>
<tr><td>Headers</td><td><code>Content-Type: application/json</code>, <code>Location</code>, <code>Cache-Control</code></td></tr>
<tr><td>Body values</td><td>the created product has the name that was sent, trimmed</td></tr>
<tr><td>Body shape</td><td>every product has an integer id and a positive price (JSON Schema)</td></tr>
<tr><td>Side effects</td><td>the stock really went down, the deleted item is really gone</td></tr>
<tr><td>Negative cases</td><td>missing fields, wrong types, boundaries, broken JSON</td></tr>
<tr><td>Security</td><td>401 without a token, 403 or 404 for someone else's data</td></tr>
<tr><td>Speed</td><td>95% of requests under 200 ms</td></tr>
</table></div>
<p>There are seven or eight things that you can look at in every answer. Beginners look at the first line only, the status code. That is like an inspector who writes: &ldquo;Something was brought.&rdquo;</p>
<div class="viz" data-viz="flow" data-k="api-check"></div>
<p>Press Play and follow one single test from the first request to the last check. An order is placed, the server checks and writes into the database, the answer comes back. And then the test asks again, whether the order is really there. This last step is the one that is forgotten most often. An answer with &ldquo;created&rdquo; is a claim. Only when you read it back do you have proof.</p>
<div class="tip">This chapter tests one small shop API, written with Express in <code>shop-api.js</code>, with four different tools. It is the same app as in {{ch:js-http-node}}, with login and orders added.</div>
<p class="key">An API test sends real requests and judges by the answers. Do not stop at the status. Check body and headers, and read back what was saved.</p>
<p>The shop has two articles, gel pens and coffee mugs, and a customer named Asha. Keep this in mind, you will meet them in every section.</p>
''', qa=True, qa_why='API tests give the most coverage per minute of any automated test.',
        kw=['API testing', 'what to test', 'status code', 'headers', 'body', 'schema', 'side effects', 'negative testing', 'security', 'response time', 'test pyramid']),
    part('live', '🔁', 'Testing a running server: a CRUD flow', '''
<h3>The life of a library card</h3>
<p>If you want to know whether the counter of a library works, you go through a whole life once. You apply for a card. You ask whether it exists. You have your address changed. You look for it under your name. You give it back. And then you ask once more, and the answer has to be: we do not have such a card.</p>
<p>Create, read, update, delete. In English the first letters give <b>CRUD</b>. Nearly every interface consists of these four actions, and one flow through all of them is the best first test for it.</p>
[[live]]
<p>At the very beginning <code>before</code> starts the server. <code>listen(0)</code> means: take any free port. If you wrote 3000 there, two suites could not run at the same time.</p>
<p>Then go through the five tests. When creating, the name is sent with spaces around it, <code>" Desk lamp "</code>, and what comes back is tidied up. The header <code>Location</code> says where the new product lives. When reading, the same lamp is there, and the header confirms that it is JSON.</p>
<p>With <code>PATCH</code> only the price changes, and the comparison <code>{ ...created, price: 999 }</code> says that everything else must be as before. This is a strong check in one line. A server that empties the other fields when changing the price would be caught.</p>
<p>The search is done in capital letters although the lamp is written in small ones. At the end it is deleted. The answer is 204, which means &ldquo;done, and I have nothing more to say&rdquo;. And after that the test asks again and gets 404.</p>
<div class="warn">Tests that depend on each other stop at the first failure and cannot run alone. Use this style for one flow on purpose. For everything else, each test creates its own data.</div>
<p class="key">Start the server on port 0, lead one item through its whole life, and read it back after every change. After deleting, a 404 is the proof.</p>
<p>The warning is important for everything beyond this one flow. Here the tests are like the chapters of a story, and the third makes no sense without the first. For a story that is all right. Normally each test should bring its own item with it, and then you can also run it alone.</p>
''', qa=['node:test', 'fetch'], qa_why='A CRUD flow against a real server is the first suite most API testers write.',
        kw=['CRUD', 'running server', 'fetch', 'port 0', 'before', 'after', 'POST', 'GET', 'PATCH', 'DELETE', 'Location header', 'node:test']),
    part('schema', '📐', 'Checking the shape with JSON Schema', '''
<h3>The packing list on the box of shelves</h3>
<p>When you buy a shelf, there is a list in the box: four boards, sixteen screws, one key. Before you start, you go through it. If there are only fifteen screws, you know it now and not when the thing is standing crooked on the wall. And if there is a part in the box that is not on the list, you also stop and wonder.</p>
<p>A <b>JSON Schema</b> is a packing list for answers. It says which fields must be there, of what kind they are, within which limits they lie, and whether there may be others. A tool called <b>Ajv</b> compares an answer with it.</p>
[[schema]]
<p>The product must have an id, a name, a price and a stock. The price is a number above zero. <code>additionalProperties: false</code> says that nothing else may be in the box.</p>
<p>The first answer fits. The second comes from after a change on the server. At first glance it looks fine: a gel pen with a price. But Ajv finds four things. The <code>stock</code> is missing, somebody has renamed it to <code>qty</code>. This name is not on the list. The field <code>internalCost</code>, what the shop itself paid, is suddenly visible to the whole world. And the price is now text.</p>
<p>The third point would hardly have been found by an ordinary test. Who writes a test for a field that should not exist. The packing list notices it by itself.</p>
<p><code>allErrors: true</code> has all the faults listed. Otherwise it would stop at the first.</p>
<p>A check of this kind is a simple <b>contract test</b>. It protects an agreement: the app relies on certain fields, and the server keeps to it. If both have an OpenAPI file, the schemas are already in there and do not need to be written by hand.</p>
<p class="key">A schema describes the shape of an answer once, with required fields, types and limits. It finds renamed fields, wrong types and fields that nobody was supposed to see.</p>
<p>Consider whether you want to forbid extra fields everywhere, though. For an interface to the outside it is sensible. Between two teams that often add something it can make a fuss every week. Then allow them and check only what you use.</p>
''', qa=['Ajv', 'Jest', 'Playwright'], qa_why='Schema checks catch breaking API changes that value checks miss.',
        kw=['JSON Schema', 'Ajv', 'schema validation', 'contract test', 'additionalProperties', 'required', 'OpenAPI', 'breaking change', 'response shape']),
    part('negative', '🚫', 'Negative, boundary and data driven tests', '''
<h3>The door that should stay shut</h3>
<p>A locksmith who has fitted a new door does not only check that the right key opens it. He tries the wrong key. He rattles the handle. He pushes a card into the gap. A door that opens for everybody also opens for the owner. That does not make it a good door.</p>
<p>Many test suites check only the right key. Everything is filled in correctly, and the server is happy. But the mistakes live elsewhere, in input that nobody had thought of. That is why there are <b>negative tests</b>: you send something wrong on purpose and expect a clear refusal.</p>
<p>What a good refusal looks like can be said precisely. The status is 400, &ldquo;your request is wrong&rdquo;. The answer says what is wrong. And nothing has been saved. What must not come is a 500, for it means that the server stumbled over it itself.</p>
[[negative]]
<p>The table at the top is the heart of it. Each line has a name, an input and the message that is expected. No body at all. A name made only of spaces. A price as text. A price of zero. A negative stock and one and a half pieces. One line for each rule, and each breaks only this one.</p>
<p>Then a test with three mistakes at once. The server should name all three. Everybody knows forms that complain about only one field each time.</p>
<p>The group below is about edges and oddities. A price of 0.01 is the smallest that makes sense, and it must be accepted. If a client sends along an <code>id</code> of its own, the server must not take it over, since otherwise anyone could overwrite somebody else&rsquo;s product. Broken JSON must lead to a 400 and not to a crash. And the address <code>/products/abc</code> gives a 404, in JSON, because an app that expects JSON cannot do anything with an error page.</p>
<div class="qa-box">Ideas for every field: missing, null, empty, only spaces, wrong type ("10" for 10), zero, negative, decimals where whole numbers are expected, very long text, unicode and emoji, and the exact limits plus one each side. For the whole request: no body, broken JSON, an extra id the client should not control, and the wrong Content-Type.</div>
<p class="key">Send wrong input on purpose, one broken rule for each line. Expect a 400 with a clear message, nothing saved, and never a 500.</p>
<p>The list in the box above is worth keeping. With it you can test any field in any application, even if nobody has given you a specification.</p>
''', qa=['Vitest', 'supertest'], qa_why='Input validation is where APIs most often fail, and these tests are cheap to write as tables.',
        kw=['negative testing', 'boundary values', 'data driven', 'it.each', 'test.each', 'validation', '400', 'malformed JSON', 'supertest', 'equivalence classes']),
    part('auth', '🔐', 'Authentication, state and conflicts', '''
<h3>The wristband at the swimming pool</h3>
<p>At the entrance of a pool you pay once and get a wristband. After that you only show your wrist, at the sauna, at the slide, at the café. Nobody asks for your ticket again. If you have no wristband, you do not get in. And if you have painted one on yourself, you do not either.</p>
<p>The wristband is called a <b>token</b>. You log in once with your name and password and get a long random text. You send it along with every further request, in the header <code>Authorization</code>.</p>
[[auth]]
<p><code>beforeAll</code> logs in once and keeps the token. Then come three tests that all have to fail: a wrong password, no token at all, and an invented one. Each time the answer is 401, &ldquo;I do not know who you are&rdquo;. These three belong in every suite that has a login, and they are written in five minutes.</p>
<p>Then it gets interesting, for now the state changes. There are three mugs. Asha orders two. The answer says 201 and a total of 398. Up to here a weak test would be content. This one goes on and asks the shop how many mugs there are now. One. So the order has really had an effect.</p>
<p>The next customer wants five. The answer is 409, a <b>conflict</b>. The request in itself is in order, it only does not fit the current state. The message says exactly why: only one left. The difference between 400 and 409 is useful to an app. With 400 it says &ldquo;please correct your input&rdquo;, with 409 &ldquo;unfortunately you were too late&rdquo;.</p>
<div class="tip">supertest's <code>.auth(token, { type: "bearer" })</code> sets the Authorization header for you. The same suite can point at a deployed server by passing a URL string instead of the app: <code>request("https://staging.shop.example")</code>.</div>
<p class="key">Log in once and send the token with every request. Test without a token and with an invented one. After each action check the effect and not only the answer.</p>
<p>You may have noticed that the last test relies on the one before it. If the first fails, the second does as well, since then there would still be three mugs. It would be cleaner if it created a product of its own with a stock of one.</p>
''', qa=['Jest', 'supertest'], qa_why='Auth checks and state changes are where API bugs are most costly.',
        kw=['authentication', 'Bearer token', 'beforeAll', 'supertest auth', '401', '409 Conflict', 'stock', 'state change', 'side effect', 'Jest ESM']),
    part('playwright', '🎭', 'API testing with Playwright', '''
<h3>The tool that can do more than it says on the box</h3>
<p>Many people buy a multi-tool because of the knife and discover after a year that there is a corkscrew in it. Playwright is known for controlling browsers. But it also has a complete tool for requests, called <code>request</code>. If you already have Playwright in the project, you need nothing else for API tests.</p>
[[playwright-api]]
<p>The configuration contains a practical part, <code>webServer</code>. Playwright starts the server itself, waits until it answers, runs the tests and switches it off again. On your own computer it uses one that is already running, in the build it always starts a fresh one.</p>
<p>The first test checks the list and also a header, <code>cache-control</code>. The last one places an order, fetches it again and compares both. They must be the same.</p>
<p>The second deserves a closer look, as there is something to be learned from it. It is called &ldquo;a customer cannot read another customer&rsquo;s order&rdquo;, and it asks for order 9999. But this order does not exist. So the 404 says only that something that is not there is not found. If you look into the server code further down in this chapter, you see that for a real order of somebody else it would answer 403.</p>
<p>So the test is green, and its name promises more than it checks. To really test this, you need two customers. The first places an order. The second logs in and asks for exactly this number. Only then is it clear whether strangers can read along. This is among the most frequent and most serious mistakes in interfaces, and tests of this kind give a false feeling of safety.</p>
<p>Whether 403 or 404 is the better answer is a decision of its own. 403 says: &ldquo;It exists, but not for you.&rdquo; 404 gives away nothing.</p>
[[other-tools]]
<p>The same ideas exist in other tools. Cypress has <code>cy.request</code>. Collections from Postman can be run on the command line with Newman. And k6, which has a whole subject of its own here, sends many requests at once in order to measure the load.</p>
<p class="key">Playwright tests interfaces without a browser and starts the server itself. Whether strangers can read data is something you test with two real customers.</p>
<p>There is one more good use for it. A browser test needs a customer with three orders. Clicking them together takes half a minute. Through the interface it is three requests, and then the browser starts where it gets interesting.</p>
''', qa=['Playwright', 'Cypress', 'Postman'], qa_why='Most Playwright suites mix API calls into UI tests for setup and checks, and some teams run their whole API suite in it.',
        kw=['Playwright', 'request fixture', 'APIRequestContext', 'webServer', 'baseURL', 'toBeOK', 'cy.request', 'Newman', 'Postman', 'k6']),
    part('performance', '⏱️', 'Response times', '''
<h3>How long the queue really was</h3>
<p>A café says: &ldquo;On average our guests wait two minutes.&rdquo; That sounds good. In truth nineteen people waited one minute, and one waited twenty-one. Nineteen plus twenty-one is forty, divided by twenty is two. The average is right, and yet it describes nobody. The twentieth guest will not come back.</p>
<p>That is why with response times you do not look at the average but at <b>percentiles</b>. Line up all the times from fast to slow. The one in the middle is p50, the ordinary case. The one below which 95 out of 100 lie is p95. There you see what the unlucky ones experience.</p>
<p>One might think that five out of a hundred are few. But a page often makes twenty requests. Then hardly anybody gets through without meeting a slow one.</p>
[[timing]]
<p>At the top there is the complete server of the shop, so that you can read up on everything we have tested. The interesting part begins with <code>timed</code>. It takes the time, sends a request, reads the answer to the end and takes the time again. Reading to the end is important, since otherwise you measure only how quickly the first piece arrived.</p>
<p>There are 200 requests, 20 at a time. Then the times are sorted, and <code>pct</code> picks the right place from the row. For p95 with 200 values it is the 190th.</p>
<p>The output says that there were no errors and that both limits were kept. The limits, 50 and 200 milliseconds, are deliberately generous.</p>
<div class="tw"><table class="jt"><tr><th>Number</th><th>Meaning</th></tr>
<tr><td>p50 (median)</td><td>a typical request</td></tr>
<tr><td>p95, p99</td><td>the slow tail that real users hit every day</td></tr>
<tr><td>error rate</td><td>failed requests divided by all requests</td></tr>
<tr><td>throughput</td><td>requests handled per second</td></tr>
</table></div>
<div class="warn">Times measured on a laptop or a shared CI machine vary a lot. Use generous limits in functional suites to catch big slowdowns, and leave real load testing to tools such as k6 against a production like environment.</div>
<p class="key">Look at p95 instead of the average. Generous limits in the normal suite catch big slowdowns, and real load belongs in a tool for it.</p>
<p>The reason for the generous limits is experience. On a shared build machine somebody is always calculating something beside you. A strict limit then turns red on some days without anything being wrong, and after three false alarms nobody looks any more.</p>
''', qa=['k6'], qa_why='Response time checks catch slow endpoints before users do.',
        kw=['response time', 'latency', 'percentile', 'p95', 'p99', 'median', 'throughput', 'error rate', 'load test', 'performance']),
    part('scenario', '🎬', 'Real world scenario: buying the last two mugs', '''
<h3>The last two mugs</h3>
<p>In a shop two mugs are standing on the shelf. A customer takes both to the till. After that the shelf is empty. If the next one still sees two mugs on the sign, picks up the empty space and pays for it, then something has gone badly wrong. In a real shop this cannot happen, because you cannot pick up air. On the internet it can.</p>
<div class="scenario"><b>The situation</b>Customers complain that sold out items can still be ordered. You must test the whole flow: add a product with two in stock, log in, order both, confirm the stock is 0, confirm a second order is refused, read the order back, and leave no test data behind.</div>
[[scenario]]
<p>At the top a little helper is built, <code>api</code>. It takes the method, the path and the content, and remembers the token after logging in. In this way the tests stay short and say only what matters.</p>
<p>Then comes the story in seven steps, each with its own name. A product with two pieces is created. Not one of the existing ones, for others may be using those at the same time. The customer logs in and orders both. The total is 498. The stock is asked for, and it is 0. A second order gets a 409 with the message &ldquo;Only 0 left of Blue mug&rdquo;. The order can be read again. At the end the product is cleared away.</p>
<p>If something breaks, it does not say &ldquo;the test has failed&rdquo; but &ldquo;stock is now 0&rdquo; with a red cross. You know at once where to look.</p>
<p>One thing this flow does not cover. Both orders come one after the other. What if they arrive at the same moment. Both look at the shelf, both see two mugs, both take them. For this you would have to send two requests together, with <code>Promise.all</code>, and check that exactly one succeeds. This is the race from {{ch:js-workers-realtime}}, only with mugs.</p>
<h3>A second example: the beach huts of Haapsalu</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Kadri and Rein rent out fourteen wooden huts by the water near Haapsalu in Estonia. Bookings come in through an app that a cousin has built. In June two families are standing in front of hut 9, both with a confirmation on their phone.</p>
<p>Kadri apologises, finds a room for one family in the neighbourhood and in the evening asks Rein to look at it. He does not know the code. But he can send requests.</p>
<p>He starts with the simple flow. Book hut 9 for Saturday, 201. Book again, 409. &ldquo;It works,&rdquo; he says. Kadri shakes her head. &ldquo;They booked at the same time. Both at nine in the evening, when the weather forecast came on television.&rdquo;</p>
<p>So Rein sends two bookings with <code>Promise.all</code> in one go. Twenty times in a row, each time for a different day. In eighteen cases one gets 201 and the other 409. In two cases both get 201. There it is.</p>
<p>He writes a table with further ideas. From Saturday to Saturday, zero nights: accepted, for a price of 0. From Sunday to Saturday, backwards: accepted, with a negative price. Hut 15, which does not exist: 500. Someone else&rsquo;s booking with a guessed number: name, address and telephone number can be read in full. At this point Kadri puts her cup down.</p>
<p>He sends his cousin the table with five red lines, each with the request and the answer. No reproaches and no guesses at the cause. After three days all are green. The two bookings at once now go through a rule in the database that allows each hut only once a day. The tests stay and run before every change. In July it is hot, and nobody stands in front of a door that has been let twice.</p>
<h3>A wrong belief: if the page works, the interface works</h3>
<p>The page is polite. It greys out the button when nothing is left, allows only numbers in the field and never sends broken JSON. But the interface is open to everything that can send a request: an old version of the app, a program by a partner, a curious person. The checks in the page are a convenience for the customer. The checks on the server are the lock.</p>
<p class="key">A flow test tells a story in named steps, creates its own data and clears it away. Whoever tests stock should also send two orders at the same moment.</p>
<h3>What you should take with you</h3>
<p>The inspector orders, looks closely, and orders what is not on the menu. Do not be content with &ldquo;created&rdquo;, but go and look. A packing list finds what is missing and what is too much. Wrong input belongs in a table with one line for each rule. Wristbands are checked with none, with a painted one and with somebody else&rsquo;s. Look at the twentieth guest and not at the average. And tell long flows as a story, with a clear name for every step.</p>
<p>Something for today: take any interface that you may use, perhaps one of your own, and write a table with ten lines for one single field. Fill in what you expect before you send the first request. Then compare. The lines in which you were wrong are the interesting ones.</p>
''', qa=True, kw=['end to end API flow', 'subtests', 't.test', 'stock', 'sold out', '409', 'test data cleanup', 'API client']),
]

INFO = {'title': 'Ask the API, check every part of the answer', 'panels': [
    panel([['e', '📨'], ['t', 'POST /api/products', {'b': 1}]], 'Send', 'A real request to a running service.', 'fetch, supertest or Playwright request.'),
    panel([['e', '🔍'], ['t', '201 + Location + body', {'b': 1}]], 'Check', 'Status, headers, body and shape.', 'JSON Schema checks the shape in one go.'),
    panel([['e', '🚫'], ['t', 'price: "10" → 400', {'b': 1}]], 'Break it', 'Wrong input must be refused clearly.', 'Tables of bad cases find most bugs.'),
    panel([['e', '🧹'], ['t', 'DELETE what you made', {'b': 1}]], 'Clean up', 'Leave the environment as you found it.', 'Other people and tests share it.')],
    'remember': 'Status, headers, body, shape, side effects, the bad cases, and clean up after yourself.'}

REAL = [
    ['📱', 'A mobile release saved', 'A schema check failed when price turned into a string. The Android app would have crashed for every user on the old version.'],
    ['🛍️', 'Overselling', 'An order flow test found that two quick orders could both buy the last item. The team added a database lock and the test now guards it.'],
    ['⚡', 'Fast feedback', 'A team runs 900 API tests in 2 minutes on every pull request and keeps only 40 browser journeys.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter tests one shop API with fetch, supertest, Jest, Vitest and Playwright, from CRUD flows to schemas, bad input, auth and response times.',
        'यह अध्याय एक shop API को fetch, supertest, Jest, Vitest और Playwright से test करता है, CRUD से लेकर schema, गलत input, auth और response time तक।',
        'ಈ ಅಧ್ಯಾಯ ಒಂದು shop API ಅನ್ನು fetch, supertest, Jest, Vitest ಮತ್ತು Playwright ಮೂಲಕ test ಮಾಡುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ ଗୋଟିଏ shop API କୁ fetch, supertest, Jest, Vitest ଓ Playwright ରେ test କରେ।',
        'يختبر هذا الفصل واجهة متجر واحدة باستخدام fetch وsupertest وJest وVitest وPlaywright، من عمليات CRUD إلى المخططات والمدخلات الخاطئة والمصادقة وزمن الاستجابة.',
        'Dieses Kapitel testet eine Shop-API mit fetch, supertest, Jest, Vitest und Playwright, von CRUD über Schemas bis zu Auth und Antwortzeiten.'),
    say('what', 'What to check', 'Check the status, headers, body values, body shape, side effects, bad input, security and speed.',
        'Status, headers, body values, body shape, side effects, गलत input, security और speed जांचें।',
        'Status, headers, body values, body shape, side effects, ತಪ್ಪು input, security ಮತ್ತು speed ಪರಿಶೀಲಿಸಿ.',
        'Status, headers, body values, body shape, side effects, ଭୁଲ input, security ଓ speed ଯାଞ୍ଚ କରନ୍ତୁ।',
        'افحص الحالة والترويسات وقيم الجسم وشكله والآثار الجانبية والمدخلات الخاطئة والأمان والسرعة.',
        'Prüfe Status, Header, Werte, Struktur, Nebenwirkungen, falsche Eingaben, Sicherheit und Tempo.'),
    say('live', 'CRUD flow', 'Start the server on a free port, then create, read, update and delete one product, checking the effect of each step.',
        'Server को खाली port पर शुरू करें, फिर एक product create, read, update और delete करें।',
        'Server ಅನ್ನು ಖಾಲಿ port ನಲ್ಲಿ ಆರಂಭಿಸಿ, ನಂತರ ಒಂದು product create, read, update, delete ಮಾಡಿ.',
        'Server କୁ ଖାଲି port ରେ ଆରମ୍ଭ କରନ୍ତୁ, ତାପରେ ଗୋଟିଏ product create, read, update ଓ delete କରନ୍ତୁ।',
        'شغّل الخادم على منفذ حر، ثم أنشئ منتجًا واقرأه وعدّله واحذفه، مع فحص أثر كل خطوة.',
        'Starte den Server auf einem freien Port, dann ein Produkt anlegen, lesen, ändern und löschen.'),
    say('schema', 'JSON Schema', 'A JSON Schema describes the allowed shape once. Ajv lists every field that breaks it, which catches breaking changes early.',
        'JSON Schema allowed shape को एक बार बताता है। Ajv हर टूटे field को बताता है।',
        'JSON Schema ಅನುಮತಿಸಿದ shape ಅನ್ನು ಒಮ್ಮೆ ವಿವರಿಸುತ್ತದೆ. Ajv ಮುರಿದ ಪ್ರತಿ field ಪಟ್ಟಿ ಮಾಡುತ್ತದೆ.',
        'JSON Schema ଅନୁମତି ପ୍ରାପ୍ତ shape କୁ ଥରେ ବର୍ଣ୍ଣନା କରେ। Ajv ପ୍ରତ୍ୟେକ ଭଙ୍ଗା field ତାଲିକା କରେ।',
        'يصف مخطط JSON الشكل المسموح مرة واحدة. ويعدد Ajv كل حقل يخالفه، فيكشف التغييرات الكاسرة مبكرًا.',
        'Ein JSON Schema beschreibt die erlaubte Struktur einmal. Ajv listet jedes Feld, das sie verletzt.'),
    say('negative', 'Negative tests', 'Send wrong input on purpose and expect a clear 400. A table of cases keeps dozens of them short.',
        'जानबूझकर गलत input भेजें और साफ 400 की उम्मीद करें। Cases की table उन्हें छोटा रखती है।',
        'ಉದ್ದೇಶಪೂರ್ವಕವಾಗಿ ತಪ್ಪು input ಕಳುಹಿಸಿ, ಸ್ಪಷ್ಟ 400 ನಿರೀಕ್ಷಿಸಿ. Cases table ಅವನ್ನು ಚಿಕ್ಕದಾಗಿಡುತ್ತದೆ.',
        'ଜାଣିଶୁଣି ଭୁଲ input ପଠାନ୍ତୁ ଏବଂ ସ୍ପଷ୍ଟ 400 ଆଶା କରନ୍ତୁ। Cases ର table ସେଗୁଡ଼ିକୁ ଛୋଟ ରଖେ।',
        'أرسل مدخلات خاطئة عمدًا وتوقع 400 واضحة. يبقي جدول الحالات العشرات منها قصيرة.',
        'Sende absichtlich falsche Eingaben und erwarte ein klares 400. Eine Tabelle hält Dutzende Fälle kurz.'),
    say('auth', 'Auth and state', 'Log in once, send the token, and check the effect of each change, such as stock going down and a 409 when it runs out.',
        'एक बार login करें, token भेजें, और हर बदलाव का असर जांचें, जैसे stock कम होना और खत्म होने पर 409।',
        'ಒಮ್ಮೆ login ಮಾಡಿ, token ಕಳುಹಿಸಿ, ಪ್ರತಿ ಬದಲಾವಣೆಯ ಪರಿಣಾಮ ಪರಿಶೀಲಿಸಿ.',
        'ଥରେ login କରନ୍ତୁ, token ପଠାନ୍ତୁ, ଏବଂ ପ୍ରତ୍ୟେକ ବଦଳର ପ୍ରଭାବ ଯାଞ୍ଚ କରନ୍ତୁ।',
        'سجّل الدخول مرة وأرسل الرمز، وافحص أثر كل تغيير مثل نقص المخزون و409 عند نفاده.',
        'Einmal einloggen, das Token senden und die Wirkung jeder Änderung prüfen, etwa sinkenden Bestand.'),
    say('playwright', 'Playwright API', 'Playwright request is a full API client, and its web server option starts the app before the tests run.',
        'Playwright request एक पूरा API client है, और web server option tests से पहले app शुरू करता है।',
        'Playwright request ಪೂರ್ಣ API client, web server option tests ಮೊದಲು app ಆರಂಭಿಸುತ್ತದೆ.',
        'Playwright request ଏକ ପୂର୍ଣ୍ଣ API client, ଏବଂ web server option tests ପୂର୍ବରୁ app ଆରମ୍ଭ କରେ।',
        'طلبات Playwright عميل API كامل، وخيار خادم الويب يشغّل التطبيق قبل الاختبارات.',
        'Playwright request ist ein voller API-Client, und webServer startet die App vor den Tests.'),
    say('performance', 'Response times', 'Look at percentiles such as p95, not the average. Use generous limits in functional tests and real load tools for load.',
        'Average नहीं, p95 जैसे percentiles देखें। Functional tests में ढीली limits और load के लिए असली load tools इस्तेमाल करें।',
        'Average ಅಲ್ಲ, p95 ನಂತಹ percentiles ನೋಡಿ. Load ಗೆ ನಿಜವಾದ load tools ಬಳಸಿ.',
        'Average ନୁହେଁ, p95 ପରି percentiles ଦେଖନ୍ତୁ। Load ପାଇଁ ଅସଲ load tools ବ୍ୟବହାର କରନ୍ତୁ।',
        'انظر إلى المئينات مثل p95 لا إلى المتوسط. استخدم حدودًا مرنة في الاختبارات الوظيفية وأدوات حمل حقيقية للحمل.',
        'Achte auf Perzentile wie p95, nicht auf den Durchschnitt. Für Last echte Lastwerkzeuge nutzen.'),
    say('scenario', 'Scenario', 'Walk the whole flow in named steps: add stock, log in, order, check stock, refuse a second order, read back and clean up.',
        'पूरे flow को नाम वाले steps में चलाएं: stock जोड़ें, login, order, stock जांचें, दूसरा order मना, वापस पढ़ें और साफ करें।',
        'ಸಂಪೂರ್ಣ flow ಅನ್ನು ಹೆಸರಿನ steps ನಲ್ಲಿ ನಡೆಸಿ: stock, login, order, ಪರಿಶೀಲನೆ, ನಿರಾಕರಣೆ, clean up.',
        'ସମ୍ପୂର୍ଣ୍ଣ flow କୁ ନାମିତ steps ରେ ଚଲାନ୍ତୁ: stock, login, order, ଯାଞ୍ଚ, ମନା, clean up।',
        'نفذ المسار كاملًا بخطوات مسماة: أضف مخزونًا، سجّل الدخول، اطلب، افحص، ارفض طلبًا ثانيًا، اقرأ ونظّف.',
        'Den ganzen Ablauf in benannten Schritten: Bestand, Login, Bestellung, Prüfung, Ablehnung, Aufräumen.'),
    say('practice', 'Hands-on', 'Practise a status and body check, a tiny schema validator, percentiles and finding fields that changed between two responses.',
        'Status और body check, छोटा schema validator, percentiles और दो responses के बीच बदले fields ढूंढने का अभ्यास करें।',
        'Status ಮತ್ತು body check, ಚಿಕ್ಕ schema validator, percentiles ಮತ್ತು ಬದಲಾದ fields ಹುಡುಕುವುದನ್ನು ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Status ଓ body check, ଛୋଟ schema validator, percentiles ଓ ବଦଳିଥିବା fields ଖୋଜିବା ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على فحص الحالة والجسم ومدقق مخطط صغير والمئينات وإيجاد الحقول التي تغيرت بين استجابتين.',
        'Übe Status- und Body-Prüfung, einen kleinen Schema-Validator, Perzentile und geänderte Felder finden.'),
]

QUIZ = [
    quiz('e', 'After a successful DELETE, which status do you usually expect?', ['204', '200 with the deleted item', '201', '404'], 0, 'Nothing to return.', '204 No Content. Then a GET should be 404.'),
    quiz('e', 'Why listen on port 0 in tests?', ['The system picks a free port, so suites never clash', 'Port 0 is faster', 'It disables the network', 'It is required by Express'], 0, 'Parallel runs.', 'A fixed port fails when another test or app already uses it.'),
    quiz('e', 'Which tool validates a response against a JSON Schema?', ['Ajv', 'nock', 'Prettier', 'jsdom'], 0, 'Another JSON validator.', 'Ajv compiles a schema into a fast validate function.'),
    quiz('m', 'POST with price "10" (a string) should return?', ['400 with a clear message', '201', '500', '200'], 0, 'Wrong type.', 'The API must refuse it clearly rather than save or crash.'),
    quiz('m', 'Why GET after DELETE?', ['To prove the item is really gone', 'To warm the cache', 'Because DELETE has no status', 'To get a new token'], 0, 'Check the side effect.', 'A 204 only says the server claims success. The GET checks it.'),
    quiz('m', 'In Playwright, what does the webServer option do?', ['Starts the app before tests and stops it after', 'Mocks every request', 'Opens a browser', 'Deploys the app'], 0, 'Set up for you.', 'It runs the command and waits for the URL to answer.'),
    quiz('h', 'What does additionalProperties: false catch?', ['New fields that are not in the schema, such as leaked internal data', 'Missing required fields', 'Wrong types', 'Slow responses'], 0, 'Extra keys.', 'It flags anything not listed, for example an internalCost field that should never reach clients.'),
    quiz('h', 'Ordering 5 when 1 is left should return?', ['409 Conflict', '400', '404', '201'], 0, 'The request is valid but clashes with the current state.', '409 says the request conflicts with the state of the resource.'),
    quiz('h', '100 requests: 99 take 20 ms and one takes 3,000 ms. Which number shows the problem best?', ['p99 or the max', 'the average', 'p50', 'the minimum'], 0, 'The tail.', 'The average is about 50 ms and hides it. The slow tail is what p99 and the max reveal.'),
    quiz('x', 'Why might an API answer 404 instead of 403 for someone else\'s order?', ['So it does not reveal that the order exists', 'Because 403 is deprecated', 'Because the order really does not exist', 'It is a bug'], 0, 'Information leaks.', 'Hiding existence stops attackers from guessing valid ids.'),
    quiz('x', 'Which is the best way to make API tests independent?', ['Each test creates and removes its own data', 'Run them in a fixed order', 'Share one product between all tests', 'Never delete anything'], 0, 'No hidden coupling.', 'Own data means a test can run alone, in parallel and in any order.'),
    quiz('x', 'supertest is given a URL string instead of the app. What changes?', ['It sends real HTTP to that deployed server', 'Nothing', 'It mocks the server', 'It starts the app'], 0, 'Same tests, other target.', 'request("https://staging...") runs the suite against a deployed environment.'),
]

CALC = [
    calc('e', 'Two mugs at ₹199 each. What total should the order show?', '398', 'Multiply.', ['<span class="eq">2 × 199 = 398</span>']),
    calc('e', 'Stock is 3 and an order takes 2. What should GET show for stock?', '1', 'Subtract.', ['<span class="eq">3 − 2 = 1</span>']),
    calc('m', 'A field needs tests for missing, null, empty, wrong type and two boundaries each side of one limit. How many cases?', '6', 'Count them.', ['missing, null, empty, wrong type: 4.', 'just below and on the limit: 2.', '<span class="eq">4 + 2 = 6</span>']),
    calc('m', '200 requests, 3 failed. What is the error rate in percent?', '1.5', 'Failed over total.', ['<span class="eq">3 ÷ 200 × 100 = 1.5</span>']),
    calc('h', '20 sorted response times. Which position (from 1) is p95?', '19', 'Ceiling of 0.95 times the count.', ['<span class="eq">⌈0.95 × 20⌉ = ⌈19⌉ = 19</span>']),
    calc('h', '900 API tests of 120 ms each, run with 4 parallel workers. About how many seconds?', '27', 'Total time, then divide by workers.', ['<span class="eq">900 × 0.12 = 108</span> s', '<span class="eq">108 ÷ 4 = 27</span> s']),
    calc('x', 'The schema check after the release found how many errors?', '4', 'Read the output.', ['price is a string, stock is missing.', 'qty and internalCost are extra fields.', 'That is 4.']),
    calc('x', 'An endpoint allows 100 requests per minute per user. A test suite makes 450 calls as one user. At least how many minutes does it need?', '5', 'Round up.', ['<span class="eq">450 ÷ 100 = 4.5</span>', 'You cannot use half a minute window, so 5.']),
]

EX = [
    ex('check', 'e', 'Check a response', '<p>Write <code>checkResponse(res, expected)</code>. <code>res</code> is <code>{ status, headers, body }</code>. <code>expected</code> may have <code>status</code>, <code>contentType</code> (a substring of the content-type header) and <code>body</code> (fields that must be equal). Return a list of problem strings, empty when all is well.</p>',
       'function checkResponse(res, expected) {\n  \n}\n',
       [('checkResponse({ status: 201, headers: { "content-type": "application/json" }, body: { id: 3, name: "Pen" } }, { status: 201, contentType: "json", body: { name: "Pen" } })', []),
        ('checkResponse({ status: 500, headers: { "content-type": "text/html" }, body: {} }, { status: 201, contentType: "json", body: { name: "Pen" } })',
         ['status 500, expected 201', 'content-type text/html, expected json', 'body.name is undefined, expected "Pen"'])],
       'function checkResponse(res, expected) {\n  const problems = [];\n  if (expected.status && res.status !== expected.status) problems.push(`status ${res.status}, expected ${expected.status}`);\n  const type = res.headers["content-type"] ?? "";\n  if (expected.contentType && !type.includes(expected.contentType)) problems.push(`content-type ${type}, expected ${expected.contentType}`);\n  for (const [k, v] of Object.entries(expected.body ?? {})) {\n    if (res.body[k] !== v) problems.push(`body.${k} is ${JSON.stringify(res.body[k])}, expected ${JSON.stringify(v)}`);\n  }\n  return problems;\n}',
       hint='Collect messages in an array instead of stopping at the first problem.', why='Reporting every problem at once saves a fix, rerun, fix cycle when an API changes.'),
    ex('schema-mini', 'm', 'A tiny schema validator', '<p>Write <code>validate(schema, value)</code> for schemas like <code>{ id: "integer", name: "string", price: "number", tags: "array" }</code>. Every key is required. Return a list of errors such as <code>"price should be number"</code> or <code>"name is missing"</code>, in the order of the schema.</p>',
       'function validate(schema, value) {\n  \n}\n',
       [('validate({ id: "integer", name: "string", price: "number" }, { id: 1, name: "Pen", price: 20 })', []),
        ('validate({ id: "integer", name: "string", price: "number", tags: "array" }, { id: 1.5, price: "20", tags: {} })', ['id should be integer', 'name is missing', 'price should be number', 'tags should be array'])],
       'function validate(schema, value) {\n  const errors = [];\n  const is = {\n    integer: v => Number.isInteger(v),\n    number: v => typeof v === "number",\n    string: v => typeof v === "string",\n    array: v => Array.isArray(v),\n  };\n  for (const [key, type] of Object.entries(schema)) {\n    if (!(key in value)) errors.push(`${key} is missing`);\n    else if (!is[type](value[key])) errors.push(`${key} should be ${type}`);\n  }\n  return errors;\n}',
       hint='A small object of type checking functions, one per type name, keeps it short.', why='Ajv does the same thing, with many more keywords and much faster compiled checks.'),
    ex('pct', 'h', 'Percentiles', '<p>Write <code>percentile(times, p)</code> using the nearest rank method: sort a copy of the times, then take the value at position <code>⌈p ÷ 100 × n⌉</code> counted from 1. An empty list gives <code>null</code>.</p>',
       'function percentile(times, p) {\n  \n}\n',
       [('percentile([30, 10, 20, 40, 50], 50)', 30), ('percentile([5, 1, 9, 3, 7, 2, 8, 4, 6, 3000], 95)', 3000), ('percentile([5, 1, 9, 3, 7, 2, 8, 4, 6, 3000], 90)', 9), ('percentile([], 95)', None)],
       'function percentile(times, p) {\n  if (!times.length) return null;\n  const sorted = times.toSorted((a, b) => a - b);\n  return sorted[Math.ceil((p / 100) * sorted.length) - 1];\n}',
       hint='Sort numbers with <code>(a, b) =&gt; a - b</code>, and subtract 1 to turn the rank into an index.', why='Note how p90 is 9 ms but p95 is 3,000 ms: one slow request decides the tail.'),
    ex('diff', 'x', 'What changed in the response?', '<p>Write <code>diffKeys(before, after)</code> comparing two flat objects. Return <code>{ added, removed, typeChanged }</code>, each a sorted list of key names. A key is in <code>typeChanged</code> when it exists in both but <code>typeof</code> differs.</p>',
       'function diffKeys(before, after) {\n  \n}\n',
       [('diffKeys({ id: 1, name: "Pen", price: 20, stock: 100 }, { id: 1, name: "Pen", price: "20.00", qty: 100, internalCost: 7 })', {'added': ['internalCost', 'qty'], 'removed': ['stock'], 'typeChanged': ['price']}),
        ('diffKeys({ a: 1 }, { a: 2 })', {'added': [], 'removed': [], 'typeChanged': []})],
       'function diffKeys(before, after) {\n  const a = Object.keys(before), b = Object.keys(after);\n  return {\n    added: b.filter(k => !(k in before)).sort(),\n    removed: a.filter(k => !(k in after)).sort(),\n    typeChanged: a.filter(k => k in after && typeof before[k] !== typeof after[k]).sort(),\n  };\n}',
       hint='Three filters over the key lists.', why='Comparing a saved response from the last release with today\'s is a quick way to spot breaking changes, the same idea as the schema check.'),
]

T = {
    'slug': 'js-api-testing', 'title': 'Automated API Testing with JavaScript', 'short': 'API testing', 'emoji': '🔌', 'module': MODULE, 'minutes': 22,
    'lead': 'Test one real shop API with four tools: fetch and node:test for a CRUD flow, Ajv for JSON Schema checks, Vitest and supertest for negative and boundary tables, Jest for auth and stock, Playwright request with a web server, response time percentiles, and a full order flow that cleans up after itself.',
    'desc': 'API testing with fetch, node:test, supertest, Jest, Vitest, Playwright request, Ajv JSON Schema, negative and boundary tests, auth, 409 conflicts, response times and cleanup.',
    'summary': 'What an API test checks, a CRUD flow against a running server, JSON Schema validation with Ajv that catches breaking changes, data driven negative and boundary tests, login with tokens and checking side effects and conflicts, Playwright request with webServer, Cypress, Newman and k6 in brief, percentiles for response times, and an order flow written as named subtests.',
    'keywords': ['API testing', 'REST', 'CRUD', 'fetch', 'supertest', 'Playwright request', 'Ajv', 'JSON Schema', 'contract test', 'negative testing', 'boundary', 'auth', '401', '409', 'p95', 'response time', 'cleanup', 'Newman', 'k6'],
    'qa_intro': 'Every test on this page ran against a real Express server when the page was built. Pick the tool your team uses, the ideas are the same in all of them.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
