// 2.5 Queues and async work
// Program "pgqueue" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node pgqueue.ts (Node.js 22.18 or newer).

// A job queue in one Postgres table. Four workers take jobs at the same time, first with plain row locks,
// then with SKIP LOCKED. At the end a worker dies in the middle of a job.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const URL = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const client = new pg.Client({ connectionString: URL });
  await client.connect();
  return client;
}

const take = (skip: string) => `SELECT id FROM job WHERE state = 'ready' ORDER BY id LIMIT 1 FOR UPDATE ${skip}`;

async function takeJob(client: pg.Client, skip: string): Promise<number | null> {
  const answer = await client.query<{ id: number }>(take(skip));
  return answer.rows[0]?.id ?? null;
}

async function worker(skip: string, log: number[]): Promise<void> {
  const client = await connect();                             // each worker has its own connection
  while (true) {
    await client.query("BEGIN");                              // one job, one transaction
    const id = await takeJob(client, skip);
    if (id === null) break;
    await sleep(50);                                          // the work itself
    await client.query("UPDATE job SET state = 'done' WHERE id = $1", [id]);
    await client.query("COMMIT");
    log.push(id);
  }
  await client.end();
}

const db = await connect();
await db.query("CREATE TABLE job (id int PRIMARY KEY, task text, state text DEFAULT 'ready')");

async function shift(skip: string): Promise<void> {
  await db.query("TRUNCATE job");
  await db.query("INSERT INTO job SELECT n, 'send receipt ' || n FROM generate_series(1, 40) n");
  const log: number[] = [];                                   // the number of each job that was done
  const start = performance.now();
  await Promise.all([1, 2, 3, 4].map(() => worker(skip, log)));
  const took = (performance.now() - start) / 1000;
  const most = Math.max(...log.map(id => log.filter(other => other === id).length));
  console.log(`${(skip || "plain lock").padEnd(12)} 40 jobs in ${took.toFixed(1)} s, most often done: ${most} time`);
}

await shift("");
await shift("SKIP LOCKED");

const left = await db.query("SELECT count(*) AS jobs FROM job WHERE state = 'ready'");
console.log("jobs left:", left.rows[0].jobs);
await db.query("INSERT INTO job VALUES (41, 'send receipt 41')");
const dying = await connect();                                // this worker takes job 41 and will crash
await dying.query("BEGIN");
console.log("dying worker holds job", await takeJob(dying, "SKIP LOCKED"));
console.log("another worker sees", await takeJob(db, "SKIP LOCKED"));
await dying.end();                                            // the connection breaks, no commit
await sleep(200);
console.log("after the crash another worker sees job", await takeJob(db, "SKIP LOCKED"));
await db.end();
