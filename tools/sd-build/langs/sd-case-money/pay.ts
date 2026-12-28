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
  //@ The bank keeps the key too. A known key gives back the first result.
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
  //@ The careless way asks the bank and has written nothing down before.
  const ref = await bank(amount);
  if (crash) throw new Crash("the server died after the bank had said yes");
  return [200, ref];
}

async function careful(key: string, amount: number, crash = false): Promise<Answer> {
  const body = createHash("sha256").update(String(amount)).digest("hex").slice(0, 12);
  //@ Step 1. If the key exists already, nothing is inserted, and we go on with the old row.
  await db.query("INSERT INTO payment VALUES ($1, $2, 'started') ON CONFLICT DO NOTHING", [key, body]);   // 1. write the intention
  const old = (await db.query("SELECT body, state, bank_ref FROM payment WHERE key = $1", [key])).rows[0];
  //@ The same key with another amount is a mistake in the program of the caller. Say so.
  if (old.body !== body) return [422, "this key belongs to another request"];
  if (old.state === "done") return [200, `${old.bank_ref} (the stored answer)`];
  //@ Step 2. If the state is started, we ask again. This is safe because the key is the same.
  const ref = await bank(amount, key);                         // 2. ask the bank, with the same key every time
  if (crash) throw new Crash("the server died after the bank had said yes");
  await db.query("BEGIN");                                     // 3. result and entries together
  try {
    //@ Step 3. Only one attempt can turn started into done, so the entries are written once.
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
