// 6.6 Anatomy of a production service
// Program "limits" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node limits.ts (Node.js 22.18 or newer).

// Three limits that Postgres offers, tried on a real server.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const conn = new pg.Client({ connectionString });
  await conn.connect();
  return conn;
}

const setup = await connect();
await setup.query("CREATE TABLE seat (id int PRIMARY KEY, guest text)");
await setup.query("INSERT INTO seat VALUES (1, NULL), (2, NULL)");

async function attempt(name: string, work: () => Promise<unknown>): Promise<void> {
  const start = performance.now();
  let result = "done";
  try {
    await work();
  } catch (error) {
    result = (error as Error).message;
  }
  console.log(`${name.padEnd(22)} ${((performance.now() - start) / 1000).toFixed(1)} s  ${result}`);
}

const app = await connect();
await app.query("SET statement_timeout = '300ms'");
await attempt("a slow query", () => app.query("SELECT pg_sleep(10)"));

const forgetful = await connect();                              // opens a transaction and never ends it
let reason: Error | undefined;
forgetful.on("error", (error) => (reason ??= error));           // the first message says why
await forgetful.query("SET idle_in_transaction_session_timeout = '1s'");
await forgetful.query("BEGIN");
await forgetful.query("UPDATE seat SET guest = 'Asha' WHERE id = 1");

await app.query("SET statement_timeout = '5s'");
await app.query("SET lock_timeout = '200ms'");
await attempt("a row that is locked", () => app.query("UPDATE seat SET guest = 'Ben' WHERE id = 1"));
await attempt("another row", () => app.query("UPDATE seat SET guest = 'Ben' WHERE id = 2"));

await sleep(1200);                                              // Postgres loses patience with the forgetful one
await attempt("the forgetful session", async () => {
  if (reason) throw reason;
  await forgetful.query("SELECT 1");
});
await attempt("the row, once more", () => app.query("UPDATE seat SET guest = 'Ben' WHERE id = 1"));
const { rows } = await setup.query("SELECT guest FROM seat WHERE id = 1");
console.log("seat 1 belongs to", rows[0].guest);
await Promise.all([app.end(), setup.end()]);
