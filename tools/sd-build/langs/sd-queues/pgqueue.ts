//@note Node.js runs the four workers in one thread. Each has its own connection, and while one waits for Postgres or for its job, the others go on. So the waiting for a lock is the same as with threads.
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

//@ The first ready row, locked for this worker. The skip part is added for the second run.
const take = (skip: string) => `SELECT id FROM job WHERE state = 'ready' ORDER BY id LIMIT 1 FOR UPDATE ${skip}`;

async function takeJob(client: pg.Client, skip: string): Promise<number | null> {
  const answer = await client.query<{ id: number }>(take(skip));
  return answer.rows[0]?.id ?? null;
}

async function worker(skip: string, log: number[]): Promise<void> {
  const client = await connect();                             // each worker has its own connection
  while (true) {
    //@ The lock lives as long as this transaction.
    await client.query("BEGIN");                              // one job, one transaction
    const id = await takeJob(client, skip);
    if (id === null) break;
    await sleep(50);                                          // the work itself
    await client.query("UPDATE job SET state = 'done' WHERE id = $1", [id]);
    //@ Work and state are saved together when the transaction ends.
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
//@ This worker never commits.
await dying.query("BEGIN");
console.log("dying worker holds job", await takeJob(dying, "SKIP LOCKED"));
console.log("another worker sees", await takeJob(db, "SKIP LOCKED"));
//@ Postgres notices the broken connection and takes everything back.
await dying.end();                                            // the connection breaks, no commit
await sleep(200);
console.log("after the crash another worker sees job", await takeJob(db, "SKIP LOCKED"));
await db.end();
