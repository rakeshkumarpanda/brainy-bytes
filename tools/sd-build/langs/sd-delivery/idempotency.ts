//@note The database work is one transaction on a client that comes from a pool of the package pg. The five clicks are five calls of fetch that run at the same time, and each one gets a connection of its own from the pool.
// A payment server that can be asked twice. The client loses an answer, clicks twice and makes mistakes.
import { createHash, randomUUID } from "node:crypto";
import { once } from "node:events";
import http from "node:http";
import { text } from "node:stream/consumers";
import pg from "pg";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const db = new pg.Pool({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.query("CREATE TABLE payment (id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rupees int)");
//@ The primary key is what makes the claim safe.
await db.query("CREATE TABLE idempotency (key text PRIMARY KEY, fingerprint text, status int, body text)");

type Answer = { status: number; body: string };

async function pay(key: string, raw: string): Promise<Answer> {
  //@ The same content gives the same hash.
  const fingerprint = createHash("sha256").update(raw).digest("hex");
  const conn = await db.connect();
  try {
    //@ Everything from here to COMMIT is saved together or not at all.
    await conn.query("BEGIN");
    //@ Claim the key. If another transaction holds the same key, this line waits for it.
    const claim = await conn.query("INSERT INTO idempotency VALUES ($1, $2) ON CONFLICT DO NOTHING", [key, fingerprint]);
    let answer: Answer;
    //@ Somebody was here before. Compare and send the stored answer.
    if (claim.rowCount === 0) {
      const { rows } = await conn.query("SELECT fingerprint, status, body FROM idempotency WHERE key = $1", [key]);
      const old = rows[0];
      answer = old.fingerprint === fingerprint ? old : { status: 422, body: '{"error": "key was used for another request"}' };
    } else {
      const { rows } = await conn.query("INSERT INTO payment (rupees) VALUES ($1) RETURNING id", [JSON.parse(raw).rupees]);
      answer = { status: 201, body: JSON.stringify({ payment: rows[0].id }) };
      //@ The answer is saved in the same transaction as the payment.
      await conn.query("UPDATE idempotency SET status = $1, body = $2 WHERE key = $3", [answer.status, answer.body, key]);
    }
    await conn.query("COMMIT");
    return answer;
  } catch (error) {
    await conn.query("ROLLBACK");
    throw error;
  } finally {
    conn.release();
  }
}

const server = http.createServer(async (request, response) => {
  const raw = await text(request);
  const key = request.headers["idempotency-key"]?.toString();
  const { status, body } = key ? await pay(key, raw) : { status: 400, body: '{"error": "Idempotency-Key is missing"}' };
  if (request.headers["x-lose-answer"]) {
    //@ The bad phone line.
    request.socket.destroy();                                 // the work is done, the answer never leaves
    return;
  }
  response.writeHead(status).end(body);
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

async function ask(rupees: number, key?: string, lose = false): Promise<string> {
  const headers: Record<string, string> = {};
  if (key) headers["Idempotency-Key"] = key;
  if (lose) headers["X-Lose-Answer"] = "yes";
  try {
    const answer = await fetch(`http://127.0.0.1:${PORT}/payments`, {
      method: "POST", headers, body: JSON.stringify({ rupees }), signal: AbortSignal.timeout(5000),
    });
    return `${answer.status} ${await answer.text()}`;
  } catch {
    return "no answer";
  }
}

const count = async (): Promise<number> => Number((await db.query("SELECT count(*) FROM payment")).rows[0].count);

//@ One key for one wish. The second try uses it again.
let key: string = randomUUID();                               // made once, before the first try
console.log("first try:        ", await ask(500, key, true));
console.log("second try:       ", await ask(500, key), " payments:", await count());

key = randomUUID();
//@ Five requests at the same time with the same key.
const answers = await Promise.all([1, 2, 3, 4, 5].map(() => ask(800, key)));
console.log("five at once:     ", new Set(answers), " payments:", await count());
console.log("same key, 900:    ", await ask(900, key));
console.log("no key:           ", await ask(100));
console.log("a new key, again 800:", await ask(800, randomUUID()), " payments:", await count());
server.close();
await db.end();
