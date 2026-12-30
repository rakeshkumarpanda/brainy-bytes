// 1.5 The design interview method
// Program "schema" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node schema.ts (Node.js 22.18 or newer).

// The scan table of the parcel service in a real Postgres: a good key, a poor key, and the same scan sent twice.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("DROP TABLE IF EXISTS scan");
await db.query(`
  CREATE TABLE scan (
    parcel_id  bigint      NOT NULL,
    scanned_at timestamptz NOT NULL,
    event_id   bigint      NOT NULL,
    place      text        NOT NULL,
    status     text        NOT NULL
  )`);
await db.query(`
  INSERT INTO scan
  SELECT p, timestamptz '2026-12-01 08:00+00' + n * interval '3 hours', p * 100 + n, 'depot ' || n, 'moved'
  FROM generate_series(1, 12) n, generate_series(1, 20000) p`);
await db.query("ANALYZE scan");

const QUESTION = "SELECT scanned_at, place, status FROM scan WHERE parcel_id = 777 ORDER BY scanned_at DESC";

type Step = { "Actual Rows": number; "Shared Hit Blocks": number; "Shared Read Blocks": number };

async function look(label: string): Promise<void> {
  const answer = await db.query("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + QUESTION);
  const top: Step = answer.rows[0]["QUERY PLAN"][0].Plan;
  const pages = top["Shared Hit Blocks"] + top["Shared Read Blocks"];
  console.log(`${label.padEnd(28)} ${top["Actual Rows"]} rows found, ${pages.toLocaleString("en-US").padStart(5)} pages of 8 kB read`);
}

const count = await db.query("SELECT count(*) FROM scan");
console.log("rows in the table:", Number(count.rows[0].count).toLocaleString("en-US"));
await look("no key");
await db.query("ALTER TABLE scan ADD PRIMARY KEY (event_id)");
await look("key on event_id");
await db.query("ALTER TABLE scan DROP CONSTRAINT scan_pkey");
await db.query("ALTER TABLE scan ADD PRIMARY KEY (parcel_id, scanned_at, event_id)");
await look("key starts with parcel_id");

for (const attempt of [1, 2]) {
  const done = await db.query(`
    INSERT INTO scan VALUES (777, '2026-12-03 09:00+00', 77799, 'depot 13', 'delivered')
    ON CONFLICT DO NOTHING`);
  console.log(`attempt ${attempt} to store event 77799: ${done.rowCount} row added`);
}
await db.end();
