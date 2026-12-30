//@note The customer is an async function that goes on while the change waits for its answer. In Node a question that waits for the database does not stop the others.
// Thirteen changes on a table with a million rows, while one customer keeps writing. How long is the customer locked out?
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const connection = new pg.Client({ connectionString });
  await connection.connect();
  return connection;
}

const db = await connect();
await db.query("CREATE TABLE city (id int PRIMARY KEY)");
await db.query("INSERT INTO city SELECT generate_series(1, 100)");
await db.query("CREATE TABLE person (id int PRIMARY KEY, name varchar(40), city int, visits int)");
await db.query("INSERT INTO person SELECT n, 'person ' || n, n % 100 + 1, 0 FROM generate_series(1, 1000000) n");
await db.query("VACUUM ANALYZE person");

const STRENGTH = ["AccessExclusive", "Exclusive", "ShareRowExclusive", "Share", "ShareUpdateExclusive", "RowExclusive"];

let open = false;                                      // the customer goes on as long as this is true

//@ One person who writes the same row again and again and measures how long it takes.
async function customer(): Promise<number> {
  const mine = await connect();
  let longest = 0;
  while (open) {
    const start = performance.now();
    await mine.query("UPDATE person SET name = 'Asha' WHERE id = 7");
    longest = Math.max(longest, performance.now() - start);
    await sleep(2);
  }
  await mine.end();
  return longest;
}

/** Run it once in a transaction that is taken back, and look which lock it holds on the table. */
//@ We run the command once in a transaction, look into pg_locks, and take it back.
async function lock(sql: string): Promise<string> {
  await db.query("BEGIN");
  await db.query(sql);
  const { rows } = await db.query<{ mode: string }>(`SELECT mode FROM pg_locks WHERE pid = pg_backend_pid()
                                                     AND relation = 'person'::regclass`);
  await db.query("ROLLBACK");
  const held = rows.map(row => row.mode);
  return STRENGTH.find(m => held.includes(m + "Lock")) ?? "none";
}

async function fileOnDisk(): Promise<number> {
  //@ The name of the file on disk. If it changes, the table was written anew.
  const { rows } = await db.query("SELECT pg_relation_filenode('person') AS file");
  return rows[0].file;
}

const changes = [
  ["add a column with a fixed default    ", "ALTER TABLE person ADD COLUMN level int DEFAULT 1"],
  //@ Each row needs a value of its own, so there is no way around writing.
  ["add a column with a random default   ", "ALTER TABLE person ADD COLUMN code uuid DEFAULT gen_random_uuid()"],
  ["allow longer names, 40 to 80         ", "ALTER TABLE person ALTER COLUMN name TYPE varchar(80)"],
  ["int becomes bigint                   ", "ALTER TABLE person ALTER COLUMN visits TYPE bigint"],
  //@ Reads the whole table with the door shut.
  ["NOT NULL                             ", "ALTER TABLE person ALTER COLUMN visits SET NOT NULL"],
  //@ Check only what comes from now on, and leave the old rows for later.
  ["CHECK city IS NOT NULL, NOT VALID    ", "ALTER TABLE person ADD CONSTRAINT c1 CHECK (city IS NOT NULL) NOT VALID"],
  ["   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT c1"],
  ["   then NOT NULL, already proved     ", "ALTER TABLE person ALTER COLUMN city SET NOT NULL"],
  ["foreign key, checked at once         ", "ALTER TABLE person ADD CONSTRAINT f1 FOREIGN KEY (city) REFERENCES city"],
  ["foreign key, NOT VALID               ", "ALTER TABLE person ADD CONSTRAINT f2 FOREIGN KEY (city) REFERENCES city NOT VALID"],
  ["   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT f2"],
  ["CREATE INDEX                         ", "CREATE INDEX i1 ON person (name)"],
  //@ The only one that cannot run inside a transaction.
  ["CREATE INDEX CONCURRENTLY            ", "CREATE INDEX CONCURRENTLY i2 ON person (name)"],
];
console.log("change                                  lock                  new file  customer waited");
for (const [name, sql] of changes) {
  const mode = sql.includes("CONCURRENTLY") ? "ShareUpdateExclusive" : await lock(sql);
  open = true;
  const waited = customer();
  await sleep(100);
  const before = await fileOnDisk();
  await db.query(sql);
  const after = await fileOnDisk();
  await sleep(50);
  open = false;
  const longest = Math.round(await waited).toLocaleString("en-US").padStart(8);
  console.log(`${name}   ${mode.padEnd(20)}  ${before !== after ? "yes" : "no "}     ${longest} ms`);
}
await db.end();
