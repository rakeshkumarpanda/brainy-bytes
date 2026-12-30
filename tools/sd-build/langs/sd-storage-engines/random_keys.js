//@note The database does the work, and the program compares two positions of the write ahead log. The type of a position is pg_lsn, which the package pg hands over as text.
// The same 280,000 rows with keys that grow, and with random keys. We compare the size of the index and the log.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
//@ A small addition that comes with Postgres and looks into the pages of an index.
await db.query("CREATE EXTENSION pgstattuple");                   // reports how full the pages of an index are
await db.query("CREATE TABLE growing (id bigint PRIMARY KEY, note text)");
await db.query("CREATE TABLE random  (id bigint PRIMARY KEY, note text)");
const fill = {
  growing: "INSERT INTO growing SELECT n, 'x' FROM generate_series($1::bigint, $2::bigint) n",
  // multiplying by a large odd number scatters the keys over the whole range and repeats none of them
  //@ Scattered keys without repetition. A real UUID would be twice as long and would make the difference larger.
  random: "INSERT INTO random SELECT (n * 2654435761) % 4294967296, 'x' FROM generate_series($1::bigint, $2::bigint) n",
};

for (const [table, sql] of Object.entries(fill)) {
  let log = 0;
  //@ We play a server that runs for a long time and makes a checkpoint now and then.
  await db.query("CHECKPOINT");
  for (let part = 0; part < 14; part++) {                         // fourteen portions of 20,000 rows
    //@ The position in the write ahead log. The difference between two positions is the amount written.
    const { before } = (await db.query("SELECT pg_current_wal_insert_lsn() AS before")).rows[0];
    await db.query(sql, [part * 20000 + 1, part * 20000 + 20000]);
    const { bytes } = (await db.query("SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), $1) AS bytes", [before])).rows[0];
    log += Number(bytes);
    await db.query("CHECKPOINT");
  }
  //@ How many leaf pages there are and how full they are.
  const index = (await db.query("SELECT leaf_pages, avg_leaf_density FROM pgstatindex($1)", [table + "_pkey"])).rows[0];
  const pages = Number(index.leaf_pages).toLocaleString("en-US").padStart(5);
  const megabytes = (log / 1e6).toFixed(0).padStart(5);
  console.log(`${table.padEnd(8)} keys: index has ${pages} leaf pages, ${index.avg_leaf_density.toFixed(0)}% full, log written ${megabytes} MB`);
}
await db.end();
