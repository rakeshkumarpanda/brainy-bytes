//@note The package pg has no method for a transaction, so the program sends BEGIN, COMMIT and ROLLBACK itself. The text and the table say two_steps, and in TypeScript the function has the name twoSteps.
// The same message arrives twice. Three ways to handle it, on a real Postgres.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE account (name text PRIMARY KEY, rupees int)");
await db.query("CREATE TABLE handled (message_id text PRIMARY KEY)");

class Crash extends Error {}

type Handler = (id: string, rupees: number, crash: boolean) => Promise<void>;

async function pay(rupees: number): Promise<void> {
  //@ The dangerous kind of work: it adds, so twice is wrong.
  await db.query("UPDATE account SET rupees = rupees + $1 WHERE name = 'asha'", [rupees]);
}

async function isNew(id: string): Promise<boolean> {
  //@ Write the id down. If it is already there, nothing is inserted and rowCount is 0.
  const answer = await db.query("INSERT INTO handled VALUES ($1) ON CONFLICT DO NOTHING", [id]);
  return answer.rowCount === 1;
}

const naive: Handler = async (id, rupees, crash) => {
  //@ No protection at all.
  await pay(rupees);
  if (crash) throw new Crash();
};

const twoSteps: Handler = async (id, rupees, crash) => {
  const fresh = await isNew(id);
  //@ The crash falls between the note and the work.
  if (crash) throw new Crash();              // the note is saved, the work is not
  if (fresh) await pay(rupees);
};

const oneTransaction: Handler = async (id, rupees, crash) => {
  //@ One transaction around both steps.
  await db.query("BEGIN");                   // the note and the work are saved together or not at all
  try {
    if (await isNew(id)) await pay(rupees);
    if (crash) throw new Crash();
    await db.query("COMMIT");
  } catch (error) {
    //@ A crash in here takes back both the money and the note.
    await db.query("ROLLBACK");
    throw error;
  }
};

async function deliver(handler: Handler, crashes: boolean[]): Promise<number> {
  await db.query("TRUNCATE account, handled");
  await db.query("INSERT INTO account VALUES ('asha', 0)");
  //@ Each entry of the list is one delivery of the same message.
  for (const crash of crashes) {
    try {
      await handler("msg-7", 500, crash);
    } catch (error) {
      //@ The queue got no ack and will deliver again.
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
