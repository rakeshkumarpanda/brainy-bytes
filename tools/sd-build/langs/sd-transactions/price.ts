//@note All eight workers run in the one thread of Node.js. While one of them waits for the database, the next one goes on, so the eight connections are busy at the same time. The random numbers have no seed here, because the order of the workers is left to chance anyway.
//@varies The times and the numbers of repetitions depend on the computer and on chance, so they are others in every run. The conclusion is the same.
// What does strictness cost? Eight workers move people on and off call, with and without a net.
import pg from "pg";

const URL = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const WARDS = 40, WORKERS = 8, ROUNDS = 250;   // 40 busy wards, two people in each

async function connect(): Promise<pg.Client> {
  const c = new pg.Client({ connectionString: URL });
  await c.connect();
  return c;
}

const dice = (n: number): number => Math.floor(Math.random() * n);

async function change(c: pg.Client, ward: number, person: number): Promise<void> {
  await c.query("BEGIN");
  //@ The check reads both people of the ward.
  const both = await c.query<{ person: number; on_call: boolean }>("SELECT person, on_call FROM duty WHERE ward = $1", [ward]);
  const here = both.rows.find(r => r.person === person)!.on_call;
  const last = here && both.rows.filter(r => r.on_call).length === 1;
  if (!last) {                                 // the last one has to stay
    await c.query("UPDATE duty SET on_call = $1 WHERE ward = $2 AND person = $3", [!here, ward, person]);
  }
  await c.query("COMMIT");
}

/** Returns how often the database refused. */
async function worker(level: string, apart: number): Promise<number> {
  const c = await connect();
  await c.query("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL " + level);
  let again = 0;
  for (let round = 0; round < ROUNDS; round++) {
    const ward = dice(WARDS) * apart, person = dice(2);
    for (let done = false; !done;) {
      try {
        await change(c, ward, person);
        done = true;
      } catch (e) {
        if (!(e instanceof pg.DatabaseError && e.code === "40001")) throw e;
        await c.query("ROLLBACK");
        //@ Refused, so again from the beginning, with a new look.
        again += 1;
      }
    }
  }
  await c.end();
  return again;
}

const db = await connect();
//@ The third run has a large table, in which the busy wards lie far apart.
for (const [level, apart] of [["REPEATABLE READ", 1], ["SERIALIZABLE", 1], ["SERIALIZABLE", 500]] as [string, number][]) {
  await db.query("DROP TABLE IF EXISTS duty");
  await db.query("CREATE TABLE duty (ward int, person int, on_call boolean, PRIMARY KEY (ward, person))");
  await db.query(`INSERT INTO duty SELECT w, p, true FROM generate_series(0, ${WARDS * apart - 1}) w, generate_series(0, 1) p`);
  await db.query("ANALYZE duty");
  const empty = new Set<number>();
  let stop = false;

  async function watch(): Promise<void> {
    const c = await connect();
    while (!stop) {
      //@ Finds the wards in which nobody is on call.
      const found = await c.query<{ ward: number }>("SELECT ward FROM duty GROUP BY ward HAVING NOT bool_or(on_call)");
      for (const { ward } of found.rows) empty.add(ward);
    }
    await c.end();
  }

  const guard = watch();
  const start = performance.now();
  const again = await Promise.all(Array.from({ length: WORKERS }, () => worker(level, apart)));
  const took = ((performance.now() - start) / 1000).toFixed(1);
  stop = true;
  await guard;
  const times = again.reduce((sum, n) => sum + n, 0);
  console.log(`${level.padEnd(15)} ${String(WARDS * apart).padStart(5)} wards: ${WORKERS * ROUNDS} changes in ${took.padStart(4)} s, `
    + `tried again ${String(times).padStart(4)} times, wards seen empty: ${empty.size}`);
}
await db.end();
