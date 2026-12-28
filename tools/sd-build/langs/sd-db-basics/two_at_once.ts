//@note Two async functions with a connection each are the two buyers. The race happens inside the database, between two connections, so it does not matter that Node runs your code in one thread.
// Two people buy the last concert seats at the same moment. Four ways to write the same purchase.
import pg from "pg";

type Meet = () => Promise<void>;
type Style = (c: pg.Client, meet: Meet) => Promise<void>;

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const db = new pg.Client({ connectionString });
await db.connect();
await db.query("CREATE TABLE show (id integer PRIMARY KEY, seats integer NOT NULL)");
await db.query("INSERT INTO show VALUES (1, 10)");

async function readThenWrite(c: pg.Client, meet: Meet): Promise<void> {
  const seats = (await c.query("SELECT seats FROM show WHERE id = 1")).rows[0].seats;
  //@ The two buyers wait for each other here, so that the race happens every time.
  await meet();                                             // both have read the same number now
  await c.query("UPDATE show SET seats = $1 WHERE id = 1", [seats - 1]);
}

async function lockFirst(c: pg.Client, meet: Meet): Promise<void> {
  await meet();
  //@ FOR UPDATE locks the row until the transaction ends.
  const seats = (await c.query("SELECT seats FROM show WHERE id = 1 FOR UPDATE")).rows[0].seats;
  await c.query("UPDATE show SET seats = $1 WHERE id = 1", [seats - 1]);
}

async function oneStatement(c: pg.Client, meet: Meet): Promise<void> {
  await meet();
  //@ The database reads and writes in one step.
  await c.query("UPDATE show SET seats = seats - 1 WHERE id = 1");
}

// A meeting point for two. Everybody waits until both have come. Later calls go on at once.
function meetingPoint(): Meet {
  const { promise, resolve } = Promise.withResolvers<void>();
  let came = 0;
  return () => {
    came += 1;
    if (came === 2) resolve();
    return promise;
  };
}

async function buy(style: Style, level: string, meet: Meet, notes: string[]): Promise<void> {
  const c = new pg.Client({ connectionString });
  await c.connect();
  for (let attempt = 1; attempt <= 3; attempt++) {
    //@ The isolation level says how strictly this transaction is kept apart from others.
    await c.query("BEGIN ISOLATION LEVEL " + level);
    try {
      await style(c, meet);
      await c.query("COMMIT");
      break;
    } catch (error) {
      await c.query("ROLLBACK");
      if (!(error instanceof pg.DatabaseError) || error.code !== "40001") throw error;
      //@ A refused transaction is not a disaster. It is tried again from the start.
      notes.push(`${error.code} ${error.message}, so it tries again`);
    }
  }
  await c.end();
}

const versions: [string, Style, string][] = [
  ["read, then write", readThenWrite, "READ COMMITTED"],
  ["read with FOR UPDATE", lockFirst, "READ COMMITTED"],
  ["one UPDATE statement", oneStatement, "READ COMMITTED"],
  ["read, then write, REPEATABLE READ", readThenWrite, "REPEATABLE READ"],
];
for (const [label, style, level] of versions) {
  //@ Each version starts with 10 seats and sells two of them.
  await db.query("UPDATE show SET seats = 10 WHERE id = 1");
  const meet = meetingPoint(), notes: string[] = [];
  await Promise.all([buy(style, level, meet, notes), buy(style, level, meet, notes)]);
  const left = (await db.query("SELECT seats FROM show WHERE id = 1")).rows[0].seats;
  console.log(`${label.padEnd(35)} 2 sold, ${left} left   ${left === 8 ? "correct" : "ONE SALE WAS LOST"}`);
  for (const note of notes) console.log("    one buyer got", note);
}
await db.end();
