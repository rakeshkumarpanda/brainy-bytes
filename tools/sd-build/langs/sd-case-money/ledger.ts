//@note The eight friends who send money at the same time are async functions, each with a connection of its own. The transactions still meet inside Postgres, since every one of them waits only for its own answers.
// A wallet on a double entry ledger, in a real Postgres. The database itself refuses money that comes from nowhere.
import pg from "pg";

type Lines = Record<string, number>;                           // account -> amount in paise

async function connect(): Promise<pg.Client> {
  const con = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
  await con.connect();
  return con;
}

const db = await connect();
await db.query(`
  CREATE TABLE account (name text PRIMARY KEY, balance bigint NOT NULL DEFAULT 0, may_go_below_zero bool NOT NULL,
                        //@ A wallet can never fall below zero. Only the account of the bank may.
                        CHECK (may_go_below_zero OR balance >= 0));
  CREATE TABLE entry (transfer bigint NOT NULL, account text NOT NULL REFERENCES account, amount bigint NOT NULL, note text);
  CREATE FUNCTION adds_up() RETURNS trigger LANGUAGE plpgsql AS $$
  BEGIN
      //@ The heart of the ledger: all lines of a transfer together are zero.
      IF (SELECT sum(amount) FROM entry WHERE transfer = NEW.transfer) <> 0 THEN
          RAISE EXCEPTION 'transfer % does not add up to zero', NEW.transfer;
      END IF;
      RETURN NULL;
  END $$;
  //@ Checked at the end of the transaction, since after the first line the sum cannot be zero yet.
  CREATE CONSTRAINT TRIGGER adds_up AFTER INSERT ON entry DEFERRABLE INITIALLY DEFERRED
      FOR EACH ROW EXECUTE FUNCTION adds_up();
  CREATE INDEX ON entry (transfer);
  //@ A line that has been written stays as it is. The database ignores every attempt to change it.
  CREATE RULE no_update AS ON UPDATE TO entry DO INSTEAD NOTHING;
  CREATE RULE no_delete AS ON DELETE TO entry DO INSTEAD NOTHING;
  INSERT INTO account (name, may_go_below_zero) VALUES
      ('bank', true), ('asha', false), ('bela', false), ('chen', false), ('shop', false), ('fees', false);
`);

/** Plus means the account gets the money, minus means it gives it. */
async function transfer(con: pg.Client, number: number, lines: Lines, note: string): Promise<void> {
  await con.query("BEGIN");
  try {
    //@ Always the same order of accounts, so two transfers never wait for each other in a circle.
    for (const name of Object.keys(lines).sort()) {            // always in the same order, so no deadlock
      await con.query("UPDATE account SET balance = balance + $1 WHERE name = $2", [lines[name], name]);
      await con.query("INSERT INTO entry VALUES ($1, $2, $3, $4)", [number, name, lines[name], note]);
    }
    await con.query("COMMIT");
  } catch (e) {
    await con.query("ROLLBACK");
    throw e;
  }
}

async function balances(): Promise<string> {
  const { rows } = await db.query("SELECT name, balance FROM account ORDER BY name");
  return rows.map((a) => `${a.name} ${(a.balance / 100).toFixed(2)}`).join(", ");
}

await transfer(db, 1, { bank: -100_000, asha: 100_000 }, "Asha loads her wallet");
await transfer(db, 2, { asha: -45_000, shop: 44_100, fees: 900 }, "teapot, 2 percent fee");
console.log(await balances());

const wrongOnes: [number, Lines][] = [[3, { asha: -90_000, shop: 90_000 }], [4, { asha: -100, shop: 99 }]];
for (const [number, lines] of wrongOnes) {
  try {
    await transfer(db, number, lines, "wrong");
  } catch (e) {
    if (!(e instanceof pg.DatabaseError)) throw e;
    console.log(`transfer ${number} refused:`, e.message.replace('new row for relation "account" violates ', ""));
  }
}

await transfer(db, 5, { shop: -44_100, fees: -900, asha: 45_000 }, "takes back transfer 2");
console.log(await balances());

// A random generator with a seed: the same seed gives the same numbers in every run.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

async function busy(seed: number): Promise<void> {
  const dice = mulberry32(seed), con = await connect(), friends = ["asha", "bela", "chen"];
  for (let n = 0; n < 100; n++) {
    const i = Math.floor(dice() * 3), a = friends[i];
    const b = friends[(i + 1 + Math.floor(dice() * 2)) % 3];   // one of the other two
    const amount = 1 + Math.floor(dice() * 29_999);
    try {
      await transfer(con, 1000 * seed + n, { [a]: -amount, [b]: amount }, "between friends");
    } catch (e) {
      // 23514 is the code of a broken check: not enough money, nothing happened
      if (!(e instanceof pg.DatabaseError) || e.code !== "23514") throw e;
    }
  }
  await con.end();
}

await Promise.all([1, 2, 3, 4, 5, 6, 7, 8].map(busy));
const { total, lowest } = (await db.query("SELECT sum(balance) AS total, min(balance) FILTER (WHERE name <> 'bank') AS lowest FROM account")).rows[0];
const { wrong } = (await db.query(`SELECT count(*) AS wrong FROM account a WHERE balance <>
                                   (SELECT coalesce(sum(amount), 0) FROM entry e WHERE e.account = a.name)`)).rows[0];
console.log("after 800 attempts on 8 connections: sum of all accounts", Number(total));
console.log("any wallet below zero?", Number(lowest) < 0, "  balances that do not match their entries:", Number(wrong));
await db.end();
