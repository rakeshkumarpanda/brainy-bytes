// 4.2 Time, order and unique ids
// Program "uuids" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node uuids.ts (Node.js 22.18 or newer).

// The same 200,000 rows with a random key and with a key that begins with the time.
import { randomBytes, randomUUID } from "node:crypto";
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
const ROWS = 200_000;

/** RFC 9562: 48 bits of time, 4 bits version, 12 random bits, 2 bits variant, 62 random bits. */
function v7(ms: number): string {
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
    await db.query(`INSERT INTO ${name} SELECT * FROM unnest($1::uuid[], $2::int[])`, [ids, numbers]);
  }
  const log: number = await one("SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), $1)::float8", [start]);
  const size: number = await one(`SELECT pg_relation_size('${name}_pkey')::float8`);
  await db.query("CREATE EXTENSION IF NOT EXISTS pageinspect");
  const pages = Math.floor(size / 8192);
  const touched: number = await one(`
    WITH leaf AS (SELECT p, (bt_page_stats('${name}_pkey', p)).type AS t FROM generate_series(1, ${pages - 1}) p)
    SELECT count(DISTINCT p)::int FROM leaf, LATERAL bt_page_items('${name}_pkey', p) i
    WHERE t = 'l' AND i.htid IN (SELECT ctid FROM ${name} WHERE n >= ${ROWS - 1000})`);
  const megabytes = (bytes: number, digits: number, width: number) => (bytes / 1e6).toFixed(digits).padStart(width) + " MB";
  const perPage = (ROWS / pages).toFixed(0).padStart(10);
  console.log(`${name}   ${megabytes(size, 1, 5)}  ${perPage}   ${String(touched).padStart(17)} of ${String(pages).padStart(4)}   ${megabytes(log, 0, 18)}`);
}
await db.end();
