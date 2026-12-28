// 7.4 Changing data while the system runs
// Program "ddl" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// Thirteen changes on a table with a million rows, while one customer keeps writing. How long is the customer locked out?
use postgres::{Client, Error, NoTls};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::time::{Duration, Instant};
use std::{env, thread};

const STRENGTH: [&str; 6] =
    ["AccessExclusive", "Exclusive", "ShareRowExclusive", "Share", "ShareUpdateExclusive", "RowExclusive"];

const CHANGES: [(&str, &str); 13] = [
    ("add a column with a fixed default    ", "ALTER TABLE person ADD COLUMN level int DEFAULT 1"),
    ("add a column with a random default   ", "ALTER TABLE person ADD COLUMN code uuid DEFAULT gen_random_uuid()"),
    ("allow longer names, 40 to 80         ", "ALTER TABLE person ALTER COLUMN name TYPE varchar(80)"),
    ("int becomes bigint                   ", "ALTER TABLE person ALTER COLUMN visits TYPE bigint"),
    ("NOT NULL                             ", "ALTER TABLE person ALTER COLUMN visits SET NOT NULL"),
    ("CHECK city IS NOT NULL, NOT VALID    ", "ALTER TABLE person ADD CONSTRAINT c1 CHECK (city IS NOT NULL) NOT VALID"),
    ("   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT c1"),
    ("   then NOT NULL, already proved     ", "ALTER TABLE person ALTER COLUMN city SET NOT NULL"),
    ("foreign key, checked at once         ", "ALTER TABLE person ADD CONSTRAINT f1 FOREIGN KEY (city) REFERENCES city"),
    ("foreign key, NOT VALID               ", "ALTER TABLE person ADD CONSTRAINT f2 FOREIGN KEY (city) REFERENCES city NOT VALID"),
    ("   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT f2"),
    ("CREATE INDEX                         ", "CREATE INDEX i1 ON person (name)"),
    ("CREATE INDEX CONCURRENTLY            ", "CREATE INDEX CONCURRENTLY i2 ON person (name)"),
];

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Client::connect(&dsn, NoTls)
}

/// Returns the longest time that the customer had to wait.
fn customer(stop: &AtomicBool) -> Result<Duration, Error> {
    let mut mine = connect()?;
    let mut longest = Duration::ZERO;
    while !stop.load(Relaxed) {
        let start = Instant::now();
        mine.batch_execute("UPDATE person SET name = 'Asha' WHERE id = 7")?;
        longest = longest.max(start.elapsed());
        thread::sleep(Duration::from_millis(2));
    }
    Ok(longest)
}

/// Runs the command once in a transaction that is taken back, and looks which lock it holds on the table.
fn lock(db: &mut Client, sql: &str) -> Result<&'static str, Error> {
    let mut transaction = db.transaction()?;
    transaction.batch_execute(sql)?;
    let modes = "SELECT mode FROM pg_locks WHERE pid = pg_backend_pid() AND relation = 'person'::regclass";
    let held: Vec<String> = transaction.query(modes, &[])?.iter().map(|row| row.get(0)).collect();
    transaction.rollback()?;
    Ok(STRENGTH.into_iter().find(|mode| held.contains(&format!("{mode}Lock"))).unwrap_or("none"))
}

fn file_on_disk(db: &mut Client) -> Result<u32, Error> {
    Ok(db.query_one("SELECT pg_relation_filenode('person')", &[])?.get(0))
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    db.batch_execute("CREATE TABLE city (id int PRIMARY KEY)")?;
    db.batch_execute("INSERT INTO city SELECT generate_series(1, 100)")?;
    db.batch_execute("CREATE TABLE person (id int PRIMARY KEY, name varchar(40), city int, visits int)")?;
    db.batch_execute("INSERT INTO person SELECT n, 'person ' || n, n % 100 + 1, 0 FROM generate_series(1, 1000000) n")?;
    db.batch_execute("VACUUM ANALYZE person")?;

    println!("change                                  lock                  new file  customer waited");
    for (name, sql) in CHANGES {
        let mode = if sql.contains("CONCURRENTLY") { "ShareUpdateExclusive" } else { lock(&mut db, sql)? };
        let stop = AtomicBool::new(false);
        let (changed, waited) = thread::scope(|threads| {
            let person = threads.spawn(|| customer(&stop));
            thread::sleep(Duration::from_millis(100));
            let mut work = || {
                let before = file_on_disk(&mut db)?;
                db.batch_execute(sql)?;
                Ok::<_, Error>(file_on_disk(&mut db)? != before)
            };
            let changed = work();
            thread::sleep(Duration::from_millis(50));
            stop.store(true, Relaxed);
            (changed, person.join().expect("the customer panicked"))
        });
        let file = if changed? { "yes" } else { "no" };
        println!("{name}   {mode:20}  {file:3}     {:8} ms", waited?.as_millis());
    }
    Ok(())
}
