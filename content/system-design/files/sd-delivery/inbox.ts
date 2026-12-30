// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "inbox" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node inbox.ts (Node.js 22.18 or newer).

// The same event arrives more than once and in the wrong order. A stock program with and without an inbox.
import pg from "pg";

type Event = { id: string; item: string; pieces: number };

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE stock (item text PRIMARY KEY, pieces int)");
await db.query("CREATE TABLE inbox (event_id text PRIMARY KEY, done_at timestamptz DEFAULT now())");
await db.query("CREATE TABLE price (item text PRIMARY KEY, rupees int, version int)");

async function soldNaive(event: Event): Promise<void> {
  await db.query("UPDATE stock SET pieces = pieces - $1 WHERE item = $2", [event.pieces, event.item]);
}

async function sold(event: Event): Promise<void> {
  await db.query("BEGIN");
  try {
    const { rowCount } = await db.query("INSERT INTO inbox VALUES ($1) ON CONFLICT DO NOTHING", [event.id]);
    if (rowCount === 1) await soldNaive(event);
    await db.query("COMMIT");
  } catch (error) {
    await db.query("ROLLBACK");
    throw error;
  }
}

const arrived: Event[] = [
  { id: "e1", item: "tea", pieces: 2 }, { id: "e2", item: "tea", pieces: 1 },
  { id: "e2", item: "tea", pieces: 1 },                                       // the relay crashed after sending
  { id: "e1", item: "tea", pieces: 2 }, { id: "e2", item: "tea", pieces: 1 }, // our own restart
  { id: "e3", item: "tea", pieces: 4 },
];

for (const handler of [soldNaive, sold]) {
  await db.query("DELETE FROM stock");
  await db.query("INSERT INTO stock VALUES ('tea', 20)");
  for (const event of arrived) await handler(event);
  const left = (await db.query("SELECT pieces FROM stock")).rows[0].pieces;
  console.log(`${handler.name.padEnd(11)} ${arrived.length} deliveries of 3 events, 20 pieces became ${left}`);
}
const inbox = await db.query("SELECT event_id FROM inbox ORDER BY event_id");
console.log("in the inbox:", inbox.rows.map(row => row.event_id));

/** Says whether the price was taken. */
async function newPrice(item: string, rupees: number, version: number): Promise<boolean> {
  const { rowCount } = await db.query(`INSERT INTO price VALUES ($1, $2, $3)
    ON CONFLICT (item) DO UPDATE SET rupees = excluded.rupees, version = excluded.version
    WHERE price.version < excluded.version`, [item, rupees, version]);
  return rowCount === 1;
}

for (const [rupees, version] of [[40, 1], [45, 3], [42, 2], [45, 3]]) {
  const taken = await newPrice("tea", rupees, version);
  console.log(`price ${rupees}, version ${version}:`, taken ? "taken" : "ignored, it is not newer");
}
console.log("price of tea:", (await db.query("SELECT rupees FROM price")).rows[0].rupees);
await db.end();
