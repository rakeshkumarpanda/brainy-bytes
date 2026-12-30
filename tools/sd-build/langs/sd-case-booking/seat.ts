//@note The fifty people are async functions, each with a connection of its own. Promise.all starts them together after all connections stand. While one of them waits for the database, Node.js goes on with the others.
// Fifty people press Buy for the last seat in the same moment. Four ways to sell it, on a real Postgres.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

async function connect(): Promise<pg.Client> {
  const con = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
  await con.connect();
  return con;
}

const db = await connect();
await db.query("CREATE TABLE seat (id int PRIMARY KEY, state text NOT NULL, version int NOT NULL)");
await db.query("CREATE TABLE ticket (seat int NOT NULL, buyer int NOT NULL)");

async function hope(con: pg.Client): Promise<boolean> {         // look, think, write
  const { state } = (await con.query("SELECT state FROM seat WHERE id = 1")).rows[0];
  //@ The dangerous walk between looking and writing.
  await sleep(20);                                              // checking the name, the price, the age
  if (state !== "free") return false;
  await con.query("UPDATE seat SET state = 'sold' WHERE id = 1");
  return true;
}

async function lock(con: pg.Client): Promise<boolean> {         // pessimistic: hold the row while thinking
  //@ FOR UPDATE takes the row. The next one waits here until we are done.
  const { state } = (await con.query("SELECT state FROM seat WHERE id = 1 FOR UPDATE")).rows[0];
  await sleep(20);
  if (state !== "free") return false;
  await con.query("UPDATE seat SET state = 'sold' WHERE id = 1");
  return true;
}

async function version(con: pg.Client): Promise<boolean> {      // optimistic: think freely, check when writing
  const seen = (await con.query("SELECT state, version FROM seat WHERE id = 1")).rows[0];
  await sleep(20);
  if (seen.state !== "free") return false;
  //@ The change happens only if the version is still the one we saw.
  const sold = await con.query("UPDATE seat SET state = 'sold', version = version + 1 WHERE id = 1 AND version = $1", [seen.version]);
  return sold.rowCount === 1;
}

async function oneStatement(con: pg.Client): Promise<boolean> { // think first, then one change with a condition
  await sleep(20);
  //@ The condition is a part of the change, so nobody can come in between.
  const sold = await con.query("UPDATE seat SET state = 'sold' WHERE id = 1 AND state = 'free'");
  return sold.rowCount === 1;
}

async function rush(way: (con: pg.Client) => Promise<boolean>): Promise<void> {
  await db.query("TRUNCATE seat, ticket");
  await db.query("INSERT INTO seat VALUES (1, 'free', 1)");
  const lines = await Promise.all(Array.from({ length: 50 }, connect));

  async function person(con: pg.Client, n: number): Promise<void> {
    await con.query("BEGIN");
    if (await way(con)) await con.query("INSERT INTO ticket VALUES (1, $1)", [n]);
    await con.query("COMMIT");
  }

  const start = performance.now();
  await Promise.all(lines.map(person));
  const took = performance.now() - start;
  await Promise.all(lines.map((con) => con.end()));
  const { sold } = (await db.query("SELECT count(*)::int AS sold FROM ticket")).rows[0];
  console.log(`${way.name.padEnd(14)} tickets sold for one seat: ${String(sold).padStart(2)}   all 50 have an answer after ${took > 500 ? "more" : "less"} than half a second`);
}

for (const way of [hope, lock, version, oneStatement]) await rush(way);

await db.query("TRUNCATE ticket");
//@ A rule in the table itself. It holds even if the code above it is wrong.
await db.query("ALTER TABLE ticket ADD UNIQUE (seat)");         // the last net below all of them
await db.query("INSERT INTO ticket VALUES (1, 7)");
try {
  await db.query("INSERT INTO ticket VALUES (1, 8)");
} catch (e) {
  if (!(e instanceof pg.DatabaseError) || e.code !== "23505") throw e;   // 23505 is the code of a unique violation
  console.log("second ticket for seat 1:", e.message);
}
await db.end();
