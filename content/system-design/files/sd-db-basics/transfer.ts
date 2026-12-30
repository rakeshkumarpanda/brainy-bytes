// 3.1 Database basics for design
// Program "transfer" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node transfer.ts (Node.js 22.18 or newer).

// Move 500 rupees from Asha to Bilal while the program fails in the middle, without and with a transaction.
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const db = new pg.Client({ connectionString });
const other = new pg.Client({ connectionString });          // somebody else, looking at the same table
await db.connect();
await other.connect();
await db.query("CREATE TABLE account (owner text PRIMARY KEY, balance integer NOT NULL CHECK (balance >= 0))");

async function fill(): Promise<void> {
  await db.query("DELETE FROM account");
  await db.query("INSERT INTO account VALUES ('Asha', 2000), ('Bilal', 300)");
}

async function show(label: string): Promise<void> {
  const answer = await other.query<{ owner: string; balance: number }>("SELECT owner, balance FROM account ORDER BY owner");
  const balances = Object.fromEntries(answer.rows.map((row) => [row.owner, row.balance]));
  const total = answer.rows.reduce((sum, row) => sum + row.balance, 0);
  console.log(" ", label.padEnd(32), balances, " total", total);
}

async function transfer(amount: number, crash: boolean): Promise<void> {
  await db.query("UPDATE account SET balance = balance - $1 WHERE owner = 'Asha'", [amount]);
  await show("another user sees in the middle");
  if (crash) throw new Error("the program stopped here");
  await db.query("UPDATE account SET balance = balance + $1 WHERE owner = 'Bilal'", [amount]);
}

async function inTransaction(work: () => Promise<void>): Promise<void> {
  await db.query("BEGIN");
  try {
    await work();
    await db.query("COMMIT");
  } catch (error) {
    await db.query("ROLLBACK");
    throw error;
  }
}

const messageOf = (error: unknown) => (error instanceof Error ? error.message : String(error));

console.log("without a transaction");
await fill();
await transfer(500, true).catch((error) => console.log("  error:", messageOf(error)));
await show("afterwards");

console.log("with a transaction");
await fill();
await inTransaction(() => transfer(500, true)).catch((error) => console.log("  error:", messageOf(error)));
await show("afterwards");

console.log("with a transaction and no failure");
await inTransaction(() => transfer(500, false));
await show("afterwards");

console.log("a transfer that breaks a rule");
await inTransaction(() => transfer(9000, false)).catch((error) => console.log("  refused:", messageOf(error)));
await show("afterwards");
await db.end();
await other.end();
