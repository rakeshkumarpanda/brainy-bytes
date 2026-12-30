// 4.5 Isolation anomalies and distributed transactions
// Program "price" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres rand in it.
// Save the file as src/main.rs and run it with cargo run.

// What does strictness cost? Eight workers move people on and off call, with and without a net.
use postgres::error::SqlState;
use postgres::{Client, Error, NoTls};
use std::collections::HashSet;
use std::sync::atomic::{AtomicBool, Ordering::SeqCst};
use std::time::Instant;
use std::{env, thread};

const WARDS: i32 = 40; // 40 busy wards, two people in each
const WORKERS: i32 = 8;
const ROUNDS: i32 = 250;

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Client::connect(&dsn, NoTls)
}

fn change(c: &mut Client, ward: i32, person: i32) -> Result<(), Error> {
    let mut t = c.transaction()?;
    let rows = t.query("SELECT person, on_call FROM duty WHERE ward = $1", &[&ward])?;
    let on_call: Vec<i32> = rows.iter().filter(|r| r.get(1)).map(|r| r.get(0)).collect();
    if on_call == [person] {
        return t.commit(); // the last one has to stay
    }
    let new = !on_call.contains(&person);
    t.execute("UPDATE duty SET on_call = $1 WHERE ward = $2 AND person = $3", &[&new, &ward, &person])?;
    t.commit()
}

/// Returns how often the database refused.
fn worker(level: &str, apart: i32) -> Result<u32, Error> {
    let mut c = connect()?;
    c.batch_execute(&format!("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL {level}"))?;
    let mut again = 0;
    for _ in 0..ROUNDS {
        let (ward, person) = (rand::random_range(0..WARDS) * apart, rand::random_range(0..2));
        while let Err(e) = change(&mut c, ward, person) {
            if e.code() != Some(&SqlState::T_R_SERIALIZATION_FAILURE) {
                return Err(e);
            }
            again += 1;
        }
    }
    Ok(again)
}

fn watch(stop: &AtomicBool) -> Result<HashSet<i32>, Error> {
    let mut c = connect()?;
    let mut empty = HashSet::new();
    while !stop.load(SeqCst) {
        let found = c.query("SELECT ward FROM duty GROUP BY ward HAVING NOT bool_or(on_call)", &[])?;
        empty.extend(found.iter().map(|r| r.get::<_, i32>(0)));
    }
    Ok(empty)
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    for (level, apart) in [("REPEATABLE READ", 1), ("SERIALIZABLE", 1), ("SERIALIZABLE", 500)] {
        db.batch_execute(&format!(
            "DROP TABLE IF EXISTS duty;
             CREATE TABLE duty (ward int, person int, on_call boolean, PRIMARY KEY (ward, person));
             INSERT INTO duty SELECT w, p, true FROM generate_series(0, {}) w, generate_series(0, 1) p",
            WARDS * apart - 1
        ))?;
        db.batch_execute("ANALYZE duty")?;
        let stop = AtomicBool::new(false);
        let (again, took, empty) = thread::scope(|s| {
            let guard = s.spawn(|| watch(&stop));
            let start = Instant::now();
            let jobs: Vec<_> = (0..WORKERS).map(|_| s.spawn(|| worker(level, apart))).collect();
            let again: Result<u32, Error> = jobs.into_iter().map(|j| j.join().expect("a worker stopped")).sum();
            let took = start.elapsed().as_secs_f64();
            stop.store(true, SeqCst);
            (again, took, guard.join().expect("the watcher stopped"))
        });
        println!(
            "{level:15} {:5} wards: {} changes in {took:4.1} s, tried again {:4} times, wards seen empty: {}",
            WARDS * apart,
            WORKERS * ROUNDS,
            again?,
            empty?.len()
        );
    }
    Ok(())
}
