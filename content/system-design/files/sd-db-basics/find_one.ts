// 3.1 Database basics for design
// Program "find_one" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node find_one.ts (Node.js 22.18 or newer).

// Find one customer among a million, first without an index on the email, then with one.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("SET max_parallel_workers_per_gather = 0");       // one worker, so the plan is easy to read
await db.query("CREATE TABLE customer (id bigint PRIMARY KEY, email text NOT NULL, city text NOT NULL)");
await db.query(`INSERT INTO customer
                SELECT n, 'user' || n || '@shop.example', 'city ' || n % 500 FROM generate_series(1, 1000000) AS n`);
await db.query("VACUUM ANALYZE customer");

async function pagesRead(sql: string): Promise<[string, number]> {
  const answer = await db.query("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql);
  const plan = answer.rows[0]["QUERY PLAN"][0].Plan;
  return [plan["Node Type"], plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]];
}

async function tablePages(name: string): Promise<number> {
  const answer = await db.query("SELECT pg_relation_size($1) / 8192 AS pages", [name]);
  return Number(answer.rows[0].pages);
}

const show = (n: number) => n.toLocaleString("en-US");
const query = "SELECT * FROM customer WHERE email = 'user777777@shop.example'";
console.log(`the table has 1,000,000 rows in ${show(await tablePages("customer"))} pages of 8 KB`);
const [scan, scanPages] = await pagesRead(query);
console.log(`without an index:  ${scan}, ${show(scanPages)} pages read`);

await db.query("CREATE UNIQUE INDEX customer_email ON customer (email)");
const [lookup, lookupPages] = await pagesRead(query);
console.log(`with an index:     ${lookup}, ${show(lookupPages)} pages read`);

await db.query("CREATE EXTENSION pageinspect");                  // lets us look inside the index
const { root, level } = (await db.query("SELECT root, level FROM bt_metap('customer_email')")).rows[0];
console.log(`the index has ${show(await tablePages("customer_email"))} pages in ${Number(level) + 1} levels`);
const items = await db.query("SELECT count(*) FROM bt_page_items('customer_email', $1)", [root]);
console.log("entries in the root page:", items.rows[0].count);
for (const where of ["email LIKE '%777777%'", "upper(email) = 'USER777777@SHOP.EXAMPLE'"]) {
  const [step] = await pagesRead("SELECT * FROM customer WHERE " + where);
  console.log("cannot use it:", where, "->", step);
}
await db.end();
