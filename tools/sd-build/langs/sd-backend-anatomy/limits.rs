//@note In Rust a transaction begins with the method transaction. Single statements of the other connection are committed at once.
// Three limits that Postgres offers, tried on a real server.
use postgres::{Client, Error, GenericClient, NoTls};
use std::env;
use std::thread::sleep;
use std::time::{Duration, Instant};

fn connect() -> Result<Client, Error> {
    Client::connect(&env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into()), NoTls)
}

fn attempt(name: &str, conn: &mut impl GenericClient, sql: &str) {
    let start = Instant::now();
    let result = match conn.batch_execute(sql) {
        Ok(()) => "done".into(),
        Err(error) => error.as_db_error().map_or(error.to_string(), |refused| refused.message().into()),
    };
    println!("{name:22} {:.1} s  {result}", start.elapsed().as_secs_f64());
}

fn main() -> Result<(), Error> {
    let (mut setup, mut app, mut forgetful) = (connect()?, connect()?, connect()?);
    setup.batch_execute("CREATE TABLE seat (id int PRIMARY KEY, guest text)")?;
    setup.batch_execute("INSERT INTO seat VALUES (1, NULL), (2, NULL)")?;

    //@ No statement of this connection may run longer than 0.3 seconds.
    app.batch_execute("SET statement_timeout = '300ms'")?;
    attempt("a slow query", &mut app, "SELECT pg_sleep(10)");

    // This one opens a transaction and never ends it.
    //@ Whoever begins a transaction and then does nothing for a second is thrown out.
    forgetful.batch_execute("SET idle_in_transaction_session_timeout = '1s'")?;
    let mut tx = forgetful.transaction()?;
    //@ The row is locked from here on, and no commit follows.
    tx.batch_execute("UPDATE seat SET guest = 'Asha' WHERE id = 1")?;

    app.batch_execute("SET statement_timeout = '5s'")?;
    //@ We are willing to wait 0.2 seconds for a lock, and no longer.
    app.batch_execute("SET lock_timeout = '200ms'")?;
    attempt("a row that is locked", &mut app, "UPDATE seat SET guest = 'Ben' WHERE id = 1");
    attempt("another row", &mut app, "UPDATE seat SET guest = 'Ben' WHERE id = 2");

    sleep(Duration::from_millis(1200)); // Postgres loses patience with the forgetful one
    //@ The sleeper wakes up and wants to go on.
    attempt("the forgetful session", &mut tx, "SELECT 1");
    attempt("the row, once more", &mut app, "UPDATE seat SET guest = 'Ben' WHERE id = 1");
    let guest: String = setup.query_one("SELECT guest FROM seat WHERE id = 1", &[])?.get(0);
    println!("seat 1 belongs to {guest}");
    Ok(())
}
