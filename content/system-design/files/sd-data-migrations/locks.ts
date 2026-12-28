// 7.4 Changing data while the system runs
// Program "locks" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node locks.ts (Node.js 22.18 or newer).

// A change that takes a millisecond, a slow report, and everybody who comes after them.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const db = new pg.Client({ connectionString });
  await db.connect();
  return db;
}

const main = await connect();
await main.query("CREATE TABLE account (id int PRIMARY KEY, rupees int)");
await main.query("INSERT INTO account SELECT n, 100 FROM generate_series(1, 1000) n");

async function report(seconds: number): Promise<void> {     // somebody reads the table in a long transaction
  const db = await connect();
  await db.query("BEGIN");
  await db.query("SELECT sum(rupees) FROM account");
  await sleep(seconds * 1000);                              // and still holds its harmless lock
  await db.query("COMMIT");
  await db.end();
}

async function ask(waits: number[]): Promise<void> {        // one short question on a connection of its own
  const db = await connect();
  const start = performance.now();
  await db.query("SELECT rupees FROM account WHERE id = 7");
  waits.push(performance.now() - start);
  await db.end();
}

/** Returns the number of tries. patience is the longest time in ms that we stand in the queue. */
async function change(column: string, patience: number): Promise<number> {
  await main.query(`SET lock_timeout = ${patience}`);
  for (let tries = 1; ; tries++) {
    try {
      await main.query(`ALTER TABLE account ADD COLUMN ${column} text`);
      return tries;
    } catch (error) {
      if ((error as pg.DatabaseError).code !== "55P03") throw error;
      await sleep(300);                                     // step out of the queue and let the others pass
    }
  }
}

async function queue(): Promise<void> {
  const db = await connect();
  const { rows } = await db.query(`SELECT mode, granted, count(*)::int AS n FROM pg_locks
                                   WHERE relation = 'account'::regclass GROUP BY 1, 2 ORDER BY 2 DESC, 1`);
  await db.end();
  for (const { mode, granted, n } of rows) {
    console.log(`      ${mode.padEnd(20)} ${granted ? "holds it" : "waits   "} ${n === 1 ? "1" : "many"}`);
  }
}

async function scene(title: string, column: string, busy: number, patience: number, look = false): Promise<void> {
  const waits: number[] = [], people: Promise<void>[] = [];
  const door = setInterval(() => people.push(ask(waits)), 20);
  if (busy) people.push(report(busy));
  await sleep(400);
  if (look) people.push(sleep(800).then(queue));
  const start = performance.now();
  const tries = await change(column, patience);
  const took = (performance.now() - start) / 1000;
  await sleep(200);
  clearInterval(door);
  await Promise.all(people);
  const longest = Math.max(...waits), slow = waits.filter(w => w > 100).length;
  console.log(`${title}: change took ${took.toFixed(1).padStart(4)} s in ${tries} tries, longest customer `
    + `${Math.round(longest).toLocaleString("en-US").padStart(5)} ms, waited over 0.1 s: ${slow}`);
}

await scene("quiet table           ", "a", 0, 0);
await scene("behind a report of 2 s", "b", 2, 0, true);
await scene("patience of 50 ms     ", "c", 2, 50);
await main.end();
