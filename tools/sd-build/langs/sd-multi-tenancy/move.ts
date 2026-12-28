//@note The package pg has no COPY of its own, so the rows travel as arrays, and unnest turns them into rows again. The shop is an async function with two connections of its own. It sells while the move waits for the database, so no thread is needed.
// A large customer moves from the shared database into one of its own, while people go on working.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

type Item = { tenant_id: number; id: number; stock: number };

const url = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const newUrl = Object.assign(new URL(url), { pathname: "/own_house" }).href;

async function connect(connectionString: string): Promise<pg.Client> {
  const client = new pg.Client({ connectionString });
  await client.connect();
  return client;
}

async function transaction<T>(client: pg.Client, work: () => Promise<T>): Promise<T> {
  await client.query("BEGIN");
  try {
    const result = await work();
    await client.query("COMMIT");
    return result;
  } catch (error) {
    await client.query("ROLLBACK");
    throw error;
  }
}

const old = await connect(url);
await old.query("DROP DATABASE IF EXISTS own_house WITH (FORCE)");
await old.query("CREATE DATABASE own_house");
const own = await connect(newUrl);
const TABLE = "CREATE TABLE item (tenant_id int, id int, stock int, PRIMARY KEY (tenant_id, id))";
await old.query(TABLE);
await own.query(TABLE);
await old.query(`
  INSERT INTO item SELECT t, n, 100 FROM generate_series(1, 3) t, generate_series(1, 20000) n;
  CREATE TABLE home (tenant_id int PRIMARY KEY, place text NOT NULL);
  INSERT INTO home VALUES (1, 'shared'), (2, 'shared'), (3, 'shared');
  CREATE TABLE touched (seq bigint GENERATED ALWAYS AS IDENTITY, tenant_id int, id int);
  CREATE FUNCTION note() RETURNS trigger LANGUAGE plpgsql AS $$
  BEGIN INSERT INTO touched (tenant_id, id) VALUES (COALESCE(NEW.tenant_id, OLD.tenant_id), COALESCE(NEW.id, OLD.id)); RETURN NULL; END $$;
  //@ The slips. They are written from the start, before the first row is copied.
  CREATE TRIGGER note AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION note();
`);

let stop = false, sold = 0, slowest = 0;
const SELL = "UPDATE item SET stock = stock - 1 WHERE tenant_id = 2 AND id = $1";

async function shop(): Promise<void> {                          // the application: sells one piece after another
  const a = await connect(url), b = await connect(newUrl);
  for (let n = 1; !stop; n = n % 20_000 + 1) {
    const start = performance.now();
    const place = await transaction(a, async () => {            // FOR SHARE: nobody can move the home during this sale
      //@ Each sale holds the address of the customer while it runs. Many sales can do this at the same time.
      const { rows } = await a.query<{ place: string }>("SELECT place FROM home WHERE tenant_id = 2 FOR SHARE");
      if (rows[0].place === "shared") await a.query(SELL, [n]);
      return rows[0].place;
    });
    if (place === "own") await b.query(SELL, [n]);
    sold++;
    slowest = Math.max(slowest, performance.now() - start);
  }
  await a.end();
  await b.end();
}

async function insert(items: Item[]): Promise<void> {
  await own.query("INSERT INTO item SELECT 2, * FROM unnest($1::int[], $2::int[])", [items.map((i) => i.id), items.map((i) => i.stock)]);
}

/** Bring every touched row to its present state. The old side is inside a transaction. */
async function catchUp(): Promise<number> {
  //@ Take the slips and remove them. Those of sales that are still running are not visible yet and come in the next round.
  const touched = await old.query<{ id: number }>("DELETE FROM touched WHERE tenant_id = 2 RETURNING id");
  const ids = touched.rows.map((row) => row.id);
  const { rows } = await old.query<Item>("SELECT * FROM item WHERE tenant_id = 2 AND id = ANY($1)", [ids]);
  await transaction(own, async () => {
    await own.query("DELETE FROM item WHERE tenant_id = 2 AND id = ANY($1)", [ids]);
    await insert(rows);
  });
  return ids.length;
}

async function sums(db: pg.Client) {
  //@ Number, sum and a fingerprint of all rows.
  const sql = "SELECT count(*) AS rows, sum(stock) AS stock, sum(hashint8(id::bigint * 1000 + stock)) AS print FROM item WHERE tenant_id = 2";
  const { rows } = await db.query<{ rows: string; stock: string; print: string }>(sql);
  return rows[0];
}

const worker = shop();
let last = 0, copied = 0;
while (true) {                                                  // 1. copy in small pieces
  //@ Small pieces with a cursor, as in the chapter on API styles.
  const { rows } = await old.query<Item>("SELECT * FROM item WHERE tenant_id = 2 AND id > $1 ORDER BY id LIMIT 2000", [last]);
  if (rows.length === 0) break;
  await insert(rows);
  last = rows[rows.length - 1].id;
  copied += rows.length;
  await sleep(50);
}
console.log("1 copied", copied.toLocaleString("en"), "rows, and meanwhile the shop went on selling:", sold > 100);

let rounds = 0;
while (await transaction(old, catchUp) > 20 && rounds < 50) rounds++;      // 2. catch up until almost nothing is left
console.log("2 caught up, the rest is small:", rounds < 50);

await transaction(old, async () => {                            // 3. close the door for a moment
  //@ The locked door. It waits until all running sales are finished, and new ones wait outside.
  await old.query("SELECT 1 FROM home WHERE tenant_id = 2 FOR UPDATE");
  await catchUp();
  const [a, b] = [await sums(old), await sums(own)];
  const equal = a.rows === b.rows && a.stock === b.stock && a.print === b.print;
  console.log("3 both sides equal:", equal);
  //@ Only equal sides allow the switch. Otherwise the door opens again at the old place.
  if (equal) await old.query("UPDATE home SET place = 'own' WHERE tenant_id = 2");
});
const before = sold;
await sleep(500);
stop = true;
await worker;
console.log("4 the shop sells in the new house:", sold > before);
console.log("  sold pieces missing in the books:", sold - (2_000_000 - Number((await sums(own)).stock)));
console.log("  slowest sale under half a second:", slowest < 500);
const others = await old.query<{ n: number }>("SELECT count(*)::int AS n FROM item WHERE tenant_id <> 2");
console.log("  the other customers did not move:", others.rows[0].n, "rows");
console.log("5 days later, remove the old copy: ", (await old.query("DELETE FROM item WHERE tenant_id = 2")).rowCount, "rows");
await own.end();
await old.query("DROP DATABASE own_house WITH (FORCE)");
await old.end();
