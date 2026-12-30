// 3.7 Databases at scale
// Program "vacuum" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

use postgres::{Client, Error, IsolationLevel, NoTls};
use std::env;

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Client::connect(&dsn, NoTls)
}

fn look(db: &mut Client, what: &str) -> Result<(), Error> {
    let bytes: i64 = db.query_one("SELECT pg_relation_size('stock')", &[])?.get(0);
    println!("{what:52} {:6.1} MB", bytes as f64 / 1024.0 / 1024.0);
    Ok(())
}

fn change_all(db: &mut Client) -> Result<(), Error> {
    db.batch_execute("UPDATE stock SET amount = amount + 1")
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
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
    let mut picture = lunch.build_transaction().isolation_level(IsolationLevel::RepeatableRead).start()?;
    picture.query_one("SELECT 1", &[])?;
    for _ in 0..5 {
        change_all(&mut db)?;
        db.batch_execute("VACUUM stock")?;
    }
    look(&mut db, "five times more, with an open transaction elsewhere")?;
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
    db.batch_execute("VACUUM FULL stock")?;
    look(&mut db, "VACUUM FULL writes a new, dense file")
}
