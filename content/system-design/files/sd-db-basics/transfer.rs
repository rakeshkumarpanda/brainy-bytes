// 3.1 Database basics for design
// Program "transfer" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// Move 500 rupees from Asha to Bilal while the program fails in the middle, without and with a transaction.
use postgres::{Client, GenericClient, NoTls};
use std::error::Error;

type Result<T> = std::result::Result<T, Box<dyn Error>>;

fn fill(db: &mut Client) -> Result<()> {
    Ok(db.batch_execute("DELETE FROM account; INSERT INTO account VALUES ('Asha', 2000), ('Bilal', 300)")?)
}

fn show(who: &mut Client, label: &str) -> Result<()> {
    let mut total = 0;
    let mut balances = vec![];
    for row in who.query("SELECT owner, balance FROM account ORDER BY owner", &[])? {
        let (owner, balance): (String, i32) = (row.get(0), row.get(1));
        balances.push(format!("{owner}: {balance}"));
        total += balance;
    }
    println!("  {label:32} {{{}}}  total {total}", balances.join(", "));
    Ok(())
}

/// Works on a connection and on a transaction, because both are a GenericClient.
fn transfer(db: &mut impl GenericClient, other: &mut Client, amount: i32, crash: bool) -> Result<()> {
    db.execute("UPDATE account SET balance = balance - $1 WHERE owner = 'Asha'", &[&amount])?;
    show(other, "another user sees in the middle")?;
    if crash {
        return Err("the program stopped here".into());
    }
    db.execute("UPDATE account SET balance = balance + $1 WHERE owner = 'Bilal'", &[&amount])?;
    Ok(())
}

fn in_transaction(db: &mut Client, other: &mut Client, amount: i32, crash: bool) -> Result<()> {
    let mut transaction = db.transaction()?;
    transfer(&mut transaction, other, amount, crash)?;
    Ok(transaction.commit()?)
}

/// The text of the database if the error comes from there, or else our own text.
fn message(error: &(dyn Error + 'static)) -> String {
    let refused = error.downcast_ref::<postgres::Error>().and_then(|e| e.as_db_error());
    refused.map_or(error.to_string(), |r| r.message().to_string())
}

fn main() -> Result<()> {
    let dsn = std::env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    let mut other = Client::connect(&dsn, NoTls)?; // somebody else, looking at the same table
    db.batch_execute("CREATE TABLE account (owner text PRIMARY KEY, balance integer NOT NULL CHECK (balance >= 0))")?;

    println!("without a transaction");
    fill(&mut db)?;
    if let Err(e) = transfer(&mut db, &mut other, 500, true) {
        println!("  error: {}", message(&*e));
    }
    show(&mut other, "afterwards")?;

    println!("with a transaction");
    fill(&mut db)?;
    if let Err(e) = in_transaction(&mut db, &mut other, 500, true) {
        println!("  error: {}", message(&*e));
    }
    show(&mut other, "afterwards")?;

    println!("with a transaction and no failure");
    in_transaction(&mut db, &mut other, 500, false)?;
    show(&mut other, "afterwards")?;

    println!("a transfer that breaks a rule");
    if let Err(e) = in_transaction(&mut db, &mut other, 9000, false) {
        println!("  refused: {}", message(&*e));
    }
    show(&mut other, "afterwards")
}
