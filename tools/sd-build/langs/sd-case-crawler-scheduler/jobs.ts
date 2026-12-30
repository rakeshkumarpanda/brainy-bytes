//@note A worker is an async function with a connection of its own. One Node.js process serves all eight, because they spend nearly all their time waiting for Postgres. The package pg gives a bigserial number as text, which is fine for a name.
// An alarm clock for many machines: two schedulers, workers that borrow a job, and one worker that wakes up too late.
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const con = new pg.Client({ connectionString });
  await con.connect();
  return con;
}

const db = await connect();
//@ One row for each run. The job and the planned time together are unique.
await db.query(`CREATE TABLE run (id bigserial PRIMARY KEY, job text NOT NULL, planned int NOT NULL,
                                  state text NOT NULL DEFAULT 'waiting', until int NOT NULL DEFAULT 0,
                                  token int NOT NULL DEFAULT 0, result text, UNIQUE (job, planned))`);

type Loan = { id: string; job: string; token: number };

/** A scheduler writes down that this job is due. The key is the job and the planned time. */
async function plan(con: pg.Client, job: string, planned: number): Promise<number | null> {
  //@ Ten schedulers can call this. One row is the result.
  return (await con.query("INSERT INTO run (job, planned) VALUES ($1, $2) ON CONFLICT DO NOTHING", [job, planned])).rowCount;
}

/** A worker borrows the oldest run that is due and that nobody holds. Rows locked by others are skipped. */
async function take(con: pg.Client, now: number, lease = 60): Promise<Loan | undefined> {
  //@ Borrow: set the end and count the number up.
  const answer = await con.query<Loan>(`
      UPDATE run SET state = 'running', until = $2, token = token + 1 WHERE id = (
          SELECT id FROM run WHERE planned <= $1 AND (state = 'waiting' OR (state = 'running' AND until <= $1))
          ORDER BY planned, id LIMIT 1 FOR UPDATE SKIP LOCKED)
      RETURNING id, job, token`, [now, now + lease]);
  return answer.rows[0];
}

/** The result counts only if the run still carries the number that this worker got. */
async function finish(con: pg.Client, loan: Loan, result: string): Promise<number | null> {
  //@ The number decides whether this worker still has a say.
  const sql = "UPDATE run SET state = 'done', result = $1 WHERE id = $2 AND token = $3 AND state = 'running'";
  return (await con.query(sql, [result, loan.id, loan.token])).rowCount;
}

console.log("two schedulers plan the invoice run of minute 0:", await plan(db, "invoices", 0), "and", await plan(db, "invoices", 0), "row");
const a = (await take(db, 5))!;
console.log("  5 s  worker A borrows", a.job, "with number", a.token, "until second 65, and then stands still");
console.log(" 30 s  worker B looks for work:", await take(db, 30));
const b = (await take(db, 70))!;
console.log(" 70 s  worker B borrows", b.job, "with number", b.token);
console.log(" 90 s  worker B finishes: ", await finish(db, b, "sent by B"), "row changed");
console.log(" 95 s  worker A wakes up: ", await finish(db, a, "sent by A"), "rows changed");
console.log("       the run says:", (await db.query("SELECT state, result FROM run")).rows[0]);

for (let n = 0; n < 400; n++) await plan(db, `report ${n}`, 100);
const got: string[] = [];

async function worker(): Promise<void> {
  const con = await connect();
  for (let loan = await take(con, 100); loan; loan = await take(con, 100)) {
    if (await finish(con, loan, "ok") !== 1) throw new Error("somebody else has this run");
    got.push(loan.id);
  }
  await con.end();
}

await Promise.all(Array.from({ length: 8 }, worker));
const waiting = (await db.query("SELECT count(*)::int AS n FROM run WHERE state <> 'done'")).rows[0].n;
console.log("eight workers, 400 runs due at once: done", got.length, "  done twice", got.length - new Set(got).size, "  still waiting", waiting);
await db.end();
