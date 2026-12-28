//@note The broken connection arrives as an Err. The method and_then runs the next statement only if the one before went well. Every new connection is tried in a loop until the server answers again.
// A real crash. We kill one server process of Postgres in the middle of the work and look at what is left.
// Run this only on a database that you can throw away. It needs the superuser and Linux or macOS.
use postgres::{Client, Error, NoTls};
use std::{env, thread, time::Duration};

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Client::connect(&dsn, NoTls)
}

fn knock_until_open() -> Result<Client, Error> {
    // the server restarts and reads its log
    for _ in 0..100 {
        //@ We knock until the server has finished its recovery.
        if let Ok(db) = connect() {
            return Ok(db);
        }
        thread::sleep(Duration::from_millis(100));
    }
    connect()
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    db.batch_execute("CREATE TABLE orders (id integer)")?;
    //@ Faster to write, and without any protection.
    db.batch_execute("CREATE UNLOGGED TABLE clicks (id integer)")?; // unlogged: changes are not written to the WAL
    db.batch_execute("CHECKPOINT")?; // all pages are on disk now, both tables are empty

    //@ Runs in its own transaction and is committed at once.
    db.batch_execute("INSERT INTO orders SELECT generate_series(1, 5000)")?; // committed, but only the WAL knows it for certain
    db.batch_execute("INSERT INTO clicks SELECT generate_series(1, 5000)")?;
    let mut other = connect()?;
    let mut unfinished = other.transaction()?;
    //@ This transaction stays open when the crash comes.
    unfinished.batch_execute("INSERT INTO orders SELECT generate_series(5001, 9000)")?; // no commit
    println!("before the crash: 5,000 orders and 5,000 clicks committed, 4,000 orders not committed");

    let victim: i32 = unfinished.query_one("SELECT pg_backend_pid()", &[])?.get(0);
    //@ A superuser may start a program on the server. Here it kills one of the processes.
    let kill = format!("COPY (SELECT 1) TO PROGRAM 'kill -9 {victim}'"); // the hardest way to stop a process
    let after = db.batch_execute(&kill).and_then(|_| {
        thread::sleep(Duration::from_secs(1));
        db.batch_execute("SELECT 1")
    });
    if let Err(error) = after {
        println!("our connection broke: {error}");
    }

    let mut db = knock_until_open()?;
    let left = db.query_one("SELECT (SELECT count(*) FROM orders), (SELECT count(*) FROM clicks)", &[])?;
    println!("after recovery:   {} orders, {} clicks", left.get::<_, i64>(0), left.get::<_, i64>(1));
    Ok(())
}
