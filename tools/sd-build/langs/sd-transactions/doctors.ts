// At least one doctor must be on call. Two doctors go home at the same moment.
import pg from "pg";

const URL = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";

async function connect(): Promise<pg.Client> {
  const c = new pg.Client({ connectionString: URL });
  await c.connect();
  return c;
}

/** The last lines of the program. Returns false if the database refuses. */
async function goHome(c: pg.Client, name: string): Promise<boolean> {
  try {
    //@ Everybody changes only his own row.
    await c.query("UPDATE doctor SET on_call = false WHERE name = $1", [name]);
    await c.query("COMMIT");
    console.log(`   ${name} goes home, COMMIT ok`);
    return true;
  } catch (e) {
    if (!(e instanceof pg.DatabaseError && e.code === "40001")) throw e;
    await c.query("ROLLBACK");
    console.log(`   ${name}: ERROR ${e.code}: ${e.message}`);
    return false;
  }
}

async function howMany(c: pg.Client, name: string): Promise<number> {
  //@ The rule is checked here, against the picture of this transaction.
  const answer = await c.query<{ n: number }>("SELECT count(*)::int AS n FROM doctor WHERE on_call");
  console.log(`   ${name} counts ${answer.rows[0].n} doctors on call`);
  return answer.rows[0].n;
}

async function night(db: pg.Client, level: string): Promise<void> {
  await db.query("DROP TABLE IF EXISTS doctor");
  await db.query("CREATE TABLE doctor (name text PRIMARY KEY, on_call boolean)");
  await db.query("INSERT INTO doctor VALUES ('Asha', true), ('Bilal', true)");
  const asha = await connect(), bilal = await connect();
  console.log(level);

  //@ We write BEGIN and COMMIT ourselves, so that you see where the error comes.
  const begin = (c: pg.Client) => c.query("BEGIN ISOLATION LEVEL " + level);

  await begin(asha);
  await begin(bilal);
  if ((await howMany(asha, "Asha")) >= 2 && (await howMany(bilal, "Bilal")) >= 2) {
    await goHome(asha, "Asha");
    if (!(await goHome(bilal, "Bilal"))) {
      //@ Repeat everything, including the check. Repeating only the UPDATE would be wrong.
      await begin(bilal);                      // try again from the start, with a fresh look
      if ((await howMany(bilal, "Bilal")) < 2) {
        console.log("   Bilal stays");
        await bilal.query("COMMIT");
      }
    }
  }
  const left = await db.query<{ name: string }>("SELECT name FROM doctor WHERE on_call");
  console.log("   on call tonight:", left.rows.map(r => r.name).join(", ") || "NOBODY");
  await asha.end();
  await bilal.end();
}

const db = await connect();
await night(db, "REPEATABLE READ");
await night(db, "SERIALIZABLE");
await db.end();
