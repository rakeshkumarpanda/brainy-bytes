//@note The eight phones are async functions, and each of them has a connection of its own. Node.js runs them one piece at a time, but the database sees eight clients that compete for one chat. The function mulberry32 is a small random generator with a seed.
//@varies The random numbers of TypeScript are others than those of Python, so another number of messages is sent twice. The conclusions are the same.
// Numbers for messages on a real Postgres: a global counter that hides a message, and a counter for each chat.
import pg from "pg";

async function connect(): Promise<pg.Client> {
  const client = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
  await client.connect();
  return client;
}

const db = await connect();
//@ The usual automatic number, one counter for the whole table.
await db.query("CREATE TABLE simple (id bigserial PRIMARY KEY, body text)");
await db.query("CREATE TABLE chat (id int PRIMARY KEY, last int NOT NULL DEFAULT 0)");
await db.query(`CREATE TABLE message (chat int, n int, client_id text, body text,
                PRIMARY KEY (chat, n), UNIQUE (chat, client_id))`);
await db.query("INSERT INTO chat VALUES (1), (2)");

console.log("one counter for everything");
const a = await connect(), b = await connect();
await a.query("BEGIN");
await b.query("BEGIN");
const INSERT = "INSERT INTO simple (body) VALUES ($1) RETURNING id";
console.log("  A takes number", (await a.query(INSERT, ["from A"])).rows[0].id, "and is slow");
console.log("  B takes number", (await b.query(INSERT, ["from B"])).rows[0].id, "and is fast");
await b.query("COMMIT");
//@ The phone remembers the largest number that it has seen.
const seen = (await db.query("SELECT max(id) AS id FROM simple")).rows[0].id;
console.log("  the phone loads everything and remembers", seen);
await a.query("COMMIT");
//@ And later it asks only for what is larger.
const news = await db.query("SELECT id, body FROM simple WHERE id > $1", [seen]);
const all = await db.query("SELECT id FROM simple");
console.log("  A is done. News after", seen, "for the phone:", news.rows, "but the table holds", all.rowCount);

type Sent = { n: number; fresh: boolean };

async function send(con: pg.Client, chat: number, clientId: string, body: string): Promise<Sent> {
  await con.query("BEGIN");
  try {
    //@ Whoever wants to write into this chat waits here for the one before him.
    const row = await con.query<{ last: number }>("SELECT last FROM chat WHERE id = $1 FOR UPDATE", [chat]);      // wait for your turn
    const old = await con.query<{ n: number }>("SELECT n FROM message WHERE chat = $1 AND client_id = $2", [chat, clientId]);
    //@ The id of the phone is known: give the old number back and write nothing.
    if (old.rows.length > 0) return { n: old.rows[0].n, fresh: false };
    const n = row.rows[0].last + 1;
    await con.query("INSERT INTO message VALUES ($1, $2, $3, $4)", [chat, n, clientId, body]);
    await con.query("UPDATE chat SET last = $2 WHERE id = $1", [chat, n]);
    return { n, fresh: true };
  } finally {
    await con.query("COMMIT");                       // after an error this rolls back
  }
}

// A random generator with a seed: the same seed gives the same numbers in every run.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

let repeats = 0, correct = 0;

async function phone(number: number): Promise<void> {
  const random = mulberry32(number);
  const con = await connect();
  for (let i = 0; i < 100; i++) {
    const key = `p${number}-${i}`;
    const { n } = await send(con, 1, key, "hello");
    //@ Three of ten messages are sent a second time.
    if (random() < 0.3) {                            // no answer, so once more
      repeats += 1;
      const again = await send(con, 1, key, "hello");
      if (again.n === n && !again.fresh) correct += 1;
    }
  }
  await con.end();
}

console.log("\na counter for each chat, 8 phones write 100 messages each into chat 1");
await Promise.all([0, 1, 2, 3, 4, 5, 6, 7].map(phone));
type Stored = { count: number; low: number; high: number };
const stored = await db.query<Stored>("SELECT count(*)::int AS count, min(n) AS low, max(n) AS high FROM message WHERE chat = 1");
const { count, low, high } = stored.rows[0];
console.log(`  800 messages, ${repeats} of them sent twice`);
console.log(`  stored: ${count}, numbers from ${low} to ${high}, so there is no hole and no double`);
console.log("  every repetition got the old number back:", correct === repeats);
console.log("  chat 2 was not touched, its last number is", (await db.query("SELECT last FROM chat WHERE id = 2")).rows[0].last);
await Promise.all([db.end(), a.end(), b.end()]);
