//@note Node.js makes a UUID of version 4 with randomUUID, and version 7 is built from 16 random bytes here. The package pg sends 1,000 rows in one INSERT: two lists go to Postgres, and unnest turns them into rows.
//@varies The random numbers are others in each run, so the examples and the counts for v4 differ a little. A plain INSERT also writes more log than COPY.
// The same 200,000 rows with a random key and with a key that begins with the time.
import { randomBytes, randomUUID } from "node:crypto";
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
const ROWS = 200_000;

/** RFC 9562: 48 bits of time, 4 bits version, 12 random bits, 2 bits variant, 62 random bits. */
function v7(ms: number): string {
  //@ The layout from the standard: time, version, 12 random bits, variant, 62 random bits.
  const bytes = randomBytes(16);
  bytes.writeUIntBE(ms, 0, 6);
  bytes[6] = 0x70 | (bytes[6] & 0x0f);
  bytes[8] = 0x80 | (bytes[8] & 0x3f);
  return bytes.toString("hex").replace(/^(.{8})(.{4})(.{4})(.{4})/, "$1-$2-$3-$4-");
}

/** The first value of the first row. */
async function one(sql: string, values: unknown[] = []): Promise<any> {
  const answer = await db.query({ text: sql, values, rowMode: "array" });
  return answer.rows[0][0];
}

console.log("example v4:", randomUUID());
console.log("example v7:", v7(1_765_000_000_000), "and one second later", v7(1_765_000_001_000).slice(0, 13) + "...");
console.log();
console.log("key    index   rows per page   pages touched by the last 1,000 rows   log written");
for (const name of ["v4", "v7"]) {
  await db.query(`CREATE TABLE ${name} (id uuid PRIMARY KEY, n int)`);
  const start = await one("SELECT pg_current_wal_lsn()");
  for (let part = 0; part < ROWS; part += 1000) {
    const numbers = Array.from({ length: 1000 }, (_, i) => part + i);
    const ids = numbers.map(n => (name === "v4" ? randomUUID() : v7(1_765_000_000_000 + n)));
    //@ One command brings 1,000 rows into Postgres.
    await db.query(`INSERT INTO ${name} SELECT * FROM unnest($1::uuid[], $2::int[])`, [ids, numbers]);
  }
  const log: number = await one("SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), $1)::float8", [start]);
  const size: number = await one(`SELECT pg_relation_size('${name}_pkey')::float8`);
  //@ An official extension that lets us look into the pages of an index.
  await db.query("CREATE EXTENSION IF NOT EXISTS pageinspect");
  const pages = Math.floor(size / 8192);
  //@ All entries of one page. We count the pages in which one of the last 1,000 rows is found.
  const touched: number = await one(`
    WITH leaf AS (SELECT p, (bt_page_stats('${name}_pkey', p)).type AS t FROM generate_series(1, ${pages - 1}) p)
    SELECT count(DISTINCT p)::int FROM leaf, LATERAL bt_page_items('${name}_pkey', p) i
    WHERE t = 'l' AND i.htid IN (SELECT ctid FROM ${name} WHERE n >= ${ROWS - 1000})`);
  const megabytes = (bytes: number, digits: number, width: number) => (bytes / 1e6).toFixed(digits).padStart(width) + " MB";
  const perPage = (ROWS / pages).toFixed(0).padStart(10);
  console.log(`${name}   ${megabytes(size, 1, 5)}  ${perPage}   ${String(touched).padStart(17)} of ${String(pages).padStart(4)}   ${megabytes(log, 0, 18)}`);
}
await db.end();
