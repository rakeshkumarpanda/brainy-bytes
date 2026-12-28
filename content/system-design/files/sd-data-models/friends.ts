// 3.2 Choosing a data model
// Program "friends" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node friends.ts (Node.js 22.18 or newer).

// Friends of friends in Postgres: a table of edges and a query that calls itself.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE knows (a bigint, b bigint, PRIMARY KEY (a, b))");
const people = 100000, friends = 20;
// everybody gets 20 friends, spread over the whole network by a simple formula
await db.query(`INSERT INTO knows SELECT p, (p * 31 + k * 7919 + p * k) % $1::int + 1
                FROM generate_series(1, $1::int) p, generate_series(1, $2::int) k ON CONFLICT DO NOTHING`, [people, friends]);
await db.query("VACUUM ANALYZE knows");

const walk = (depth: number) => `
WITH RECURSIVE reach (person, hops) AS (
    SELECT 1::bigint, 0
  UNION                                     -- UNION drops duplicates, so a pair is followed once
    SELECT k.b, r.hops + 1 FROM reach r JOIN knows k ON k.a = r.person WHERE r.hops < ${depth}
)
SELECT count(DISTINCT person) - 1 AS found FROM reach`;

const show = (n: number, width: number) => n.toLocaleString("en-US").padStart(width);
for (const depth of [1, 2, 3, 4]) {
  const plan = (await db.query("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + walk(depth))).rows[0]["QUERY PLAN"][0].Plan;
  const { found } = (await db.query(walk(depth))).rows[0];
  const pages = plan["Shared Hit Blocks"] + plan["Shared Read Blocks"];
  console.log(`up to ${depth} hops: ${show(Number(found), 7)} people reached, ${show(pages, 9)} page reads`);
}
await db.end();
