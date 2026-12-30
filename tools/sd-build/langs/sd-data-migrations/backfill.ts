//@note The four customers are async functions that run side by side in one thread. While the job waits for the database, they go on.
// Filling a new column in 500,000 rows, first in one go and then in portions, while customers keep writing.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const db = new pg.Client({ connectionString });
await db.connect();
const ROWS = 500_000;

async function fresh(): Promise<void> {
  await db.query("DROP TABLE IF EXISTS person");
  await db.query("CREATE TABLE person (id int PRIMARY KEY, name text, visits int DEFAULT 0, full_name text)");
  await db.query("INSERT INTO person (id, name) SELECT n, 'person ' || n FROM generate_series(1, $1::int) n", [ROWS]);
  await db.query("VACUUM ANALYZE person");
}

async function inOneGo(): Promise<void> {
  await db.query("UPDATE person SET full_name = name WHERE full_name IS NULL");
}

async function inPortions(size = 2000): Promise<void> {
  //@ Where we are. If the job dies, it goes on from here.
  let last = 0;                                                 // the bookmark. A real job saves it in a table
  while (true) {
    const { rows } = await db.query<{ last: number | null }>(`
      //@ The next portion after the bookmark. This never becomes slower, unlike OFFSET.
      WITH part AS (SELECT id FROM person WHERE id > $1 ORDER BY id LIMIT $2),
           done AS (UPDATE person p SET full_name = p.name FROM part
                    //@ Whoever already has a value keeps it. So the job may also run twice.
                    WHERE p.id = part.id AND p.full_name IS NULL)
      SELECT max(id) AS last FROM part`, [last, size]);
    if (rows[0].last === null) return;
    last = rows[0].last;
    //@ The brake. A real job looks at the delay of the reading copies here.
    await sleep(5);                                             // breathe: the others want the disk too
  }
}

let open = false;                                               // the customers go on as long as this is true

/** Changes random rows and returns the longest time that it had to wait. */
async function customer(): Promise<number> {
  const mine = new pg.Client({ connectionString });
  await mine.connect();
  let longest = 0;
  while (open) {
    const id = 1 + Math.floor(Math.random() * ROWS);
    const start = performance.now();
    await mine.query("UPDATE person SET visits = visits + 1 WHERE id = $1", [id]);
    longest = Math.max(longest, performance.now() - start);
    await sleep(2);
  }
  await mine.end();
  return longest;
}

for (const [title, job] of [["in one go  ", inOneGo], ["in portions", inPortions]] as const) {
  await fresh();
  open = true;
  const crowd = Array.from({ length: 4 }, customer);
  const start = performance.now();
  await job();
  const took = (performance.now() - start) / 1000;
  open = false;
  const longest = Math.round(Math.max(...(await Promise.all(crowd)))).toLocaleString("en-US");
  const left = await db.query("SELECT count(*) FROM person WHERE full_name IS NULL");
  console.log(`${title}: ${took.toFixed(1).padStart(4)} s, longest customer ${longest.padStart(6)} ms, `
    + `rows without a value ${left.rows[0].count}`);
}

async function show(title: string): Promise<void> {
  const { rows } = await db.query({ text: "SELECT name, full_name FROM person WHERE id = 7", rowMode: "array" });
  console.log(`   ${title}:`, JSON.stringify(rows[0]));
}

console.log("a copy that passes through the program");
await fresh();
//@ The value travels through the program. From now on it can become old.
const { rows: [{ name }] } = await db.query("SELECT name FROM person WHERE id = 7");   // 1. the job reads the old value
await db.query("UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7");   // 2. a customer changes both
await db.query("UPDATE person SET full_name = $1 WHERE id = 7", [name]);              // 3. the job writes what it read
await show("no condition    ");
await db.query("UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7");
//@ The condition is checked at the moment of writing.
await db.query("UPDATE person SET full_name = $1 WHERE id = 7 AND full_name IS NULL", [name]);
await show("only if empty   ");
await db.end();
