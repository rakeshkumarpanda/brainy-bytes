import pg from "pg";

const URL = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const db = new pg.Client({ connectionString: URL });
await db.connect();
//@ Only so that the automatic cleaning does not disturb the experiment. Never do this with a real table.
await db.query("CREATE TABLE stock (id int PRIMARY KEY, amount int, note text) WITH (autovacuum_enabled = off)");
await db.query("INSERT INTO stock SELECT i, 0, repeat('x', 80) FROM generate_series(1, 100000) i");

async function look(what: string): Promise<void> {
  //@ The size of the file, without the indexes.
  const { rows } = await db.query<{ mb: number }>("SELECT pg_relation_size('stock') / 1048576.0::float8 AS mb");
  console.log(`${what.padEnd(52)} ${rows[0].mb.toFixed(1).padStart(6)} MB`);
}

const changeAll = () => db.query("UPDATE stock SET amount = amount + 1");

await look("100,000 rows");
for (let i = 0; i < 3; i++) await changeAll();
await look("every row changed three times, no vacuum");
await db.query("VACUUM stock");
await look("after VACUUM");
for (let i = 0; i < 3; i++) {
  await changeAll();
  await db.query("VACUUM stock");
}
await look("changed three times more, VACUUM after each round");

// somebody opens a transaction, looks at something and goes to lunch
const lunch = new pg.Client({ connectionString: URL });
await lunch.connect();
//@ This level keeps one picture of the data for the whole transaction.
await lunch.query("BEGIN ISOLATION LEVEL REPEATABLE READ");
await lunch.query("SELECT 1");
for (let i = 0; i < 5; i++) {
  await changeAll();
  await db.query("VACUUM stock");
}
await look("five times more, with an open transaction elsewhere");
//@ Which session still holds back the cleaning.
const { rows } = await db.query(`SELECT state, now() - xact_start > interval '0' AS open FROM pg_stat_activity
  WHERE backend_xmin IS NOT NULL AND pid <> pg_backend_pid()`);
console.log("who holds it back:", rows);
await lunch.end();

await db.query("VACUUM stock");
await look("transaction closed, VACUUM again");
//@ Writes the table anew and locks it completely for this time.
await db.query("VACUUM FULL stock");
await look("VACUUM FULL writes a new, dense file");
await db.end();
