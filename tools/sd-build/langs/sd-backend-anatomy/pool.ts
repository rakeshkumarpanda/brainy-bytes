//@note The pool keeps two lists, the free connections and the requests that wait for one. The class Pool of the package pg does the same, and there the limit is called connectionTimeoutMillis. One thread serves all 60 requests, because every wait is an await.
// What a connection costs, and what the size of a pool really decides. On a real Postgres.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const conn = new pg.Client({ connectionString });
  await conn.connect();
  return conn;
}

class Pool {
  #free: pg.Client[] = [];
  #waiting: ((conn: pg.Client) => void)[] = [];

  static async open(size: number): Promise<Pool> {
    const pool = new Pool();
    pool.#free = await Promise.all(Array.from({ length: size }, connect));
    return pool;
  }

  #take(wait: number): Promise<pg.Client> {
    const conn = this.#free.pop();
    if (conn) return Promise.resolve(conn);
    //@ Whoever finds the shelf empty waits here. Without a limit it would wait for ever.
    return new Promise((resolve, reject) => {                     // stand in line, but not for ever
      const next = (given: pg.Client) => {
        clearTimeout(timer);
        resolve(given);
      };
      const timer = setTimeout(() => {
        this.#waiting = this.#waiting.filter((other) => other !== next);
        reject(new Error("no connection was free"));
      }, wait);
      this.#waiting.push(next);
    });
  }

  async run(work: (conn: pg.Client) => Promise<unknown>, wait = 5000): Promise<void> {
    const conn = await this.#take(wait);
    try {
      await work(conn);
    //@ The connection must go back, whatever happened. A connection that never returns is called a leak.
    } finally {
      const next = this.#waiting.shift();                         // give it back, also after an error
      if (next) next(conn);
      else this.#free.push(conn);
    }
  }

  async close(): Promise<void> {
    await Promise.all(this.#free.map((conn) => conn.end()));
  }
}

let start = performance.now();
for (let i = 0; i < 100; i++) {
  const conn = await connect();
  await conn.query("SELECT 1");
  await conn.end();
}
const fresh = performance.now() - start;

const single = await Pool.open(1);
start = performance.now();
for (let i = 0; i < 100; i++) await single.run((conn) => conn.query("SELECT 1"));
const kept = performance.now() - start;
await single.close();
console.log("100 queries, each with a new connection, are more than 10 times slower:", fresh > 10 * kept);

/** 60 requests arrive together. How long until the last one is done? */
async function crowd(size: number, job: (pool: Pool) => Promise<void>): Promise<string> {
  const pool = await Pool.open(size);
  const start = performance.now();
  await Promise.all(Array.from({ length: 60 }, () => job(pool)));
  const took = performance.now() - start;
  await pool.close();
  return (took / 1000).toFixed(1);
}

const query = (conn: pg.Client) => conn.query("SELECT pg_sleep(0.02)");           // a query of 20 ms

async function tidy(pool: Pool): Promise<void> {
  //@ Tidy: the query, then the connection goes back.
  await pool.run(query);
  //@ The slow talk happens without a connection.
  await sleep(80);                                                // talk to another service, without a connection
}

async function greedy(pool: Pool): Promise<void> {
  //@ Greedy: query and talk both happen while the connection is held.
  await pool.run(async (conn) => {
    await query(conn);
    await sleep(80);                                              // the same talk, with the connection in the hand
  });
}

for (const size of [2, 6, 20]) {
  console.log(`pool of ${String(size).padStart(2)}: tidy ${await crowd(size, tidy)} s, greedy ${await crowd(size, greedy)} s`);
}
