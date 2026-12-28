//@note Each person is a thread with a connection of its own. A Barrier holds the threads back until all fifty stand ready, and thread::scope waits for the end of all.
// Fifty people press Buy for the last seat in the same moment. Four ways to sell it, on a real Postgres.
use postgres::error::SqlState;
use postgres::{Client, Error, NoTls, Transaction};
use std::sync::Barrier;
use std::time::{Duration, Instant};
use std::{env, thread};

const THINK: Duration = Duration::from_millis(20);

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Client::connect(&dsn, NoTls)
}

/// Looks, thinks and writes.
fn hope(tx: &mut Transaction) -> Result<bool, Error> {
    let state: String = tx.query_one("SELECT state FROM seat WHERE id = 1", &[])?.get(0);
    //@ The dangerous walk between looking and writing.
    thread::sleep(THINK); // checking the name, the price, the age
    if state != "free" {
        return Ok(false);
    }
    tx.execute("UPDATE seat SET state = 'sold' WHERE id = 1", &[])?;
    Ok(true)
}

/// Pessimistic: holds the row while thinking.
fn lock(tx: &mut Transaction) -> Result<bool, Error> {
    //@ FOR UPDATE takes the row. The next one waits here until we are done.
    let state: String = tx.query_one("SELECT state FROM seat WHERE id = 1 FOR UPDATE", &[])?.get(0);
    thread::sleep(THINK);
    if state != "free" {
        return Ok(false);
    }
    tx.execute("UPDATE seat SET state = 'sold' WHERE id = 1", &[])?;
    Ok(true)
}

/// Optimistic: thinks freely and checks when writing.
fn version(tx: &mut Transaction) -> Result<bool, Error> {
    let row = tx.query_one("SELECT state, version FROM seat WHERE id = 1", &[])?;
    let (state, seen): (String, i32) = (row.get(0), row.get(1));
    thread::sleep(THINK);
    if state != "free" {
        return Ok(false);
    }
    //@ The change happens only if the version is still the one we saw.
    let sold = tx.execute("UPDATE seat SET state = 'sold', version = version + 1 WHERE id = 1 AND version = $1", &[&seen])?;
    Ok(sold == 1)
}

/// Thinks first and then makes one change with a condition.
fn one_statement(tx: &mut Transaction) -> Result<bool, Error> {
    thread::sleep(THINK);
    //@ The condition is a part of the change, so nobody can come in between.
    Ok(tx.execute("UPDATE seat SET state = 'sold' WHERE id = 1 AND state = 'free'", &[])? == 1)
}

type Way = fn(&mut Transaction) -> Result<bool, Error>;

fn person(con: &mut Client, n: i32, way: Way) -> Result<(), Error> {
    let mut tx = con.transaction()?;
    if way(&mut tx)? {
        tx.execute("INSERT INTO ticket VALUES (1, $1)", &[&n])?;
    }
    tx.commit()
}

fn rush(db: &mut Client, name: &str, way: Way) -> Result<(), Error> {
    db.batch_execute("TRUNCATE seat, ticket; INSERT INTO seat VALUES (1, 'free', 1)")?;
    let mut lines = (0..50).map(|_| connect()).collect::<Result<Vec<_>, _>>()?;
    let ready = Barrier::new(51);
    let took = thread::scope(|scope| {
        let ready = &ready;
        let people: Vec<_> = (0..)
            .zip(&mut lines)
            .map(|(n, con)| {
                scope.spawn(move || {
                    ready.wait();
                    person(con, n, way)
                })
            })
            .collect();
        ready.wait();
        let start = Instant::now();
        for p in people {
            p.join().expect("a buyer stopped in a panic")?;
        }
        Ok::<_, Error>(start.elapsed())
    })?;
    let sold: i64 = db.query_one("SELECT count(*) FROM ticket", &[])?.get(0);
    let took = if took > Duration::from_millis(500) { "more" } else { "less" };
    println!("{name:14} tickets sold for one seat: {sold:2}   all 50 have an answer after {took} than half a second");
    Ok(())
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    db.batch_execute(
        "CREATE TABLE seat (id int PRIMARY KEY, state text NOT NULL, version int NOT NULL);
         CREATE TABLE ticket (seat int NOT NULL, buyer int NOT NULL)",
    )?;
    let ways: [(&str, Way); 4] = [("hope", hope), ("lock", lock), ("version", version), ("one_statement", one_statement)];
    for (name, way) in ways {
        rush(&mut db, name, way)?;
    }

    db.batch_execute("TRUNCATE ticket")?;
    //@ A rule in the table itself. It holds even if the code above it is wrong.
    db.batch_execute("ALTER TABLE ticket ADD UNIQUE (seat)")?; // the last net below all of them
    db.batch_execute("INSERT INTO ticket VALUES (1, 7)")?;
    match db.execute("INSERT INTO ticket VALUES (1, 8)", &[]) {
        Err(e) if e.code() == Some(&SqlState::UNIQUE_VIOLATION) => {
            println!("second ticket for seat 1: {}", e.as_db_error().map_or("", |refused| refused.message()));
        }
        other => println!("the second ticket was not refused: {} row", other?),
    }
    Ok(())
}
