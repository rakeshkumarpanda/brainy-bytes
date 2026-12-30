// 3.4 Encoding and schema evolution
// Program "rollout" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node rollout.ts (Node.js 22.18 or newer).

// Renaming a column while an old and a new version of the program are running at the same time.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();

async function oldProgram(name: string): Promise<string[]> {    // knows only the column name
  await db.query("INSERT INTO person (name) VALUES ($1)", [name]);
  return (await db.query("SELECT name FROM person ORDER BY id")).rows.map((row) => row.name);
}

async function newProgram(name: string): Promise<string[]> {    // knows only the column full_name
  await db.query("INSERT INTO person (full_name) VALUES ($1)", [name]);
  return (await db.query("SELECT full_name FROM person ORDER BY id")).rows.map((row) => row.full_name);
}

async function attempt(label: string, program: (name: string) => Promise<string[]>, name: string) {
  try {
    console.log(`  ${label}:`, await program(name));
  } catch (error) {
    if (!(error instanceof pg.DatabaseError)) throw error;
    console.log(`  ${label}:`, error.message);
  }
}

const START = "DROP TABLE IF EXISTS person; CREATE TABLE person (id serial, name text); INSERT INTO person (name) VALUES ('Asha')";

console.log("rename in one step");
await db.query(START);
await db.query("ALTER TABLE person RENAME COLUMN name TO full_name");
await attempt("old program", oldProgram, "Bilal");
await attempt("new program", newProgram, "Chen");

console.log("expand, copy, contract");
await db.query(START);
await db.query("ALTER TABLE person ADD COLUMN full_name text");  // expand: nobody is disturbed
await db.query(`
    CREATE FUNCTION keep_both() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        NEW.full_name := coalesce(NEW.full_name, NEW.name);
        NEW.name := coalesce(NEW.name, NEW.full_name);
        RETURN NEW;
    END $$;
    CREATE TRIGGER keep_both BEFORE INSERT ON person FOR EACH ROW EXECUTE FUNCTION keep_both();
`);
await db.query("UPDATE person SET full_name = name WHERE full_name IS NULL");         // copy the old rows
await attempt("old program", oldProgram, "Bilal");
await attempt("new program", newProgram, "Chen");
await attempt("old program", oldProgram, "Dina");
await db.query("DROP TRIGGER keep_both ON person; ALTER TABLE person DROP COLUMN name");   // contract: only when
await attempt("new program", newProgram, "Emil");                                          // no old program is left
await db.end();
