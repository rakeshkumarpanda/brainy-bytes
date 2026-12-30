//@note The package pg brings a finished pool, pg.Pool, and real programs use that one. Here it is written by hand, so that you can see how little is in it. Clients that find no free connection wait in an array.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const URL = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const client = new pg.Client({ connectionString: URL });
  await client.connect();
  return client;
}

// 1. How many can come in at all?
const guests: pg.Client[] = [];
let refused: string | null = null;
//@ Open connections until the server says no.
while (refused === null) {
  try {
    guests.push(await connect());
  } catch (e) {
    refused = (e as Error).message;
  }
}
console.log(`${guests.length} connections were opened, the next one: ${refused}`);
for (const guest of guests) await guest.end();
await sleep(500);

// 2. A pool. Ten connections that are lent out and given back.
class Pool {
  //@ The whole pool is a list of free connections and a line of those who wait.
  private readonly free: pg.Client[] = [];
  private readonly waiting: ((c: pg.Client) => void)[] = [];

  static async open(size: number): Promise<Pool> {
    const pool = new Pool();
    for (let i = 0; i < size; i++) pool.free.push(await connect());
    return pool;
  }

  async run(sql: string): Promise<string> {
    //@ Waiting happens here, in an orderly line, and not inside the database.
    const c = this.free.pop() ?? await new Promise<pg.Client>(resolve => this.waiting.push(resolve));
    try {
      return await first(c, sql);
    } finally {
      const next = this.waiting.shift();
      if (next) next(c);
      else this.free.push(c);
    }
  }

  async close(): Promise<void> {
    for (const c of this.free) await c.end();
  }
}

/** The first value of the first row. */
async function first(c: pg.Client, sql: string): Promise<string> {
  const { rows } = await c.query({ text: sql, rowMode: "array" });
  return String(rows[0][0]);
}

async function fresh(sql: string): Promise<string> {
  const c = await connect();
  try {
    return await first(c, sql);
  } finally {
    await c.end();
  }
}

async function measure(work: (sql: string) => Promise<string>, n: number): Promise<number> {
  const began = performance.now();
  for (let i = 0; i < n; i++) await work("SELECT 1");
  return (performance.now() - began) / n;
}

const pool = await Pool.open(10);
const slow = await measure(fresh, 100), fast = await measure(sql => pool.run(sql), 100);
console.log("SELECT 1 with a new connection takes at least 5 times as long as with one from the pool:", slow > 5 * fast);

// 3. 400 clients at the same moment, ten connections
const answers = await Promise.all(Array.from({ length: 400 }, () => pool.run("SELECT pg_backend_pid()")));
console.log(`${answers.length} clients were served by at most ten processes of Postgres:`, new Set(answers).size <= 10);

// 4. What the next client finds in a shared connection
const one = await Pool.open(1);
console.log("client B before:            ", await one.run("SHOW statement_timeout"));
//@ The third argument false means for the whole session.
await one.run("SELECT set_config('statement_timeout', '50ms', false)");  // client A changes the session
console.log("client B after client A:    ", await one.run("SHOW statement_timeout"));
await one.run("SELECT set_config('statement_timeout', '0', false)");
//@ And true means only until the end of the transaction, like SET LOCAL.
await one.run("SELECT set_config('statement_timeout', '50ms', true)");  // true: only for this transaction
console.log("with a setting that is local:", await one.run("SHOW statement_timeout"));
await pool.close();
await one.close();
