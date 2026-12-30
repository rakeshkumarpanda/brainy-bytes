// 8.6 Design ticket booking and flash sales
// Program "hold" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node hold.ts (Node.js 22.18 or newer).

// A seat is held for some minutes while the buyer pays. We move our own clock, the database is a real Postgres.
import pg from "pg";

const db = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
await db.connect();
await db.query(`CREATE TABLE seat (id text PRIMARY KEY, state text NOT NULL DEFAULT 'free',
                                   holder text, until int, CHECK (state = 'free' OR holder IS NOT NULL))`);
await db.query("INSERT INTO seat (id) SELECT 'A' || n FROM generate_series(1, 5) n");

/** Changes all these seats or none of them, and says which of the two happened. */
async function allOrNone(seats: string[], sql: string, values: unknown[]): Promise<boolean> {
  await db.query("BEGIN");
  const got = await db.query(sql, [seats, ...values]);
  const all = got.rowCount === seats.length;                   // if one seat was gone, give the others back
  await db.query(all ? "COMMIT" : "ROLLBACK");
  return all;
}

/** All seats or none. A hold that has run out counts as free, nobody has to clean up first. */
function hold(who: string, seats: string[], now: number, seconds = 600): Promise<boolean> {
  return allOrNone(seats, `
    WITH mine AS (SELECT id FROM seat WHERE id = ANY($1)
                  AND (state = 'free' OR (state = 'held' AND until <= $2)) ORDER BY id FOR UPDATE)
    UPDATE seat SET state = 'held', holder = $3, until = $4 FROM mine WHERE seat.id = mine.id`, [now, who, now + seconds]);
}

/** The money has arrived. The seats are sold only if they still belong to this buyer. */
function pay(who: string, seats: string[], now: number): Promise<boolean> {
  return allOrNone(seats, `UPDATE seat SET state = 'sold', until = NULL
                           WHERE id = ANY($1) AND holder = $2 AND state = 'held' AND until > $3`, [who, now]);
}

async function show(now: number, what: string, answer: boolean): Promise<void> {
  const row = (await db.query("SELECT id, state, holder, until FROM seat ORDER BY id")).rows
    .map(({ id, state, holder, until }) => `${id}:${state !== "held" ? state : until > now ? `held by ${holder}` : "run out"}`);
  console.log(`${String(now).padStart(4)} s  ${what.padEnd(28)} ${answer ? "yes" : "no "}   ${row.join(" ")}`);
}

await show(0, "Asha holds A1 A2", await hold("Asha", ["A1", "A2"], 0));
await show(60, "Bela wants A2 A3", await hold("Bela", ["A2", "A3"], 60));
await show(90, "Bela holds A3 A4", await hold("Bela", ["A3", "A4"], 90));
await show(300, "Asha pays", await pay("Asha", ["A1", "A2"], 300));
await show(700, "Chen holds A3, Bela is late", await hold("Chen", ["A3"], 700));
await show(705, "Bela's money arrives", await pay("Bela", ["A3", "A4"], 705));
await db.end();
