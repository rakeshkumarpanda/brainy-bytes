// 2.5 Queues and async work
// Program "dedupe" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node dedupe.ts (Node.js 22.18 or newer).

// The same message arrives twice. Three ways to handle it, on a real Postgres.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE account (name text PRIMARY KEY, rupees int)");
await db.query("CREATE TABLE handled (message_id text PRIMARY KEY)");

class Crash extends Error {}

type Handler = (id: string, rupees: number, crash: boolean) => Promise<void>;

async function pay(rupees: number): Promise<void> {
  await db.query("UPDATE account SET rupees = rupees + $1 WHERE name = 'asha'", [rupees]);
}

async function isNew(id: string): Promise<boolean> {
  const answer = await db.query("INSERT INTO handled VALUES ($1) ON CONFLICT DO NOTHING", [id]);
  return answer.rowCount === 1;
}

const naive: Handler = async (id, rupees, crash) => {
  await pay(rupees);
  if (crash) throw new Crash();
};

const twoSteps: Handler = async (id, rupees, crash) => {
  const fresh = await isNew(id);
  if (crash) throw new Crash();              // the note is saved, the work is not
  if (fresh) await pay(rupees);
};

const oneTransaction: Handler = async (id, rupees, crash) => {
  await db.query("BEGIN");                   // the note and the work are saved together or not at all
  try {
    if (await isNew(id)) await pay(rupees);
    if (crash) throw new Crash();
    await db.query("COMMIT");
  } catch (error) {
    await db.query("ROLLBACK");
    throw error;
  }
};

async function deliver(handler: Handler, crashes: boolean[]): Promise<number> {
  await db.query("TRUNCATE account, handled");
  await db.query("INSERT INTO account VALUES ('asha', 0)");
  for (const crash of crashes) {
    try {
      await handler("msg-7", 500, crash);
    } catch (error) {
      if (!(error instanceof Crash)) throw error;
    }
  }
  const answer = await db.query<{ rupees: number }>("SELECT rupees FROM account");
  return answer.rows[0].rupees;
}

console.log("asha should get 500 rupees");
console.log("handler            delivered twice   crash, then again");
for (const [name, handler] of Object.entries({ naive, two_steps: twoSteps, one_transaction: oneTransaction })) {
  const twice = await deliver(handler, [false, false]);
  const again = await deliver(handler, [true, false]);
  console.log(`${name.padEnd(18)} ${String(twice).padStart(8)} ${String(again).padStart(19)}`);
}
await db.end();
