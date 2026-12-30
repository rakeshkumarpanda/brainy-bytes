//@note Node has one thread, and the two workers are two async functions that take turns at every await. A lock is still needed, because the writer can come between two steps of the move. The small class Lock hands it out in the order of asking.
// Twelve small shards on two databases become twelve small shards on three, while somebody keeps writing.
import { setTimeout as sleep } from "node:timers/promises";
import pg from "pg";

const URL_TEXT = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
//@ The boxes. A row is assigned to a box for ever, and only the box changes its house.
const SMALL = 12;  // logical shards. This number never changes.
type Letter = "a" | "b" | "c";
const LETTERS: Letter[] = ["a", "b", "c"];
const base = new URL(URL_TEXT).pathname.slice(1);

async function connect(database: string): Promise<pg.Client> {
  const url = new URL(URL_TEXT);
  url.pathname = database;
  const client = new pg.Client({ connectionString: url.href });
  await client.connect();
  return client;
}

async function connectAll(): Promise<Record<Letter, pg.Client>> {
  const [a, b, c] = await Promise.all(LETTERS.map(letter => connect(`${base}_${letter}`)));
  return { a, b, c };
}

async function create(db: pg.Client, s: number): Promise<void> {
  await db.query(`CREATE SCHEMA s${s}`);
  await db.query(`CREATE TABLE s${s}.page (workspace int, id int, version int, PRIMARY KEY (workspace, id))`);
}

class Lock {
  private last: Promise<void> = Promise.resolve();

  /** Waits for its turn and returns the function that gives the lock back. */
  async acquire(): Promise<() => void> {
    const before = this.last;
    const { promise, resolve } = Promise.withResolvers<void>();
    this.last = promise;
    await before;
    return resolve;
  }
}

type Page = { workspace: number; id: number; version: number };

const admin = await connect(base);
try {
  for (const letter of LETTERS) await admin.query(`CREATE DATABASE ${base}_${letter}`);
  const db = await connectAll();
  const shards = Array.from({ length: SMALL }, (_, s) => s);
  //@ The list on the wall.
  const where: Letter[] = shards.map(s => (s % 2 ? "b" : "a"));  // the map: small shard -> database
  for (const s of shards) await create(db[where[s]], s);
  const lock = shards.map(() => new Lock());
  const truth = new Map<string, number>();
  let stop = false, slowest = 0;

  async function writer(): Promise<void> {
    const me = await connectAll();
    for (let n = 1; !stop; n++) {
      const workspace = n % 60, page = n % 7;
      const s = workspace % SMALL;  // in real life the hash of the workspace id
      const began = performance.now();
      //@ In a real system the router holds back writes for this one shard, or the database takes a lock.
      const release = await lock[s].acquire();  // stands for the short stop of one small shard
      await me[where[s]].query(`INSERT INTO s${s}.page VALUES ($1, $2, $3) ON CONFLICT (workspace, id)
        DO UPDATE SET version = excluded.version`, [workspace, page, n]);
      truth.set(`${workspace}/${page}`, n);
      release();
      slowest = Math.max(slowest, performance.now() - began);
    }
    for (const client of Object.values(me)) await client.end();
  }

  async function move(s: number, to: Letter): Promise<void> {
    const old = db[where[s]], target = db[to];
    await create(target, s);
    let seen = 0, release = () => {};
    //@ Three rounds. The first two run while the writer goes on.
    for (const lastRound of [false, false, true]) {  // copy, copy what changed since then, then the last bit
      if (lastRound) release = await lock[s].acquire();
      //@ Only what is newer than the last round. A real tool reads the changes from the log.
      const { rows } = await old.query<Page>(`SELECT * FROM s${s}.page WHERE version > $1`, [seen]);
      for (const row of rows) {
        //@ The condition at the end: never write something old over something new.
        await target.query(`INSERT INTO s${s}.page VALUES ($1, $2, $3) ON CONFLICT (workspace, id)
          DO UPDATE SET version = excluded.version WHERE page.version < excluded.version`, [row.workspace, row.id, row.version]);
      }
      seen = Math.max(seen, ...rows.map(row => row.version));
    }
    where[s] = to;  // one entry in the map changes
    release();
    await old.query(`DROP SCHEMA s${s} CASCADE`);
  }

  const houses = () => Object.fromEntries(LETTERS.map(letter => [letter, shards.filter(s => where[s] === letter)]));

  const writing = writer();
  await sleep(500);
  console.log("before:", houses());
  for (const s of [8, 9, 10, 11]) await move(s, "c");
  console.log("after: ", houses());
  await sleep(300);
  stop = true;
  await writing;

  let same = 0, found = 0;
  for (const s of shards) {
    const { rows } = await db[where[s]].query<Page>(`SELECT * FROM s${s}.page`);
    found += rows.length;
    same += rows.filter(row => truth.get(`${row.workspace}/${row.id}`) === row.version).length;
  }
  console.log("pages written:", truth.size, " all there with the newest version:", found === truth.size && same === truth.size);
  console.log("small shards moved: 4 of 12, longest wait of a writer below half a second:", slowest < 500);
  for (const client of Object.values(db)) await client.end();
} finally {
  for (const letter of LETTERS) await admin.query(`DROP DATABASE IF EXISTS ${base}_${letter} WITH (FORCE)`);
  await admin.end();
}
