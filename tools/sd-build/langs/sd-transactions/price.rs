//@note Every worker is a thread with a connection of its own. A transaction of the crate postgres that is dropped without a commit is rolled back, so an early return with the question mark cleans up by itself.
//@varies The times and the numbers of repetitions depend on the computer and on chance, so they are others in every run. The conclusion is the same.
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
    //@ The check reads both people of the ward.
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
            //@ Refused, so again from the beginning, with a new look.
            again += 1;
        }
    }
    Ok(again)
}

fn watch(stop: &AtomicBool) -> Result<HashSet<i32>, Error> {
    let mut c = connect()?;
    let mut empty = HashSet::new();
    while !stop.load(SeqCst) {
        //@ Finds the wards in which nobody is on call.
        let found = c.query("SELECT ward FROM duty GROUP BY ward HAVING NOT bool_or(on_call)", &[])?;
        empty.extend(found.iter().map(|r| r.get::<_, i32>(0)));
    }
    Ok(empty)
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    //@ The third run has a large table, in which the busy wards lie far apart.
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
