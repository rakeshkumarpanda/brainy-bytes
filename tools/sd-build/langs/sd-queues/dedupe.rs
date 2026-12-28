//@note A transaction of the crate postgres is a value. If the function ends without commit, the value is dropped and everything is taken back. The handlers say with an enum if they crashed or if the database had an error.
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
    //@ The dangerous kind of work: it adds, so twice is wrong.
    db.execute("UPDATE account SET rupees = rupees + $1 WHERE name = 'asha'", &[&rupees])?;
    Ok(())
}

fn is_new(db: &mut impl GenericClient, id: &str) -> Result<bool, postgres::Error> {
    //@ Write the id down. If it is already there, nothing is inserted and the number of rows is 0.
    let rows = db.execute("INSERT INTO handled VALUES ($1) ON CONFLICT DO NOTHING", &[&id])?;
    Ok(rows == 1)
}

fn naive(db: &mut Client, _id: &str, rupees: i32, crash: bool) -> Result<(), Failure> {
    //@ No protection at all.
    pay(db, rupees)?;
    if crash { Err(Failure::Crash) } else { Ok(()) }
}

fn two_steps(db: &mut Client, id: &str, rupees: i32, crash: bool) -> Result<(), Failure> {
    let new = is_new(db, id)?;
    //@ The crash falls between the note and the work.
    if crash {
        return Err(Failure::Crash); // the note is saved, the work is not
    }
    if new {
        pay(db, rupees)?;
    }
    Ok(())
}

fn one_transaction(db: &mut Client, id: &str, rupees: i32, crash: bool) -> Result<(), Failure> {
    //@ One transaction around both steps.
    let mut tx = db.transaction()?; // the note and the work are saved together or not at all
    if is_new(&mut tx, id)? {
        pay(&mut tx, rupees)?;
    }
    if crash {
        //@ A crash in here takes back both the money and the note.
        return Err(Failure::Crash);
    }
    tx.commit()?;
    Ok(())
}

fn deliver(db: &mut Client, handler: Handler, crashes: [bool; 2]) -> Result<i32, postgres::Error> {
    db.batch_execute("TRUNCATE account, handled; INSERT INTO account VALUES ('asha', 0)")?;
    //@ Each entry of the list is one delivery of the same message.
    for crash in crashes {
        match handler(db, "msg-7", 500, crash) {
            //@ After a crash the queue got no ack and will deliver again.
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
