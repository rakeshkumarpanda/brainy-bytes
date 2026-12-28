//@note The text speaks of the with block of Python. In Rust a transaction is a value. The method commit ends it. If an error leaves the function before that, the value is dropped, and dropping it sends ROLLBACK.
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
    //@ The first half of the transfer.
    db.execute("UPDATE account SET balance = balance - $1 WHERE owner = 'Asha'", &[&amount])?;
    //@ Now the other connection looks at the table, in the middle of the transfer.
    show(other, "another user sees in the middle")?;
    if crash {
        //@ The accident happens here, before the second half.
        return Err("the program stopped here".into());
    }
    db.execute("UPDATE account SET balance = balance + $1 WHERE owner = 'Bilal'", &[&amount])?;
    Ok(())
}

fn in_transaction(db: &mut Client, other: &mut Client, amount: i32, crash: bool) -> Result<()> {
    //@ This sends BEGIN. The question mark in the next line leaves the function on an error, and then the transaction is rolled back.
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
    //@ Outside of a transaction each statement is its own small transaction and is saved at once.
    let mut db = Client::connect(&dsn, NoTls)?;
    let mut other = Client::connect(&dsn, NoTls)?; // somebody else, looking at the same table
    //@ The CHECK rule says that nobody may have less than nothing.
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
    //@ A transfer of more money than Asha has.
    if let Err(e) = in_transaction(&mut db, &mut other, 9000, false) {
        println!("  refused: {}", message(&*e));
    }
    show(&mut other, "afterwards")
}
