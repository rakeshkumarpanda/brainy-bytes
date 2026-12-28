// 8.7 Design payments, a wallet and a stock exchange
// Program "pay" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node pay.ts (Node.js 22.18 or newer).

// One payment, a server that dies at the worst moment, and a customer who presses again. Real HTTP, real Postgres.
import { createHash } from "node:crypto";
import { once } from "node:events";
import http from "node:http";
import { json } from "node:stream/consumers";
import pg from "pg";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const db = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
await db.connect();
await db.query("CREATE TABLE payment (key text PRIMARY KEY, body text NOT NULL, state text NOT NULL, bank_ref text)");
await db.query("CREATE TABLE entry (key text NOT NULL, account text NOT NULL, amount bigint NOT NULL)");

// another company. It remembers keys too
const done = new Map<string, { ref: string; amount: number }>();
const server = http.createServer(async (request, response) => {
  const { amount } = await json(request) as { amount: number };
  const key = String(request.headers["idempotency-key"] ?? `no key ${done.size}`);
  const first = done.get(key) ?? { ref: `ref-${done.size + 1}`, amount };
  done.set(key, first);
  response.end(JSON.stringify({ ref: first.ref }));
});

async function bank(amount: number, key?: string): Promise<string> {
  const headers: Record<string, string> = key ? { "Idempotency-Key": key } : {};
  const answer = await fetch(`http://127.0.0.1:${PORT}/charge`, { method: "POST", headers, body: JSON.stringify({ amount }) });
  return (await answer.json() as { ref: string }).ref;
}

class Crash extends Error {}

type Answer = [status: number, text: string];

async function careless(amount: number, crash = false): Promise<Answer> {
  const ref = await bank(amount);
  if (crash) throw new Crash("the server died after the bank had said yes");
  return [200, ref];
}

async function careful(key: string, amount: number, crash = false): Promise<Answer> {
  const body = createHash("sha256").update(String(amount)).digest("hex").slice(0, 12);
  await db.query("INSERT INTO payment VALUES ($1, $2, 'started') ON CONFLICT DO NOTHING", [key, body]);   // 1. write the intention
  const old = (await db.query("SELECT body, state, bank_ref FROM payment WHERE key = $1", [key])).rows[0];
  if (old.body !== body) return [422, "this key belongs to another request"];
  if (old.state === "done") return [200, `${old.bank_ref} (the stored answer)`];
  const ref = await bank(amount, key);                         // 2. ask the bank, with the same key every time
  if (crash) throw new Crash("the server died after the bank had said yes");
  await db.query("BEGIN");                                     // 3. result and entries together
  try {
    const won = await db.query("UPDATE payment SET state = 'done', bank_ref = $1 WHERE key = $2 AND state = 'started'", [ref, key]);
    if (won.rowCount) await db.query("INSERT INTO entry VALUES ($1, 'customer', $2), ($1, 'shop', $3)", [key, -amount, amount]);
    await db.query("COMMIT");
  } catch (e) {
    await db.query("ROLLBACK");
    throw e;
  }
  return [200, ref];
}

async function press(times: number, way: (crash: boolean) => Promise<Answer>): Promise<void> {
  for (let n = 1; n <= times; n++) {
    try {
      console.log(`  press ${n}:`, ...await way(n === 1));
    } catch (e) {
      if (!(e instanceof Crash)) throw e;
      console.log(`  press ${n}: no answer,`, e.message);
    }
  }
}

const taken = () => [...done.values()].reduce((sum, one) => sum + one.amount, 0) / 100;

await once(server.listen(PORT, "127.0.0.1"), "listening");

console.log("without a key");
await press(2, (crash) => careless(45_000, crash));
console.log("  the bank took", taken());

done.clear();
console.log("with a key");
await press(3, (crash) => careful("k-5f0c", 45_000, crash));
const { entries } = (await db.query("SELECT count(*)::int AS entries FROM entry")).rows[0];
console.log("  the bank took", taken(), "  entries in our ledger:", entries);
console.log("  same key, other amount:", ...await careful("k-5f0c", 99_000));
server.close();
await db.end();
