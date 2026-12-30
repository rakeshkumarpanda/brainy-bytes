// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "pages" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node pages.ts (Node.js 22.18 or newer).

// Two ways to turn pages over the same 200,000 orders in a real Postgres.
import pg from "pg";

pg.types.setTypeParser(pg.types.builtins.INT8, Number);
const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE orders (id bigint PRIMARY KEY, placed timestamptz NOT NULL, cups int NOT NULL)");
await db.query(`INSERT INTO orders SELECT g, timestamptz '2026-01-01' + (g / 3) * interval '1 second', g % 9 + 1
                FROM generate_series(1, 200000) g`);          // three orders share each second
await db.query("CREATE INDEX newest ON orders (placed DESC, id DESC)");
await db.query("VACUUM ANALYZE orders");

type Row = { id: number; placed: Date };

async function query(sql: string, args: unknown[]): Promise<Row[]> {
  return (await db.query<Row>(sql, args)).rows;
}

const ids = (rows: Row[]) => rows.map((row) => row.id);

async function blocks(sql: string, args: unknown[]): Promise<number> {        // pages of 8 kB that Postgres had to look at
  const answer = await db.query("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql, args);
  const plan = answer.rows[0]["QUERY PLAN"][0].Plan;
  return plan["Shared Hit Blocks"] + plan["Shared Read Blocks"];
}

const OFFSET = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT $1 OFFSET $2";
const FIRST = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT $1";
const AFTER = "SELECT id, placed FROM orders WHERE (placed, id) < ($1, $2) ORDER BY placed DESC, id DESC LIMIT $3";

function encode(row: Row): string {                            // the cursor: where the last page stopped
  return Buffer.from(JSON.stringify([row.placed.toISOString(), row.id])).toString("base64url");
}

function decode(cursor: string): string {
  return Buffer.from(cursor, "base64url").toString();
}

async function page(size: number, cursor: string | null = null): Promise<[number[], string | null]> {
  let rows: Row[];
  if (cursor === null) {
    rows = await query(FIRST, [size + 1]);
  } else {
    const [placed, id] = JSON.parse(decode(cursor));
    rows = await query(AFTER, [placed, id, size + 1]);
  }
  const more = rows.length > size;
  rows = rows.slice(0, size);
  return [ids(rows), more ? encode(rows[size - 1]) : null];
}

const number = (n: number, width: number) => n.toLocaleString("en-US").padStart(width);

console.log("blocks read for a page of 20 orders");
for (const deep of [0, 1000, 10_000, 100_000]) {
  const [row] = await query(OFFSET, [1, deep]);
  const offset = number(await blocks(OFFSET, [20, deep]), 5);
  const cursor = number(await blocks(AFTER, [row.placed, row.id, 20]), 3);
  console.log(`  after ${number(deep, 7)} orders: offset ${offset}   cursor ${cursor}`);
}

const list = (ids: number[]) => `[${ids.join(", ")}]`;

console.log("a reader turns the page while 2 new orders arrive");
const first = ids(await query(OFFSET, [4, 0]));
const [firstIds, bookmark] = await page(4);
await db.query("INSERT INTO orders VALUES (200001, '2026-02-01', 1), (200002, '2026-02-01', 1)");
console.log("  offset: page 1", list(first), " page 2", list(ids(await query(OFFSET, [4, 4]))));
console.log("  cursor: page 1", list(firstIds), " page 2", list((await page(4, bookmark))[0]));
console.log("  the cursor looks like", bookmark);
console.log("  and means            ", decode(bookmark!));

const seen: number[] = [];
let pages = 0;
let cursor: string | null = null;
do {
  const [more, next]: [number[], string | null] = await page(5000, cursor);
  seen.push(...more);
  pages += 1;
  cursor = next;
} while (cursor !== null);
const once = seen.length === 200_002 && new Set(seen).size === seen.length;
console.log(`walked ${pages} pages, ${number(seen.length, 0)} orders, each once: ${once}`);
await db.end();
