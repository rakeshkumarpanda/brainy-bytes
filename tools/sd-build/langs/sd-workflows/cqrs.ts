// One list of events, two pictures made from it. One is late, one is wrong and is painted again.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE event (nr int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, type text, data jsonb)");
//@ How far each picture has read.
await db.query("CREATE TABLE place (reader text PRIMARY KEY, nr int)");

async function happened(type: "Ordered" | "Cancelled", data: { dish: string }): Promise<number> {
  return (await db.query("INSERT INTO event (type, data) VALUES ($1, $2) RETURNING nr", [type, data])).rows[0].nr;
}

async function counts(table: string): Promise<Record<string, number>> {
  const { rows } = await db.query(`SELECT dish, sold FROM ${table} ORDER BY dish`);
  return Object.fromEntries(rows.map(row => [row.dish, row.sold]));
}

/** Reads the events in order and keeps one table. Table and place change in one transaction. */
class Picture {
  readonly table: string;
  readonly countCancelled: boolean;

  constructor(table: string, countCancelled: boolean) {
    this.table = table;
    this.countCancelled = countCancelled;
  }

  async create(): Promise<this> {
    await db.query(`CREATE TABLE ${this.table} (dish text PRIMARY KEY, sold int)`);
    await db.query("INSERT INTO place VALUES ($1, 0)", [this.table]);
    return this;
  }

  async place(): Promise<number> {
    return (await db.query("SELECT nr FROM place WHERE reader = $1", [this.table])).rows[0].nr;
  }

  async catchUp(atMost = 1000): Promise<number> {
    //@ The table and the place change together, so nothing is counted twice after a crash.
    await db.query("BEGIN");
    try {
      const { rows } = await db.query("SELECT nr, type, data FROM event WHERE nr > $1 ORDER BY nr LIMIT $2", [await this.place(), atMost]);
      for (const { type, data } of rows) {
        //@ With countCancelled the cancellation is ignored. This is the mistake.
        const change = type === "Ordered" ? 1 : this.countCancelled ? 0 : -1;
        await db.query(`INSERT INTO ${this.table} VALUES ($1, $2) ON CONFLICT (dish) DO UPDATE SET sold = ${this.table}.sold + $2`,
          [data.dish, change]);
      }
      //@ The same transaction as the counts.
      if (rows.length > 0) await db.query("UPDATE place SET nr = $1 WHERE reader = $2", [rows.at(-1).nr, this.table]);
      await db.query("COMMIT");
      return rows.length;
    } catch (error) {
      await db.query("ROLLBACK");
      throw error;
    }
  }

  show(): Promise<Record<string, number>> {
    return counts(this.table);
  }
}

const sales = await new Picture("sales", true).create();     // the programmer forgot that orders can be cancelled
for (const dish of ["dosa", "idli", "dosa", "vada", "dosa"]) await happened("Ordered", { dish });
await happened("Cancelled", { dish: "dosa" });
await sales.catchUp();
console.log("picture:", await sales.show());

//@ The write side returns the number of the new event.
const mine = await happened("Ordered", { dish: "idli" });
console.log(`my order is event ${mine}, the picture is at ${await sales.place()}:`, await sales.show());
//@ Wait for the picture, not for a fixed time.
while (await sales.place() < mine) await sales.catchUp(1);   // wait until the picture has seen my own change
console.log(`after waiting, the picture is at ${await sales.place()}:`, await sales.show());

//@ A second picture, painted from event 1.
const better = await new Picture("sales_v2", false).create();    // a new table beside the old one
let rounds = 0;
while (await better.catchUp(3) > 0) rounds += 1;
console.log(`painted again in ${rounds} rounds:`, await better.show());
await db.query("BEGIN");
await db.query("DROP TABLE sales");
//@ Both changes become visible in one moment.
await db.query("ALTER TABLE sales_v2 RENAME TO sales");
await db.query("COMMIT");
console.log("readers now see:", await counts("sales"));
await db.end();
