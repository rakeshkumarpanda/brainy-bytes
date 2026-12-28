//@note A transaction is made with the commands BEGIN and COMMIT on one connection. The rowCount of the first INSERT is 0 when the event was known before.
// Notifications on a real Postgres: a repeated event, a bundle of likes, and a worker that dies at the worst moment.
import pg from "pg";

const db = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
await db.connect();
await db.query("CREATE TABLE seen (event_id text PRIMARY KEY)");
await db.query(`
  CREATE TABLE notice (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id text, topic text, people int, last_who text, state text DEFAULT 'waiting')`);
//@ For each person and topic there can be only one bundle that is still waiting.
await db.query("CREATE UNIQUE INDEX one_open_bundle ON notice (user_id, topic) WHERE state = 'waiting'");

/** Writes the event and the bundle, both or none. Returns the size of the bundle, or null if the event is known. */
async function save(eventId: string, user: string, topic: string, who: string): Promise<number | null> {
  await db.query("BEGIN");                                     // both rows or none
  try {
    //@ The inbox pattern: an event id can be written down only once.
    const fresh = await db.query("INSERT INTO seen VALUES ($1) ON CONFLICT DO NOTHING", [eventId]);
    let people: number | null = null;
    if (fresh.rowCount === 1) {
      //@ If a bundle waits already, make it larger instead of adding a new one.
      const bundle = await db.query<{ people: number }>(`
        INSERT INTO notice (user_id, topic, people, last_who) VALUES ($1, $2, 1, $3)
        ON CONFLICT (user_id, topic) WHERE state = 'waiting'
        DO UPDATE SET people = notice.people + 1, last_who = excluded.last_who
        RETURNING people`, [user, topic, who]);
      people = bundle.rows[0].people;
    }
    await db.query("COMMIT");
    return people;
  } catch (error) {
    await db.query("ROLLBACK");
    throw error;
  }
}

async function event(eventId: string, user: string, topic: string, who: string): Promise<void> {
  const people = await save(eventId, user, topic, who);
  if (people === null) console.log(`  ${eventId} known already, nothing to do`);
  else console.log(`  ${eventId} ${who} likes ${topic}: the bundle holds ${people}`);
}

const screen = new Map<string, string>();                      // what the phone shows: one line for each collapse id
let sounds = 0;

function pushService(collapseId: string, text: string): void {
  sounds += 1;
  //@ The phone replaces an older line that has the same collapse id.
  screen.set(collapseId, text);
}

type Notice = { id: string; user_id: string; topic: string; people: number; last_who: string };

async function worker(name: string, dies = false): Promise<void> {
  //@ Several workers can take work without waiting for each other.
  const waiting = await db.query<Notice>("SELECT id, user_id, topic, people, last_who FROM notice WHERE state = 'waiting' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED");
  if (waiting.rows.length === 0) {
    console.log(`  ${name}: nothing waits`);
    return;
  }
  const { id, user_id, topic, people, last_who } = waiting.rows[0];
  const text = people === 1 ? `${last_who} likes ${topic}` : `${last_who} and ${people - 1} others like ${topic}`;
  pushService(`${user_id}/${topic}`, text);
  console.log(`  ${name} sent: ${text}`);
  if (dies) {
    console.log(`  ${name} dies before it can write that down`);
    return;
  }
  await db.query("UPDATE notice SET state = 'sent' WHERE id = $1", [id]);
}

console.log("events arrive");
for (const [number, who] of [[1, "asha"], [2, "carl"], [2, "carl"], [3, "dev"]] as const) {
  await event(`e${number}`, "ben", "your photo", who);
}
console.log("the workers");
await worker("worker 1", true);
await worker("worker 2");
await worker("worker 2");
console.log("the phone of Ben made", sounds, "sounds and shows", [...screen.values()]);
await db.end();
