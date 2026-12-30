// 2.5 Queues and async work
// Program "dedupe" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// The same message arrives twice. Three ways to handle it, on a real Postgres.
use postgres::{Client, GenericClient, NoTls};
use std::env;

enum Failure {
    Crash,
    Database(postgres::Error),
}

impl From<postgres::Error> for Failure {
    fn from(error: postgres::Error) -> Self {
        Failure::Database(error)
    }
}

type Handler = fn(&mut Client, &str, i32, bool) -> Result<(), Failure>;

// GenericClient is the connection or an open transaction
fn pay(db: &mut impl GenericClient, rupees: i32) -> Result<(), postgres::Error> {
    db.execute("UPDATE account SET rupees = rupees + $1 WHERE name = 'asha'", &[&rupees])?;
    Ok(())
}

fn is_new(db: &mut impl GenericClient, id: &str) -> Result<bool, postgres::Error> {
    let rows = db.execute("INSERT INTO handled VALUES ($1) ON CONFLICT DO NOTHING", &[&id])?;
    Ok(rows == 1)
}

fn naive(db: &mut Client, _id: &str, rupees: i32, crash: bool) -> Result<(), Failure> {
    pay(db, rupees)?;
    if crash { Err(Failure::Crash) } else { Ok(()) }
}

fn two_steps(db: &mut Client, id: &str, rupees: i32, crash: bool) -> Result<(), Failure> {
    let new = is_new(db, id)?;
    if crash {
        return Err(Failure::Crash); // the note is saved, the work is not
    }
    if new {
        pay(db, rupees)?;
    }
    Ok(())
}

fn one_transaction(db: &mut Client, id: &str, rupees: i32, crash: bool) -> Result<(), Failure> {
    let mut tx = db.transaction()?; // the note and the work are saved together or not at all
    if is_new(&mut tx, id)? {
        pay(&mut tx, rupees)?;
    }
    if crash {
        return Err(Failure::Crash);
    }
    tx.commit()?;
    Ok(())
}

fn deliver(db: &mut Client, handler: Handler, crashes: [bool; 2]) -> Result<i32, postgres::Error> {
    db.batch_execute("TRUNCATE account, handled; INSERT INTO account VALUES ('asha', 0)")?;
    for crash in crashes {
        match handler(db, "msg-7", 500, crash) {
            Ok(()) | Err(Failure::Crash) => {}
            Err(Failure::Database(error)) => return Err(error),
        }
    }
    Ok(db.query_one("SELECT rupees FROM account", &[])?.get(0))
}

fn main() -> Result<(), postgres::Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    db.batch_execute(
        "CREATE TABLE account (name text PRIMARY KEY, rupees int);
         CREATE TABLE handled (message_id text PRIMARY KEY)",
    )?;

    println!("asha should get 500 rupees");
    println!("handler            delivered twice   crash, then again");
    let handlers: [(&str, Handler); 3] = [("naive", naive), ("two_steps", two_steps), ("one_transaction", one_transaction)];
    for (name, handler) in handlers {
        let twice = deliver(&mut db, handler, [false, false])?;
        let again = deliver(&mut db, handler, [true, false])?;
        println!("{name:18} {twice:8} {again:19}");
    }
    Ok(())
}
