//@note Each worker is this same file, started again as a new process with fork. The function trip is written with await, but it obeys the same law: it does everything through steps.
// A small engine for durable execution on Postgres. Workers die, the trip goes on.
import { fork } from "node:child_process";
import { randomInt } from "node:crypto";
import { once } from "node:events";
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();

class Asleep extends Error {}
class OtherStory extends Error {}

/** Every result goes into the journal. A new run reads what is there and does only what is missing. */
class Flow {
  readonly name: string;
  nr = 0;

  constructor(name: string) {
    this.name = name;
  }

  //@ The heart of the engine.
  async step<T>(what: string, work: (key: string) => T | Promise<T>): Promise<T> {
    this.nr += 1;
    const { rows } = await db.query("SELECT what, result FROM journal WHERE flow = $1 AND nr = $2", [this.name, this.nr]);
    if (rows.length > 0) {
      //@ The journal and the program must tell the same story.
      if (rows[0].what !== what) {
        throw new OtherStory(`step ${this.nr} was '${rows[0].what}' in the journal, the code says '${what}'`);
      }
      console.log(`  ${what.padEnd(12)} from the journal: ${rows[0].result}`);
      return rows[0].result;
    }
    //@ The key is made from the flow and the number of the step, so it is the same in every run.
    const result = await work(`${this.name}/${this.nr}`);         // the key for the other company
    if (process.env.CRASH_AT === what) {
      console.log(`  ${what.padEnd(12)} done, and the worker dies`);
      //@ The worst moment: booked, and not noted.
      process.kill(process.pid, "SIGKILL");
      await sleep(1000);                                          // the signal needs a moment
    }
    await db.query("INSERT INTO journal VALUES ($1, $2, $3, $4)", [this.name, this.nr, what, JSON.stringify(result)]);
    console.log(`  ${what.padEnd(12)} done now: ${result}`);
    return result;
  }

  async sleep(seconds: number): Promise<void> {
    const wake = await this.step("timer", () => Math.round(Date.now() / 1000 + seconds));
    //@ No process waits. The trip exists only as rows until the timer rings.
    if (Date.now() / 1000 < wake) throw new Asleep();
  }
}

/** Another company. It knows idempotency keys, as every good one does. */
function company(what: string, rupees: number): (key: string) => Promise<number> {
  return async key => {
    //@ The other company recognises the key.
    await db.query("INSERT INTO booking VALUES ($1, $2, $3) ON CONFLICT DO NOTHING", [key, what, rupees]);
    return (await db.query("SELECT rupees FROM booking WHERE key = $1", [key])).rows[0].rupees;
  };
}

async function trip(flow: Flow, newCode: boolean): Promise<string> {
  //@ A random number must be the same in the replay, so it goes through the journal.
  const code = await flow.step("code", () => randomInt(1000, 10_000));    // chance only inside a step
  if (newCode) await flow.step("insurance", company("insurance", 300));
  let price = await flow.step("flight", company("flight", 5200));
  price += await flow.step("hotel", company("hotel", 3100));
  //@ Two seconds here. For the engine there is no difference.
  await flow.sleep(2);                                            // in real life: three days before the trip
  await flow.step("reminder", () => `trip ${code}, ${price} rupees`);
  return "finished";
}

async function work(how: string): Promise<void> {
  try {
    console.log("  result:", await trip(new Flow("trip-7"), how === "new"));
  } catch (error) {
    if (error instanceof Asleep) console.log("  nothing to do until the timer rings, the worker ends");
    else if (error instanceof OtherStory) console.log("  stopped:", error.message);
    else throw error;
  }
}

async function worker(title: string, how: "old" | "new" = "old", env: Record<string, string> = {}): Promise<void> {
  console.log(title);
  //@ Each worker is a new process with an empty memory.
  await once(fork(import.meta.filename, [how], { env: { ...process.env, ...env } }), "exit");
}

if (process.argv[2]) {
  await work(process.argv[2]);
} else {
  await db.query("CREATE TABLE journal (flow text, nr int, what text, result jsonb, PRIMARY KEY (flow, nr))");
  await db.query("CREATE TABLE booking (key text PRIMARY KEY, what text, rupees int)");
  await worker("worker 1", "old", { CRASH_AT: "hotel" });
  await worker("worker 2");
  await sleep(3000);
  await worker("worker 3, with changed code", "new");
  await worker("worker 4");
  const { rows } = await db.query({ text: "SELECT what, rupees FROM booking ORDER BY key", rowMode: "array" });
  console.log("bookings:", rows);
}
await db.end();
