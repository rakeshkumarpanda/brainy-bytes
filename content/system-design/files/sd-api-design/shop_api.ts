// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "shop_api" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node shop_api.ts (Node.js 22.18 or newer).

// A small REST API for orders, with real status codes and errors in the format of RFC 9457.
import { once } from "node:events";
import http from "node:http";

type Order = { id: number; cups: number; state: "new" | "paid" };

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const orders = new Map<number, Order>([[1, { id: 1, cups: 2, state: "paid" }]]);

class Problem extends Error {
  readonly status: number;
  readonly body: object;

  constructor(status: number, kind: string, title: string, more: object = {}) {
    super(title);
    this.status = status;
    this.body = { type: `https://shop.example/problems/${kind}`, title, status, ...more };
  }
}

type Answer = { status: number; body?: object; headers?: Record<string, string> };

function find(path: string): Order {
  const order = orders.get(Number(path.match(/^\/orders\/(\d+)$/)?.[1]));
  if (!order) throw new Problem(404, "no-such-order", "There is no such order", { instance: path });
  return order;
}

function create(text: string): Answer {                             // POST /orders makes a new order
  let data: { cups?: unknown; town?: unknown };
  try {
    data = JSON.parse(text);
  } catch {
    throw new Problem(400, "not-json", "The body is not valid JSON");
  }
  const cups = Number.isInteger(data.cups) ? (data.cups as number) : 0;
  const errors: { field: string; problem: string }[] = [];
  if (cups < 1 || cups > 20) errors.push({ field: "cups", problem: "must be a whole number from 1 to 20" });
  if (!data.town) errors.push({ field: "town", problem: "is missing" });
  if (errors.length > 0) throw new Problem(422, "invalid-order", "The order has mistakes", { errors });
  const id = Math.max(...orders.keys()) + 1;
  const order: Order = { id, cups, state: "new" };
  orders.set(id, order);
  return { status: 201, body: order, headers: { location: `/orders/${id}` } };
}

function remove(path: string): Answer {
  const order = find(path);
  if (order.state === "paid") {
    throw new Problem(409, "already-paid", "A paid order cannot be deleted", { detail: "Ask for a refund.", state: "paid" });
  }
  orders.delete(order.id);
  return { status: 204 };
}

function handle(method: string, path: string, text: string): Answer {
  if (method === "GET") return { status: 200, body: find(path) };
  if (method === "POST") return create(text);
  if (method === "DELETE") return remove(path);
  return { status: 405 };
}

const server = http.createServer(async (request, response) => {      // one place that turns every Problem into an answer
  let text = "";
  for await (const piece of request) text += piece;
  try {
    const { status, body, headers } = handle(request.method ?? "", request.url ?? "", text);
    response.writeHead(status, { ...headers, ...(body && { "content-type": "application/json" }) });
    response.end(body && JSON.stringify(body));
  } catch (error) {
    if (!(error instanceof Problem)) throw error;
    response.writeHead(error.status, { "content-type": "application/problem+json" });
    response.end(JSON.stringify(error.body));
  }
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

async function call(method: string, path: string, body?: object | string): Promise<void> {
  const text = typeof body === "object" ? JSON.stringify(body) : body;
  const answer = await fetch(`http://127.0.0.1:${PORT}${path}`, { method, body: text, headers: { connection: "close" } });
  const location = answer.headers.get("location");
  console.log(`${method} ${path}\n   ${answer.status} ${answer.statusText}${location ? `, Location ${location}` : ""}`);
  const content = await answer.text();
  if (content) console.log("  ", content);
}

await call("GET", "/orders/1");
await call("POST", "/orders", { cups: 3, town: "Pune" });
await call("GET", "/orders/2");
await call("POST", "/orders", { cups: 500 });
await call("POST", "/orders", "{cups: 3");
await call("DELETE", "/orders/1");
await call("DELETE", "/orders/2");
await call("DELETE", "/orders/2");
server.close();
