//@note The twenty riders are async functions, each with a connection of its own. Promise.all starts them together after all connections stand. While one of them waits for the database, Node.js goes on with the others.
// Twenty riders want a car in the same second. Two ways to give out drivers, on a real Postgres.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

async function connect(): Promise<pg.Client> {
  const con = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
  await con.connect();
  return con;
}

const db = await connect();
await db.query("CREATE TABLE driver (id int PRIMARY KEY, km float8, state text NOT NULL, rider int)");

async function lookThenWrite(con: pg.Client, rider: number): Promise<number> {
  //@ Look for the nearest free driver.
  const { id } = (await con.query("SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1")).rows[0];
  await sleep(50);                                              // the app thinks for a moment
  //@ Write some milliseconds later. In between nineteen others have looked as well.
  await con.query("UPDATE driver SET state = 'offered', rider = $1 WHERE id = $2", [rider, id]);
  return id;
}

async function claim(con: pg.Client, rider: number): Promise<number> {
  //@ Look and write in one statement. A row that another one is holding is skipped.
  const taken = await con.query(`
    UPDATE driver SET state = 'offered', rider = $1
    WHERE id = (SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1 FOR UPDATE SKIP LOCKED)
    RETURNING id`, [rider]);
  return taken.rows[0].id;
}

async function rush(way: (con: pg.Client, rider: number) => Promise<number>): Promise<void> {
  await db.query("TRUNCATE driver");
  await db.query("INSERT INTO driver SELECT n, n * 0.1, 'free' FROM generate_series(1, 30) n");
  const lines = await Promise.all(Array.from({ length: 20 }, connect));
  const got = await Promise.all(lines.map((con, i) => way(con, i + 1)));
  await Promise.all(lines.map((con) => con.end()));

  const promises = new Map<number, number>();                   // driver -> how often he was promised
  for (const id of got) promises.set(id, (promises.get(id) ?? 0) + 1);
  console.log(`${way.name.padEnd(16)} 20 riders were promised ${promises.size} different drivers, the busiest got ${Math.max(...promises.values())} promises`);
}

await rush(lookThenWrite);
await rush(claim);
//@ The state before is part of the condition.
const ACCEPT = "UPDATE driver SET state = 'on trip' WHERE id = 1 AND state = 'offered'";
const row = (await db.query(ACCEPT)).rowCount, again = (await db.query(ACCEPT)).rowCount;
console.log("driver 1 accepts:", row, "row changed. The phone sends it again:", again, "rows changed");
await db.end();
