// 3.7 Databases at scale
// Program "vacuum" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node vacuum.ts (Node.js 22.18 or newer).

import pg from "pg";

const URL = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const db = new pg.Client({ connectionString: URL });
await db.connect();
await db.query("CREATE TABLE stock (id int PRIMARY KEY, amount int, note text) WITH (autovacuum_enabled = off)");
await db.query("INSERT INTO stock SELECT i, 0, repeat('x', 80) FROM generate_series(1, 100000) i");

async function look(what: string): Promise<void> {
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
await lunch.query("BEGIN ISOLATION LEVEL REPEATABLE READ");
await lunch.query("SELECT 1");
for (let i = 0; i < 5; i++) {
  await changeAll();
  await db.query("VACUUM stock");
}
await look("five times more, with an open transaction elsewhere");
const { rows } = await db.query(`SELECT state, now() - xact_start > interval '0' AS open FROM pg_stat_activity
  WHERE backend_xmin IS NOT NULL AND pid <> pg_backend_pid()`);
console.log("who holds it back:", rows);
await lunch.end();

await db.query("VACUUM stock");
await look("transaction closed, VACUUM again");
await db.query("VACUUM FULL stock");
await look("VACUUM FULL writes a new, dense file");
await db.end();
