//@note The class Pool of the package pg is the pool of this program. It lets a request wait until one of its four connections is free. The requests are async functions, so no threads are needed.
// Four connections to the database, and more and more customers. What does the processor meter show?
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

//@ Four connections, and each request needs one of them for 0.1 seconds.
const CONNECTIONS = 4, WORK = 0.1;                           // each question keeps the database connection for 0.1 s
const pool = new pg.Pool({ connectionString: process.env.SD_PG_URL, min: CONNECTIONS, max: CONNECTIONS });
await Promise.all(Array.from({ length: CONNECTIONS }, () => pool.query("SELECT 1")));     // open all four now

async function round(rate: number, seconds = 3): Promise<{ share: number; wait: number; most: number }> {
  let longest = 0, inside = 0, most = 0;

  async function request(): Promise<void> {
    inside++;
    const arrived = performance.now();
    //@ If all four are taken, the request stands here and costs no processor time.
    const c = await pool.connect();                          // wait here until a connection is free
    longest = Math.max(longest, performance.now() - arrived);
    //@ The database works or waits. Our program does nothing in the meantime.
    await c.query("SELECT pg_sleep($1)", [WORK]);            // the database works, our own processor does nothing
    c.release();
    inside--;
  }

  const cpu = process.cpuUsage(), start = performance.now();
  const requests: Promise<void>[] = [];
  for (let i = 0; i < rate * seconds; i++) {
    //@ The requests arrive in even steps, whether the old ones are done or not.
    await sleep(Math.max(0, start + 1000 * i / rate - performance.now()));
    requests.push(request());
    most = Math.max(most, inside);
  }
  await Promise.all(requests);
  const { user, system } = process.cpuUsage(cpu);            // in millionths of a second
  //@ Processor time divided by time on the clock.
  const share = (user + system) / 1000 / (performance.now() - start);
  return { share, wait: longest / 1000, most };
}

console.log(`room for ${CONNECTIONS / WORK} requests per second`);
for (const rate of [20, 60]) {
  const { share, wait, most } = await round(rate);
  console.log(`${rate} per second: processor ${share < 0.25 ? "below 25%" : "busy"}, `
    + `longest wait ${wait < 0.1 ? "under 0.1 s" : `about ${wait.toFixed(0)} s`}, `
    + `most requests inside at once: ${most < 10 ? "under 10" : `about ${10 * Math.round(most / 10)}`}`);
}
await pool.end();
