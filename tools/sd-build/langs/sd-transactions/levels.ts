//@note The package pg opens no transaction by itself, so every accident begins with BEGIN on both connections. The error of the database has the field code with the number 40001.
// Five accidents, played at all levels on a real Postgres. Which ones are possible, and what stops the others?
import pg from "pg";

const URL = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const LEVELS = ["READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"];

async function connect(): Promise<pg.Client> {
  const c = new pg.Client({ connectionString: URL });
  await c.connect();
  return c;
}

/** The first value of the first row. */
async function number(c: pg.Client, sql: string): Promise<number> {
  const answer = await c.query<number[]>({ text: sql, rowMode: "array" });
  return Number(answer.rows[0][0]);
}

const ASHA = "SELECT money FROM account WHERE name = 'asha'";
type Accident = (a: pg.Client, b: pg.Client) => Promise<boolean>;

//@ Each accident is a small play with two actors. It returns true if the accident happened.
const dirtyRead: Accident = async (a, b) => {
  await a.query("UPDATE account SET money = 0 WHERE name = 'asha'");
  const seen = await number(b, ASHA);
  await a.query("ROLLBACK");
  return seen === 0;
};

const secondLook: Accident = async (a, b) => {
  const first = await number(b, ASHA);
  await a.query("UPDATE account SET money = 50 WHERE name = 'asha'");
  await a.query("COMMIT");
  return (await number(b, ASHA)) !== first;
};

const phantom: Accident = async (a, b) => {
  const first = await number(b, "SELECT count(*) FROM account");
  await a.query("INSERT INTO account VALUES ('chen', 10)");
  await a.query("COMMIT");
  return (await number(b, "SELECT count(*) FROM account")) !== first;
};

const lostUpdate: Accident = async (a, b) => {
  const x = await number(a, ASHA), y = await number(b, ASHA);
  await a.query("UPDATE account SET money = $1 WHERE name = 'asha'", [x + 10]);
  await a.query("COMMIT");
  await b.query("UPDATE account SET money = $1 WHERE name = 'asha'", [y + 10]);
  await b.query("COMMIT");
  return (await number(a, ASHA)) !== 120;
};

//@ Each one checks a sum and changes only its own row.
/** Rule: both accounts together never below 0. Each one checks the sum and then takes 150 from its own account. */
const writeSkew: Accident = async (a, b) => {
  const total = "SELECT sum(money) FROM account";
  const fineA = (await number(a, total)) >= 150, fineB = (await number(b, total)) >= 150;
  if (fineA) await a.query("UPDATE account SET money = money - 150 WHERE name = 'asha'");
  if (fineB) await b.query("UPDATE account SET money = money - 150 WHERE name = 'bilal'");
  await a.query("COMMIT");
  await b.query("COMMIT");
  return (await number(a, total)) < 0;
};

const setup = await connect();
const accidents = { dirty_read: dirtyRead, second_look: secondLook, phantom, lost_update: lostUpdate, write_skew: writeSkew };
console.log(" ".repeat(17) + Object.keys(accidents).map(name => name.padStart(13)).join(""));
for (const level of LEVELS) {
  const row: string[] = [];
  for (const accident of Object.values(accidents)) {
    await setup.query("DROP TABLE IF EXISTS account");
    await setup.query("CREATE TABLE account (name text PRIMARY KEY, money int)");
    await setup.query("INSERT INTO account VALUES ('asha', 100), ('bilal', 100)");
    const a = await connect(), b = await connect();
    for (const c of [a, b]) {
      //@ All transactions of this connection run at this level.
      await c.query("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL " + level);
      await c.query("BEGIN");
    }
    try {
      row.push((await accident(a, b)) ? "happens" : "no");
    } catch (e) {
      //@ The error 40001. The database refuses in order to protect you.
      if (!(e instanceof pg.DatabaseError && e.code === "40001")) throw e;
      row.push("refused");
    }
    await a.end();
    await b.end();
  }
  console.log(level.padEnd(17) + row.map(r => r.padStart(13)).join(""));
}
await setup.end();
