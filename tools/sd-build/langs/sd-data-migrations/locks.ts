//@note Every customer is an async function with a connection of its own. Nobody waits for them while they are under way, and Promise.all collects them at the end. When the lock does not come in time, the package pg throws an error with the code 55P03.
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
  //@ The question was answered long ago. The transaction is still open.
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
  //@ Zero means to wait for ever, and this is what Postgres does by itself.
  await main.query(`SET lock_timeout = ${patience}`);
  for (let tries = 1; ; tries++) {
    try {
      await main.query(`ALTER TABLE account ADD COLUMN ${column} text`);
      return tries;
    } catch (error) {
      //@ We did not get the lock in time. Nothing has happened to the table.
      if ((error as pg.DatabaseError).code !== "55P03") throw error;
      //@ Those who had to wait behind us can go on now.
      await sleep(300);                                     // step out of the queue and let the others pass
    }
  }
}

async function queue(): Promise<void> {
  const db = await connect();
  //@ Look into this list when everything stands still.
  const { rows } = await db.query(`SELECT mode, granted, count(*)::int AS n FROM pg_locks
                                   WHERE relation = 'account'::regclass GROUP BY 1, 2 ORDER BY 2 DESC, 1`);
  await db.end();
  for (const { mode, granted, n } of rows) {
    console.log(`      ${mode.padEnd(20)} ${granted ? "holds it" : "waits   "} ${n === 1 ? "1" : "many"}`);
  }
}

async function scene(title: string, column: string, busy: number, patience: number, look = false): Promise<void> {
  const waits: number[] = [], people: Promise<void>[] = [];
  //@ Fifty readers per second, a small shop.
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
