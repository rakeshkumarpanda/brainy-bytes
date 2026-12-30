// 7.4 Changing data while the system runs
// Program "locks" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// A change that takes a millisecond, a slow report, and everybody who comes after them.
use postgres::{Client, Error, NoTls, error::SqlState};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::time::{Duration, Instant};
use std::{env, thread};

const fn ms(n: u64) -> Duration {
    Duration::from_millis(n)
}

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Client::connect(&dsn, NoTls)
}

/// Somebody reads the table in a long transaction.
fn report(busy: Duration) -> Result<(), Error> {
    let mut db = connect()?;
    let mut transaction = db.transaction()?;
    transaction.query_one("SELECT sum(rupees) FROM account", &[])?;
    thread::sleep(busy); // and still holds its harmless lock
    transaction.commit()
}

/// One short question on a connection of its own.
fn ask() -> Result<Duration, Error> {
    let mut db = connect()?;
    let start = Instant::now();
    db.query_one("SELECT rupees FROM account WHERE id = 7", &[])?;
    Ok(start.elapsed())
}

/// Sends one question every 20 ms, and returns how long each of them waited.
fn customers(stop: &AtomicBool) -> Result<Vec<Duration>, Error> {
    let mut crowd = vec![];
    while !stop.load(Relaxed) {
        crowd.push(thread::spawn(ask));
        thread::sleep(ms(20));
    }
    crowd.into_iter().map(|c| c.join().expect("a customer panicked")).collect()
}

/// Returns the number of tries. patience is the longest time in ms that we stand in the queue.
fn change(db: &mut Client, column: &str, patience: u32) -> Result<u32, Error> {
    db.batch_execute(&format!("SET lock_timeout = {patience}"))?;
    let mut tries = 1;
    while let Err(error) = db.batch_execute(&format!("ALTER TABLE account ADD COLUMN {column} text")) {
        if error.code() != Some(&SqlState::LOCK_NOT_AVAILABLE) {
            return Err(error);
        }
        thread::sleep(ms(300)); // step out of the queue and let the others pass
        tries += 1;
    }
    Ok(tries)
}

fn queue() -> Result<(), Error> {
    let sql = "SELECT mode, granted, count(*) FROM pg_locks
               WHERE relation = 'account'::regclass GROUP BY 1, 2 ORDER BY 2 DESC, 1";
    for row in connect()?.query(sql, &[])? {
        let state = if row.get(1) { "holds it" } else { "waits   " };
        let count = if row.get::<_, i64>(2) == 1 { "1" } else { "many" };
        println!("      {:20} {state} {count}", row.get::<_, String>(0));
    }
    Ok(())
}

fn scene(db: &mut Client, title: &str, column: &str, busy: u64, patience: u32, look: bool) -> Result<(), Error> {
    let stop = AtomicBool::new(false);
    thread::scope(|people| {
        let crowd = people.spawn(|| customers(&stop));
        if busy > 0 {
            people.spawn(move || report(ms(busy)));
        }
        thread::sleep(ms(400));
        if look {
            people.spawn(|| {
                thread::sleep(ms(800));
                queue()
            });
        }
        let start = Instant::now();
        let tries = change(db, column, patience);
        let took = start.elapsed().as_secs_f64();
        thread::sleep(ms(200));
        stop.store(true, Relaxed);
        let waits = crowd.join().expect("the customers panicked")?;
        let longest = waits.iter().max().map_or(0, Duration::as_millis);
        let slow = waits.iter().filter(|w| **w > ms(100)).count();
        println!(
            "{title}: change took {took:4.1} s in {} tries, longest customer {longest:5} ms, waited over 0.1 s: {slow}",
            tries?
        );
        Ok(())
    })
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    db.batch_execute("CREATE TABLE account (id int PRIMARY KEY, rupees int)")?;
    db.batch_execute("INSERT INTO account SELECT n, 100 FROM generate_series(1, 1000) n")?;
    scene(&mut db, "quiet table           ", "a", 0, 0, false)?;
    scene(&mut db, "behind a report of 2 s", "b", 2000, 0, true)?;
    scene(&mut db, "patience of 50 ms     ", "c", 2000, 50, false)
}
