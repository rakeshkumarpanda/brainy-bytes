//@note The driver pg has no block for a transaction, so the program sends BEGIN, COMMIT and ROLLBACK itself. Which ad and which minute a click gets does not matter for the sums, so ordinary random numbers without a seed are enough.
// 1,000 clicks lie in a log. The counter that reads them falls over three times. Two ways to remember how far it came.
import { randomInt } from "node:crypto";
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
//@ The sums, one row for each advertisement and minute.
await db.query("CREATE TABLE per_minute (ad int, minute int, clicks int NOT NULL, PRIMARY KEY (ad, minute))");
//@ The notebook: how far have we read.
await db.query("CREATE TABLE progress (name text PRIMARY KEY, next int NOT NULL)");
//@ Every click id that was counted.
await db.query("CREATE TABLE seen (click_id int PRIMARY KEY)");

type Click = { id: number; ad: number; minute: number };                     // the minute in which it happened
type Way = { together: boolean; dedupe: boolean };

const log: Click[] = Array.from({ length: 1000 }, (_, id) => ({ id, ad: randomInt(5), minute: randomInt(3) }));
//@ 40 clicks are in the log twice.
for (let n = 0; n < 1000; n += 25) log.push(log[n]);                         // 40 phones got no answer and sent their click again
const BATCH = 100, CRASHES = [200, 500, 900];

class Crash extends Error {}

async function addUp(batch: Click[], dedupe: boolean): Promise<void> {
  if (dedupe) {                                                              // only clicks whose id is new count
    //@ Only ids that are new come back from this command.
    const sql = "INSERT INTO seen SELECT unnest($1::int[]) ON CONFLICT DO NOTHING RETURNING click_id";
    const { rows } = await db.query<{ click_id: number }>(sql, [batch.map((click) => click.id)]);
    const fresh = new Set(rows.map((row) => row.click_id));
    batch = batch.filter((click) => fresh.has(click.id));
  }
  const sums = Map.groupBy(batch, (click) => `${click.ad} ${click.minute}`);
  for (const [key, clicks] of sums) {
    await db.query(`INSERT INTO per_minute VALUES ($1, $2, $3)
                    ON CONFLICT (ad, minute) DO UPDATE SET clicks = per_minute.clicks + excluded.clicks`, [...key.split(" "), clicks.length]);
  }
}

async function step(at: number, crashes: Set<number>, { together, dedupe }: Way): Promise<void> {
  //@ One stroke of the pen: the sums, the ids and the place, both or none.
  if (together) await db.query("BEGIN");
  try {
    await addUp(log.slice(at, at + BATCH), dedupe);
    //@ In the careless way the sums are saved now, and the place is not.
    if (crashes.delete(at)) throw new Crash();
    await db.query("UPDATE progress SET next = $1", [at + BATCH]);
    if (together) await db.query("COMMIT");
  } catch (error) {
    if (together) await db.query("ROLLBACK");
    throw error;
  }
}

async function count(name: string, way: Way): Promise<void> {
  await db.query("TRUNCATE per_minute, progress, seen");
  await db.query("INSERT INTO progress VALUES ('clicks', 0)");
  const place = async (): Promise<number> => (await db.query("SELECT next FROM progress")).rows[0].next;
  const crashes = new Set(CRASHES);
  let restarts = 0;
  for (let at = 0; at < log.length; at = await place()) {
    try {
      await step(at, crashes, way);
    } catch (error) {
      if (!(error instanceof Crash)) throw error;
      restarts++;                                                            // a new process starts and reads the table progress
    }
  }
  const total: number = (await db.query("SELECT sum(clicks)::int AS total FROM per_minute")).rows[0].total;
  console.log(`${name.padEnd(38)} ${restarts} restarts, ${String(total).padStart(5)} clicks on the bill`);
}

console.log("true number of clicks:", new Set(log.map((click) => click.id)).size, "  lines in the log:", log.length);
await count("place saved after the sums", { together: false, dedupe: false });
await count("place and sums in one transaction", { together: true, dedupe: false });
await count("the same, and each click id once", { together: true, dedupe: true });
await db.end();
