//@note The card of a document is a jsonb column, and the package pg turns it into an object by itself. The waiting changes of a device lie in a Map, which keeps the order in which they were made.
//@varies JSON.stringify writes no spaces, so the messages are a little smaller than in Python: 46 and 61 bytes for the changes in place of 50 and 67, and 99,939 bytes for the whole document in place of 100,341. The comparison is the same.
// Sync by differences on a real Postgres: a phone in a tunnel, a lost answer, and a tablet that slept too long.
import { isDeepStrictEqual } from "node:util";
import pg from "pg";

type Card = Record<string, string>;                                      // paragraph -> text

const db = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
await db.connect();
await db.query("CREATE TABLE doc (id int PRIMARY KEY, last int, oldest int, card jsonb)");
await db.query(`CREATE TABLE change (doc int, n int, change_id text, field text, value text,
                PRIMARY KEY (doc, n), UNIQUE (doc, change_id))`);
const start: Card = {};
for (let i = 1; i <= 200; i++) start[`p${i}`] = "x".repeat(500);         // 200 paragraphs of 500 letters
await db.query("INSERT INTO doc VALUES (1, 0, 0, $1)", [start]);

async function push(changeId: string, field: string, value: string): Promise<number> {
  await db.query("BEGIN");
  try {
    const { last } = (await db.query("SELECT last FROM doc WHERE id = 1 FOR UPDATE")).rows[0];
    const old = await db.query("SELECT n FROM change WHERE doc = 1 AND change_id = $1", [changeId]);
    //@ A repeated change is recognised by its id and gets its old number.
    if (old.rows.length > 0) return old.rows[0].n;
    await db.query("INSERT INTO change VALUES (1, $1, $2, $3, $4)", [last + 1, changeId, field, value]);
    await db.query("UPDATE doc SET last = last + 1, card = jsonb_set(card, $1, $2) WHERE id = 1", [[field], JSON.stringify(value)]);
    return last + 1;
  } finally {
    await db.query("COMMIT");                                            // after an error this rolls back
  }
}

type News = { last: number; whole: Card } | { last: number; changes: [field: string, value: string][] };

async function pull(have: number): Promise<News> {
  const { last, oldest, card } = (await db.query("SELECT last, oldest, card FROM doc WHERE id = 1")).rows[0];
  //@ This device is too far behind, the differences no longer exist.
  if (have < oldest) return { last, whole: card };                       // the changes in between are gone
  const changes = await db.query("SELECT field, value FROM change WHERE doc = 1 AND n > $1 ORDER BY n", [have]);
  return { last, changes: changes.rows.map((row) => [row.field, row.value]) };
}

class Device {
  readonly name: string;
  readonly card: Card = { ...start };
  private have = 0;
  private made = 0;
  private readonly waiting = new Map<string, { id: string; value: string }>();

  constructor(name: string) {
    this.name = name;
  }

  edit(field: string, value: string): void {
    this.made += 1;
    this.card[field] = value;
    this.waiting.set(field, { id: `${this.name}-${this.made}`, value });
  }

  async sync(answerLost = false): Promise<void> {
    const news = await pull(this.have);
    for (const [field, value] of "whole" in news ? Object.entries(news.whole) : news.changes) {
      //@ News about a field that I have changed myself are not shown.
      if (!this.waiting.has(field)) this.card[field] = value;            // my own change comes later and wins
    }
    this.have = news.last;
    for (const [field, { id, value }] of this.waiting) {
      const n = await push(id, field, value);
      //@ The change is saved, but the phone does not know it and keeps it in its list.
      if (answerLost) {
        console.log(`  ${this.name}: sent ${field}, saved as ${n}, and the answer is lost`);
        return;
      }
      this.waiting.delete(field);
      if (n === this.have + 1) this.have = n;                            // otherwise somebody wrote in between: ask again
    }
    const kind = "whole" in news ? "the whole document" : `${news.changes.length} changes`;
    const bytes = JSON.stringify(news).length.toLocaleString("en-US");
    console.log(`  ${this.name}: got ${kind}, ${bytes} bytes, has up to ${this.have}`);
  }
}

const phone = new Device("phone"), laptop = new Device("laptop"), tablet = new Device("tablet");
console.log("the phone is in a tunnel, both edit");
phone.edit("p1", "from the phone");
phone.edit("p7", "seven");
laptop.edit("p1", "from the laptop");
laptop.edit("p2", "two");
laptop.edit("p3", "three");
await laptop.sync();
console.log("the phone comes out, and its first answer is lost");
await phone.sync(true);
await phone.sync();
await laptop.sync();
console.log("  same document:", isDeepStrictEqual(phone.card, laptop.card), "and p1 is", JSON.stringify(phone.card.p1));
console.log("  changes stored:", (await db.query("SELECT n FROM change")).rowCount, "for 5 edits");
console.log("old changes are thrown away, then the tablet wakes up");
//@ The server may forget changes, because the current document contains them.
await db.query("DELETE FROM change WHERE n <= 4");
await db.query("UPDATE doc SET oldest = 4");
await tablet.sync();
console.log("  same document:", isDeepStrictEqual(tablet.card, laptop.card));
await db.end();
