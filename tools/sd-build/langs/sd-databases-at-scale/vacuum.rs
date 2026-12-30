use postgres::{Client, Error, IsolationLevel, NoTls};
use std::env;

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Client::connect(&dsn, NoTls)
}

fn look(db: &mut Client, what: &str) -> Result<(), Error> {
    //@ The size of the file, without the indexes.
    let bytes: i64 = db.query_one("SELECT pg_relation_size('stock')", &[])?.get(0);
    println!("{what:52} {:6.1} MB", bytes as f64 / 1024.0 / 1024.0);
    Ok(())
}

fn change_all(db: &mut Client) -> Result<(), Error> {
    db.batch_execute("UPDATE stock SET amount = amount + 1")
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    //@ Only so that the automatic cleaning does not disturb the experiment. Never do this with a real table.
    db.batch_execute("CREATE TABLE stock (id int PRIMARY KEY, amount int, note text) WITH (autovacuum_enabled = off)")?;
    db.batch_execute("INSERT INTO stock SELECT i, 0, repeat('x', 80) FROM generate_series(1, 100000) i")?;

    look(&mut db, "100,000 rows")?;
    for _ in 0..3 {
        change_all(&mut db)?;
    }
    look(&mut db, "every row changed three times, no vacuum")?;
    db.batch_execute("VACUUM stock")?;
    look(&mut db, "after VACUUM")?;
    for _ in 0..3 {
        change_all(&mut db)?;
        db.batch_execute("VACUUM stock")?;
    }
    look(&mut db, "changed three times more, VACUUM after each round")?;

    // somebody opens a transaction, looks at something and goes to lunch
    let mut lunch = connect()?;
    //@ This level keeps one picture of the data for the whole transaction.
    let mut picture = lunch.build_transaction().isolation_level(IsolationLevel::RepeatableRead).start()?;
    picture.query_one("SELECT 1", &[])?;
    for _ in 0..5 {
        change_all(&mut db)?;
        db.batch_execute("VACUUM stock")?;
    }
    look(&mut db, "five times more, with an open transaction elsewhere")?;
    //@ Which session still holds back the cleaning.
    let holder = db.query_one(
        "SELECT state, now() - xact_start > interval '0' FROM pg_stat_activity
         WHERE backend_xmin IS NOT NULL AND pid <> pg_backend_pid()",
        &[],
    )?;
    println!("who holds it back: {}, open: {}", holder.get::<_, String>(0), holder.get::<_, bool>(1));
    picture.rollback()?;
    lunch.close()?;

    db.batch_execute("VACUUM stock")?;
    look(&mut db, "transaction closed, VACUUM again")?;
    //@ Writes the table anew and locks it completely for this time.
    db.batch_execute("VACUUM FULL stock")?;
    look(&mut db, "VACUUM FULL writes a new, dense file")
}
