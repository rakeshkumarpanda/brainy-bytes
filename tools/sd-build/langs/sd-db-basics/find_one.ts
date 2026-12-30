//@note The package pg turns the JSON answer of EXPLAIN into an object by itself. It gives a bigint as text, because a bigint can be larger than a number of JavaScript can hold exactly, so Number(...) stands around some values.
// Find one customer among a million, first without an index on the email, then with one.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
//@ By default Postgres may use several workers for a large scan. One is easier to read.
await db.query("SET max_parallel_workers_per_gather = 0");       // one worker, so the plan is easy to read
await db.query("CREATE TABLE customer (id bigint PRIMARY KEY, email text NOT NULL, city text NOT NULL)");
//@ generate_series produces the numbers from 1 to a million, and each becomes a customer.
await db.query(`INSERT INTO customer
                SELECT n, 'user' || n || '@shop.example', 'city ' || n % 500 FROM generate_series(1, 1000000) AS n`);
//@ VACUUM ANALYZE tidies up and collects statistics about the table.
await db.query("VACUUM ANALYZE customer");

async function pagesRead(sql: string): Promise<[string, number]> {
  //@ EXPLAIN with ANALYZE runs the query and reports what happened. BUFFERS adds the number of pages.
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

//@ One line creates the index. UNIQUE also forbids a second customer with the same address.
await db.query("CREATE UNIQUE INDEX customer_email ON customer (email)");
const [lookup, lookupPages] = await pagesRead(query);
console.log(`with an index:     ${lookup}, ${show(lookupPages)} pages read`);

//@ pageinspect is an extension that ships with Postgres and shows the inside of pages.
await db.query("CREATE EXTENSION pageinspect");                  // lets us look inside the index
const { root, level } = (await db.query("SELECT root, level FROM bt_metap('customer_email')")).rows[0];
console.log(`the index has ${show(await tablePages("customer_email"))} pages in ${Number(level) + 1} levels`);
const items = await db.query("SELECT count(*) FROM bt_page_items('customer_email', $1)", [root]);
console.log("entries in the root page:", items.rows[0].count);
//@ Two conditions that ask about the email in a way that the index cannot answer.
for (const where of ["email LIKE '%777777%'", "upper(email) = 'USER777777@SHOP.EXAMPLE'"]) {
  const [step] = await pagesRead("SELECT * FROM customer WHERE " + where);
  console.log("cannot use it:", where, "->", step);
}
await db.end();
