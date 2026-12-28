// 3.3 Logs, LSM trees and B-trees
// Program "random_keys" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node random_keys.ts (Node.js 22.18 or newer).

// The same 280,000 rows with keys that grow, and with random keys. We compare the size of the index and the log.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE EXTENSION pgstattuple");                   // reports how full the pages of an index are
await db.query("CREATE TABLE growing (id bigint PRIMARY KEY, note text)");
await db.query("CREATE TABLE random  (id bigint PRIMARY KEY, note text)");
const fill = {
  growing: "INSERT INTO growing SELECT n, 'x' FROM generate_series($1::bigint, $2::bigint) n",
  // multiplying by a large odd number scatters the keys over the whole range and repeats none of them
  random: "INSERT INTO random SELECT (n * 2654435761) % 4294967296, 'x' FROM generate_series($1::bigint, $2::bigint) n",
};

for (const [table, sql] of Object.entries(fill)) {
  let log = 0;
  await db.query("CHECKPOINT");
  for (let part = 0; part < 14; part++) {                         // fourteen portions of 20,000 rows
    const { before } = (await db.query("SELECT pg_current_wal_insert_lsn() AS before")).rows[0];
    await db.query(sql, [part * 20000 + 1, part * 20000 + 20000]);
    const { bytes } = (await db.query("SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), $1) AS bytes", [before])).rows[0];
    log += Number(bytes);
    await db.query("CHECKPOINT");
  }
  const index = (await db.query("SELECT leaf_pages, avg_leaf_density FROM pgstatindex($1)", [table + "_pkey"])).rows[0];
  const pages = Number(index.leaf_pages).toLocaleString("en-US").padStart(5);
  const megabytes = (log / 1e6).toFixed(0).padStart(5);
  console.log(`${table.padEnd(8)} keys: index has ${pages} leaf pages, ${index.avg_leaf_density.toFixed(0)}% full, log written ${megabytes} MB`);
}
await db.end();
