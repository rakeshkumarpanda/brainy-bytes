//@note The encryption comes from the module node:crypto. The two functions lock and unlock are the same as in the program of lesson two.
// A log that nobody may change, a backup that nobody may change, and a customer who wants to be forgotten.
import { createCipheriv, createDecipheriv, randomBytes } from "node:crypto";
import pg from "pg";

function lock(key: Buffer, text: string, label: string): Buffer {
  const nonce = randomBytes(12);
  const cipher = createCipheriv("aes-256-gcm", key, nonce).setAAD(Buffer.from(label));
  return Buffer.concat([nonce, cipher.update(text), cipher.final(), cipher.getAuthTag()]);
}

function unlock(key: Buffer, box: Buffer, label: string): string {
  const decipher = createDecipheriv("aes-256-gcm", key, box.subarray(0, 12), { authTagLength: 16 });
  decipher.setAAD(Buffer.from(label)).setAuthTag(box.subarray(-16));
  return decipher.update(box.subarray(12, -16), undefined, "utf8") + decipher.final("utf8");      // final throws if the seal is wrong
}

const db = new pg.Client({ connectionString: process.env.SD_PG_URL });
await db.connect();
//@ A small table with one key for each customer.
await db.query("CREATE TABLE keys (customer int PRIMARY KEY, key bytea)");
await db.query("CREATE TABLE events (id serial PRIMARY KEY, customer int, cents int, private bytea)");
//@ The database itself forbids changes of events.
await db.query("CREATE FUNCTION no() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'events are never changed'; END $$");
await db.query("CREATE TRIGGER fixed BEFORE UPDATE OR DELETE ON events FOR EACH ROW EXECUTE FUNCTION no()");

type Event = { customer: number; cents: number; private: Buffer };
type Keys = Map<number, Buffer>;

async function events(): Promise<Event[]> {
  return (await db.query("SELECT customer, cents, private FROM events ORDER BY id")).rows;
}

async function keys(): Promise<Keys> {
  const { rows } = await db.query("SELECT customer, key FROM keys");
  return new Map(rows.map(r => [r.customer, r.key]));
}

async function buy(customer: number, name: string, street: string, cents: number): Promise<void> {
  let key = (await keys()).get(customer);
  if (!key) {
    key = randomBytes(32);
    await db.query("INSERT INTO keys VALUES ($1, $2)", [customer, key]);
  }
  //@ Only the private part is encrypted.
  const locked = lock(key, JSON.stringify([name, street]), String(customer));
  await db.query("INSERT INTO events (customer, cents, private) VALUES ($1, $2, $3)", [customer, cents, locked]);
}

function show(events: Event[], keys: Keys): void {
  for (const { customer, cents, private: box } of events) {
    const key = keys.get(customer);
    //@ Without a key the event is still there, but the name is not.
    const who = key ? JSON.parse(unlock(key, box, String(customer)))[0] : "(forgotten)";
    console.log(`   customer ${customer}: ${cents} cents, ${who}`);
  }
}

await buy(1, "Asha", "Lake Road", 900);
await buy(2, "Ben", "Hill Street", 400);
await buy(2, "Ben", "Hill Street", 250);
//@ What the backup contains: the events, and in the bad case the keys as well.
const backup = await events(), backupWithKeys = await keys();
try {
  //@ The simple way is closed.
  await db.query("DELETE FROM events WHERE customer = 2");
} catch (e) {
  console.log("delete the rows:", (e as Error).message);
}

//@ One row is deleted. The events are not touched.
await db.query("DELETE FROM keys WHERE customer = 2");
console.log("the live system after the key of customer 2 is destroyed");
show(await events(), await keys());
const { rows: [{ sum }] } = await db.query("SELECT sum(cents) FROM events");
console.log("   sales are still right:", sum, "cents");
console.log("the old backup, opened with the keys of today");
show(backup, await keys());
console.log("the old backup, if the keys were saved in it as well");
//@ What happens if the keys were in the same backup.
show(backup, backupWithKeys);
await db.end();
