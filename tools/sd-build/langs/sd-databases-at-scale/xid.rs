use postgres::{Client, Error, NoTls};
use std::env;

fn ages(db: &mut Client, what: &str) -> Result<(), Error> {
    //@ xmin is a hidden column: the number of the transaction that wrote this version. age() counts how many came after it.
    let row: i32 = db.query_one("SELECT age(xmin) FROM note WHERE id = 1", &[])?.get(0);
    //@ All rows of this table with older numbers are guaranteed to be frozen.
    let table: i32 = db.query_one("SELECT age(relfrozenxid) FROM pg_class WHERE relname = 'note'", &[])?.get(0);
    println!("{what:34} age of the row {row:6}   age of the table {table:6}");
    Ok(())
}

fn main() -> Result<(), Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    db.batch_execute("CREATE TABLE note (id int, text text) WITH (autovacuum_enabled = off)")?;
    db.batch_execute("INSERT INTO note VALUES (1, 'old and never changed')")?;

    ages(&mut db, "just written")?;
    //@ Every insert is a transaction of its own and uses up one number.
    for _ in 0..5000 {
        db.batch_execute("INSERT INTO note VALUES (2, 'another transaction')")?;
    }
    ages(&mut db, "5,000 transactions later")?;
    db.batch_execute("DELETE FROM note WHERE id = 2")?;
    db.batch_execute("VACUUM note")?;
    ages(&mut db, "after an ordinary VACUUM")?;
    //@ Mark everything that everybody can see, now and not later.
    db.batch_execute("VACUUM (FREEZE) note")?;
    ages(&mut db, "after VACUUM (FREEZE)")?;
    //@ The oldest table decides about the whole database.
    let left: bool = db.query_one("SELECT min(2147483648 - age(datfrozenxid)) > 2000000000 FROM pg_database", &[])?.get(0);
    println!("more than two billion numbers left in this database: {left}");
    Ok(())
}
