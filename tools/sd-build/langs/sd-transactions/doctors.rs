//@note The crate postgres has the method transaction, which commits or rolls back by itself. Here the program sends BEGIN and COMMIT as normal commands, so that every step can be seen.
// At least one doctor must be on call. Two doctors go home at the same moment.
use postgres::error::SqlState;
use postgres::{Client, Error, NoTls};
use std::env;

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Client::connect(&dsn, NoTls)
}

fn begin(c: &mut Client, level: &str) -> Result<(), Error> {
    //@ We write BEGIN and COMMIT ourselves, so that you see where the error comes.
    c.batch_execute(&format!("BEGIN ISOLATION LEVEL {level}"))
}

/// The last lines of the program. Returns false if the database refuses.
fn go_home(c: &mut Client, name: &str) -> Result<bool, Error> {
    //@ Everybody changes only his own row.
    let done = c
        .execute("UPDATE doctor SET on_call = false WHERE name = $1", &[&name])
        .and_then(|_| c.batch_execute("COMMIT"));
    match done {
        Ok(()) => {
            println!("   {name} goes home, COMMIT ok");
            Ok(true)
        }
        Err(e) => match e.as_db_error() {
            Some(refused) if *refused.code() == SqlState::T_R_SERIALIZATION_FAILURE => {
                c.batch_execute("ROLLBACK")?;
                println!("   {name}: ERROR {}: {}", refused.code().code(), refused.message());
                Ok(false)
            }
            _ => Err(e),
        },
    }
}

fn how_many(c: &mut Client, name: &str) -> Result<i64, Error> {
    //@ The rule is checked here, against the picture of this transaction.
    let n = c.query_one("SELECT count(*) FROM doctor WHERE on_call", &[])?.get(0);
    println!("   {name} counts {n} doctors on call");
    Ok(n)
}

fn night(db: &mut Client, level: &str) -> Result<(), Error> {
    db.batch_execute(
        "DROP TABLE IF EXISTS doctor;
         CREATE TABLE doctor (name text PRIMARY KEY, on_call boolean);
         INSERT INTO doctor VALUES ('Asha', true), ('Bilal', true)",
    )?;
    let (mut asha, mut bilal) = (connect()?, connect()?);
    println!("{level}");

    begin(&mut asha, level)?;
    begin(&mut bilal, level)?;
    if how_many(&mut asha, "Asha")? >= 2 && how_many(&mut bilal, "Bilal")? >= 2 {
        go_home(&mut asha, "Asha")?;
        if !go_home(&mut bilal, "Bilal")? {
            //@ Repeat everything, including the check. Repeating only the UPDATE would be wrong.
            begin(&mut bilal, level)?; // try again from the start, with a fresh look
            if how_many(&mut bilal, "Bilal")? < 2 {
                println!("   Bilal stays");
                bilal.batch_execute("COMMIT")?;
            }
        }
    }
    let left: Vec<String> = db.query("SELECT name FROM doctor WHERE on_call", &[])?.iter().map(|r| r.get(0)).collect();
    println!("   on call tonight: {}", if left.is_empty() { "NOBODY".to_string() } else { left.join(", ") });
    Ok(())
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    night(&mut db, "REPEATABLE READ")?;
    night(&mut db, "SERIALIZABLE")
}
