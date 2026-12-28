//@note Two async functions with a connection of their own stand for the two threads. Both wait for the same promise after loading, so both have read before anybody writes.
// An account that is stored as the list of what happened to it.
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const db = new pg.Client({ connectionString });
await db.connect();
//@ Only one event can be number 4 of an account.
await db.query(`CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY, stream text, version int, type text, data jsonb,
                PRIMARY KEY (stream, version))`);
await db.query("CREATE TABLE snapshot (stream text PRIMARY KEY, version int, state jsonb)");

type Account = { rupees: number };
type Row = { version: number; type: string; data: { rupees: number } };

/** The only place that knows what an event means. */
//@ All knowledge about the meaning of events is here.
function apply(state: Account, { type, data }: Row): Account {
  switch (type) {
    case "Opened":
    case "PaidIn":
      return { ...state, rupees: state.rupees + data.rupees };
    case "PaidOut":
      return { ...state, rupees: state.rupees - data.rupees };
    default:
      //@ Old programs must survive new kinds of events.
      return state;                                          // a type we do not know changes nothing
  }
}

async function load(conn: pg.Client, stream: string, useSnapshot = true): Promise<{ state: Account; version: number }> {
  let state: Account = { rupees: 0 }, version = 0;
  const snapshot = await conn.query("SELECT version, state FROM snapshot WHERE stream = $1", [stream]);
  //@ Begin at the snapshot in place of an empty state.
  if (useSnapshot && snapshot.rows.length > 0) ({ version, state } = snapshot.rows[0]);
  const { rows } = await conn.query<Row>(
    "SELECT version, type, data FROM event WHERE stream = $1 AND version > $2 ORDER BY version", [stream, version]);
  for (const row of rows) {
    state = apply(state, row);
    version = row.version;
  }
  return { state, version };
}

async function append(conn: pg.Client, stream: string, expected: number, type: string, rupees: number): Promise<void> {
  //@ I have seen everything up to expected, so mine is the next number.
  await conn.query("INSERT INTO event (stream, version, type, data) VALUES ($1, $2, $3, $4)", [stream, expected + 1, type, { rupees }]);
}

await append(db, "acc-1", 0, "Opened", 1000);
await append(db, "acc-1", 1, "PaidIn", 500);
await append(db, "acc-1", 2, "PaidOut", 300);
console.log("now:", await load(db, "acc-1"));
const bothHaveRead = Promise.withResolvers<void>();
let readers = 0;

/** Load, decide, write. If somebody else was quicker, begin again. */
async function payOut(rupees: number): Promise<string> {
  const conn = new pg.Client({ connectionString });
  await conn.connect();
  try {
    for (let attempt = 1; ; attempt++) {
      const { state, version } = await load(conn, "acc-1");
      if (++readers === 2) bothHaveRead.resolve();
      //@ For the demonstration both read before anybody writes.
      await bothHaveRead.promise;
      if (state.rupees < rupees) return `refused at try ${attempt}, only ${state.rupees} left`;
      try {
        await append(conn, "acc-1", version, "PaidOut", rupees);
        return `paid at try ${attempt}`;
      } catch (error) {
        //@ Somebody else wrote this number. Load again and decide again.
        if (!(error instanceof pg.DatabaseError && error.code === "23505")) throw error;   // 23505: the version is taken
      }
    }
  } finally {
    await conn.end();
  }
}

const notes = await Promise.all([payOut(700), payOut(700)]);
console.log("two want 700 at once:", notes.sort());
console.log("now:", await load(db, "acc-1"));
const { rows } = await db.query<Row>("SELECT version, type, data FROM event WHERE stream = 'acc-1' ORDER BY version");
for (const { version, type, data } of rows) console.log("  ", version, type, data.rupees);
//@ Play only the first two events.
console.log("after event 2 it was:", rows.filter(row => row.version <= 2).reduce(apply, { rupees: 0 }));

//@ A second account with 50,000 events.
await db.query(`INSERT INTO event (stream, version, type, data)
                SELECT 'acc-2', n, CASE WHEN n = 1 THEN 'Opened' ELSE 'PaidIn' END, '{"rupees": 1}' FROM generate_series(1, 50000) n`);

async function clock(useSnapshot: boolean) {
  const start = performance.now();
  const loaded = await load(db, "acc-2", useSnapshot);
  return { ...loaded, ms: performance.now() - start };
}

const slow = await clock(false);
await db.query("INSERT INTO snapshot VALUES ('acc-2', $1, $2)", [slow.version, slow.state]);
await append(db, "acc-2", slow.version, "PaidIn", 5);
const quick = await clock(true);
console.log(`50,000 events: ${slow.state.rupees} rupees, with a snapshot one event more: ${quick.state.rupees} at version ${quick.version}`);
console.log("the snapshot is more than 10 times quicker:", slow.ms > 10 * quick.ms);
await db.end();
