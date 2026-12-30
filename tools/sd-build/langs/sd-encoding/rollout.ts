//@note The package pg throws a DatabaseError if the database refuses a command. Several commands can stand in one text if there are no parameters.
// Renaming a column while an old and a new version of the program are running at the same time.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();

//@ Stores a person and returns the list, as the old version does.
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
//@ One command, one millisecond, and one broken program.
await db.query("ALTER TABLE person RENAME COLUMN name TO full_name");
await attempt("old program", oldProgram, "Bilal");
await attempt("new program", newProgram, "Chen");

console.log("expand, copy, contract");
await db.query(START);
//@ A new column without a value does not rewrite the table.
await db.query("ALTER TABLE person ADD COLUMN full_name text");  // expand: nobody is disturbed
await db.query(`
    CREATE FUNCTION keep_both() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        //@ coalesce takes the first value that is not null. Whichever column is empty gets the value of the other.
        NEW.full_name := coalesce(NEW.full_name, NEW.name);
        NEW.name := coalesce(NEW.name, NEW.full_name);
        RETURN NEW;
    END $$;
    CREATE TRIGGER keep_both BEFORE INSERT ON person FOR EACH ROW EXECUTE FUNCTION keep_both();
`);
//@ The rows from before the trigger.
await db.query("UPDATE person SET full_name = name WHERE full_name IS NULL");         // copy the old rows
await attempt("old program", oldProgram, "Bilal");
await attempt("new program", newProgram, "Chen");
await attempt("old program", oldProgram, "Dina");
//@ The last step, and the only one that cannot be taken back.
await db.query("DROP TRIGGER keep_both ON person; ALTER TABLE person DROP COLUMN name");   // contract: only when
await attempt("new program", newProgram, "Emil");                                          // no old program is left
await db.end();
