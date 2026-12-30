// 3.4 Encoding and schema evolution
// Program "rollout" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// Renaming a column while an old and a new version of the program are running at the same time.
use postgres::{Client, Error, NoTls};

type Program = fn(&mut Client, &str) -> Result<Vec<String>, Error>;

fn old_program(db: &mut Client, name: &str) -> Result<Vec<String>, Error> {
    // knows only the column name
    db.execute("INSERT INTO person (name) VALUES ($1)", &[&name])?;
    Ok(db.query("SELECT name FROM person ORDER BY id", &[])?.iter().map(|row| row.get(0)).collect())
}

fn new_program(db: &mut Client, name: &str) -> Result<Vec<String>, Error> {
    // knows only the column full_name
    db.execute("INSERT INTO person (full_name) VALUES ($1)", &[&name])?;
    Ok(db.query("SELECT full_name FROM person ORDER BY id", &[])?.iter().map(|row| row.get(0)).collect())
}

fn attempt(db: &mut Client, label: &str, program: Program, name: &str) -> Result<(), Error> {
    match program(db, name) {
        Ok(names) => println!("  {label}: {names:?}"),
        Err(error) => match error.as_db_error() {
            Some(refused) => println!("  {label}: {}", refused.message()),
            None => return Err(error), // no answer from the database, for example a broken connection
        },
    }
    Ok(())
}

const START: &str =
    "DROP TABLE IF EXISTS person; CREATE TABLE person (id serial, name text); INSERT INTO person (name) VALUES ('Asha')";

fn main() -> Result<(), Error> {
    let dsn = std::env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;

    println!("rename in one step");
    db.batch_execute(START)?;
    db.batch_execute("ALTER TABLE person RENAME COLUMN name TO full_name")?;
    attempt(&mut db, "old program", old_program, "Bilal")?;
    attempt(&mut db, "new program", new_program, "Chen")?;

    println!("expand, copy, contract");
    db.batch_execute(START)?;
    db.batch_execute("ALTER TABLE person ADD COLUMN full_name text")?; // expand: nobody is disturbed
    db.batch_execute(
        "CREATE FUNCTION keep_both() RETURNS trigger LANGUAGE plpgsql AS $$
         BEGIN
             NEW.full_name := coalesce(NEW.full_name, NEW.name);
             NEW.name := coalesce(NEW.name, NEW.full_name);
             RETURN NEW;
         END $$;
         CREATE TRIGGER keep_both BEFORE INSERT ON person FOR EACH ROW EXECUTE FUNCTION keep_both();",
    )?;
    db.batch_execute("UPDATE person SET full_name = name WHERE full_name IS NULL")?; // copy the old rows
    attempt(&mut db, "old program", old_program, "Bilal")?;
    attempt(&mut db, "new program", new_program, "Chen")?;
    attempt(&mut db, "old program", old_program, "Dina")?;
    db.batch_execute("DROP TRIGGER keep_both ON person; ALTER TABLE person DROP COLUMN name")?; // contract: only when
    attempt(&mut db, "new program", new_program, "Emil") // no old program is left
}
