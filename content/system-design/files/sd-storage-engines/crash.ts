// 3.3 Logs, LSM trees and B-trees
// Program "crash" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node crash.ts (Node.js 22.18 or newer).

// A real crash. We kill one server process of Postgres in the middle of the work and look at what is left.
// Run this only on a database that you can throw away. It needs the superuser and Linux or macOS.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const client = new pg.Client({ connectionString });
  client.on("error", () => {});                 // the next query on this client will fail and tell us
  await client.connect();
  return client;
}

const db = await connect();
await db.query("CREATE TABLE orders (id integer)");
await db.query("CREATE UNLOGGED TABLE clicks (id integer)");          // unlogged: changes are not written to the WAL
await db.query("CHECKPOINT");                                         // all pages are on disk now, both tables are empty

await db.query("INSERT INTO orders SELECT generate_series(1, 5000)"); // committed, but only the WAL knows it for certain
await db.query("INSERT INTO clicks SELECT generate_series(1, 5000)");
const unfinished = await connect();
await unfinished.query("BEGIN");
await unfinished.query("INSERT INTO orders SELECT generate_series(5001, 9000)");      // no COMMIT
console.log("before the crash: 5,000 orders and 5,000 clicks committed, 4,000 orders not committed");

const { victim } = (await unfinished.query("SELECT pg_backend_pid() AS victim")).rows[0];
try {
  await db.query(`COPY (SELECT 1) TO PROGRAM 'kill -9 ${victim}'`);   // the hardest way to stop a process
  await sleep(1000);
  await db.query("SELECT 1");
} catch (error) {
  console.log("our connection broke:", error instanceof Error ? error.message : error);
}

async function knockUntilOpen(): Promise<pg.Client> {
  for (let attempt = 1; ; attempt++) {                                // the server restarts and reads its log
    try {
      return await connect();
    } catch (error) {
      if (attempt === 100) throw error;
      await sleep(100);
    }
  }
}

const fresh = await knockUntilOpen();
const count = async (table: string) => Number((await fresh.query(`SELECT count(*) FROM ${table}`)).rows[0].count).toLocaleString("en-US");
console.log(`after recovery:   ${await count("orders")} orders, ${await count("clicks")} clicks`);
await fresh.end();
