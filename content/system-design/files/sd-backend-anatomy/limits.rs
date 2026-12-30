// 6.6 Anatomy of a production service
// Program "limits" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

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

    app.batch_execute("SET statement_timeout = '300ms'")?;
    attempt("a slow query", &mut app, "SELECT pg_sleep(10)");

    // This one opens a transaction and never ends it.
    forgetful.batch_execute("SET idle_in_transaction_session_timeout = '1s'")?;
    let mut tx = forgetful.transaction()?;
    tx.batch_execute("UPDATE seat SET guest = 'Asha' WHERE id = 1")?;

    app.batch_execute("SET statement_timeout = '5s'")?;
    app.batch_execute("SET lock_timeout = '200ms'")?;
    attempt("a row that is locked", &mut app, "UPDATE seat SET guest = 'Ben' WHERE id = 1");
    attempt("another row", &mut app, "UPDATE seat SET guest = 'Ben' WHERE id = 2");

    sleep(Duration::from_millis(1200)); // Postgres loses patience with the forgetful one
    attempt("the forgetful session", &mut tx, "SELECT 1");
    attempt("the row, once more", &mut app, "UPDATE seat SET guest = 'Ben' WHERE id = 1");
    let guest: String = setup.query_one("SELECT guest FROM seat WHERE id = 1", &[])?.get(0);
    println!("seat 1 belongs to {guest}");
    Ok(())
}
