// 8.16 Mock interviews and the final exam
// Program "partner" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node partner.ts (Node.js 22.18 or newer).

import { createServer } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

type Order = { id: number; version: number; cents: number };
type Page = { orders?: Order[]; next?: number | null };

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
const ORDERS: Order[] = [1200, 800, 2500, 400, 1900, 3000, 700].map((cents, i) => ({ id: i + 1, version: 1, cents }));
ORDERS.splice(5, 0, { id: 2, version: 2, cents: 950 });      // order 2 was corrected and comes again
const trouble = new Map([[2, 429], [4, 500]]);               // the 2nd and the 4th request go wrong
let count = 0;

const partner = createServer((request, response) => {
  const status = trouble.get(++count) ?? 200;
  const at = Number(new URL(request.url!, "http://partner").searchParams.get("after"));
  if (status === 429) response.setHeader("Retry-After", "1");
  const next = at + 3 < ORDERS.length ? at + 3 : null;
  const body = status === 200 ? { orders: ORDERS.slice(at, at + 3), next } : { error: "try later" };
  response.writeHead(status).end(JSON.stringify(body));
});

async function get(after: number): Promise<{ status: number; headers: Headers; body: Page }> {
  const r = await fetch(`http://127.0.0.1:${PORT}/orders?after=${after}`, { signal: AbortSignal.timeout(5000) });
  return { status: r.status, headers: r.headers, body: await r.json() as Page };
}

const sum = (orders: Iterable<Order>): number => [...orders].reduce((total, o) => total + o.cents, 0);

async function hasty(): Promise<number> {                    // reads the first page, adds up, hopes
  let { body } = await get(0);
  let total = sum(body.orders ?? []);
  while (body.next) {
    ({ body } = await get(body.next));
    total += sum(body.orders ?? []);
  }
  return total;
}

/** Asks for one page until there is a real answer. */
async function patient(after: number): Promise<Page> {
  for (let attempt = 0; attempt < 5; attempt++) {
    const { status, headers, body } = await get(after);
    if (status === 200) return body;
    if (status !== 429 && status < 500) throw new Error(`our own mistake: ${status}`);
    const wait = Number(headers.get("Retry-After") ?? 0.1 * 2 ** attempt);
    console.log(`  ${status}, waiting ${wait} s`);
    await sleep(wait * 1000);
  }
  throw new Error(`the partner is down, go on later from ${after}`);
}

type Store = { after: number | null; orders: Map<number, Order> };

async function careful(store: Store): Promise<number> {
  while (store.after !== null) {
    const body = await patient(store.after);
    for (const o of body.orders ?? []) {
      const old = store.orders.get(o.id);
      if (!old || o.version > old.version) store.orders.set(o.id, o);
    }
    store.after = body.next ?? null;                         // only now, after the page is stored
  }
  return sum(store.orders.values());
}

partner.listen(PORT, "127.0.0.1", async () => {
  console.log("hasty:  ", await hasty(), "cents after", count, "requests");
  count = 0;
  const store: Store = { after: 0, orders: new Map() };
  const total = await careful(store);
  console.log("careful:", total, "cents after", count, "requests,", store.orders.size, "orders");
  partner.close();
});
