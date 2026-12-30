// 3.2 Choosing a data model
// Program "metrics" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node metrics.ts (Node.js 22.18 or newer).

// One day of measurements of 100 sensors, one point every 10 seconds, in Postgres.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("SET max_parallel_workers_per_gather = 0");
await db.query(`CREATE TABLE point (at timestamptz NOT NULL, sensor integer NOT NULL, celsius real NOT NULL)
                PARTITION BY RANGE (at)`);
for (let h = 0; h < 24; h++) {                               // one partition for each hour
  await db.query(`CREATE TABLE point_${String(h).padStart(2, "0")} PARTITION OF point
                  FOR VALUES FROM ('2026-12-01 00:00+00'::timestamptz + interval '${h} hours')
                  TO ('2026-12-01 00:00+00'::timestamptz + interval '${h + 1} hours')`);
}
await db.query(`INSERT INTO point SELECT t, s, 20 + s % 10 + extract(hour FROM t AT TIME ZONE 'UTC') / 4
                FROM generate_series('2026-12-01 00:00+00'::timestamptz, '2026-12-01 23:59:50+00', interval '10 seconds') t,
                     generate_series(1, 100) s`);
await db.query("VACUUM ANALYZE point");

/** The first value of the first row. */
async function one(sql: string) {
  const answer = await db.query({ text: sql, rowMode: "array" });
  return answer.rows[0][0];
}

const show = (n: number) => n.toLocaleString("en-US");
const megabytes = (bytes: number) => (bytes / 1e6).toFixed(0);
const rows = Number(await one("SELECT count(*) FROM point"));
const size = Number(await one("SELECT sum(pg_relation_size(inhrelid)) FROM pg_inherits WHERE inhparent = 'point'::regclass"));
console.log(`raw points: ${show(rows)} rows, ${megabytes(size)} MB, ${(size / rows).toFixed(0)} bytes for each point`);

const [{ Plan: plan }] = await one(`EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT avg(celsius) FROM point
                                    WHERE at >= '2026-12-01 22:00+00' AND at < '2026-12-01 23:00+00' AND sensor = 7`);
const pages = plan["Shared Hit Blocks"] + plan["Shared Read Blocks"];
console.log(`one hour of one sensor: ${show(pages)} of ${show(size / 8192)} pages, the other hours are skipped`);

await db.query(`CREATE TABLE per_minute AS SELECT date_trunc('minute', at) AS minute, sensor, count(*) AS n,
                min(celsius) AS low, max(celsius) AS high, sum(celsius) AS total FROM point GROUP BY 1, 2`);
const rows2 = Number(await one("SELECT count(*) FROM per_minute"));
const size2 = Number(await one("SELECT pg_relation_size('per_minute')"));
console.log(`one row per minute: ${show(rows2)} rows, ${megabytes(size2)} MB`);

const a = await one("SELECT avg(celsius)::numeric(8,4) FROM point WHERE sensor = 7");
const b = await one("SELECT (sum(total) / sum(n))::numeric(8,4) FROM per_minute WHERE sensor = 7");
console.log(`average of the day for sensor 7: ${a} from the raw points, ${b} from the minutes`);

await db.query("DROP TABLE point_00");                       // retention: the oldest hour goes at once
console.log(`after dropping the first hour: ${show(Number(await one("SELECT count(*) FROM point")))} rows`);
await db.end();
