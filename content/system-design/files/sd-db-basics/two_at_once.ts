// 3.1 Database basics for design
// Program "two_at_once" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node two_at_once.ts (Node.js 22.18 or newer).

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
  await meet();                                             // both have read the same number now
  await c.query("UPDATE show SET seats = $1 WHERE id = 1", [seats - 1]);
}

async function lockFirst(c: pg.Client, meet: Meet): Promise<void> {
  await meet();
  const seats = (await c.query("SELECT seats FROM show WHERE id = 1 FOR UPDATE")).rows[0].seats;
  await c.query("UPDATE show SET seats = $1 WHERE id = 1", [seats - 1]);
}

async function oneStatement(c: pg.Client, meet: Meet): Promise<void> {
  await meet();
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
    await c.query("BEGIN ISOLATION LEVEL " + level);
    try {
      await style(c, meet);
      await c.query("COMMIT");
      break;
    } catch (error) {
      await c.query("ROLLBACK");
      if (!(error instanceof pg.DatabaseError) || error.code !== "40001") throw error;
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
  await db.query("UPDATE show SET seats = 10 WHERE id = 1");
  const meet = meetingPoint(), notes: string[] = [];
  await Promise.all([buy(style, level, meet, notes), buy(style, level, meet, notes)]);
  const left = (await db.query("SELECT seats FROM show WHERE id = 1")).rows[0].seats;
  console.log(`${label.padEnd(35)} 2 sold, ${left} left   ${left === 8 ? "correct" : "ONE SALE WAS LOST"}`);
  for (const note of notes) console.log("    one buyer got", note);
}
await db.end();
