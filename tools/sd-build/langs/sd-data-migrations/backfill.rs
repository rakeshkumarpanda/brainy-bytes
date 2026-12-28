//@note The four customers are threads with a connection of their own, and each of them returns the longest time that it waited. The number of the last row may be NULL, so it is read as an Option.
// Filling a new column in 500,000 rows, first in one go and then in portions, while customers keep writing.
use postgres::{Client, Error, NoTls};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::time::{Duration, Instant};
use std::{env, thread};

const ROWS: i32 = 500_000;
const SIZE: i64 = 2000; // rows in one portion

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Client::connect(&dsn, NoTls)
}

fn fresh(db: &mut Client) -> Result<(), Error> {
    db.batch_execute("DROP TABLE IF EXISTS person")?;
    db.batch_execute("CREATE TABLE person (id int PRIMARY KEY, name text, visits int DEFAULT 0, full_name text)")?;
    db.execute("INSERT INTO person (id, name) SELECT n, 'person ' || n FROM generate_series(1, $1::int) n", &[&ROWS])?;
    db.batch_execute("VACUUM ANALYZE person")
}

fn in_one_go(db: &mut Client) -> Result<(), Error> {
    db.batch_execute("UPDATE person SET full_name = name WHERE full_name IS NULL")
}

fn in_portions(db: &mut Client) -> Result<(), Error> {
    let portion = db.prepare(
        "
        //@ The next portion after the bookmark. This never becomes slower, unlike OFFSET.
        WITH part AS (SELECT id FROM person WHERE id > $1 ORDER BY id LIMIT $2),
             done AS (UPDATE person p SET full_name = p.name FROM part
                      //@ Whoever already has a value keeps it. So the job may also run twice.
                      WHERE p.id = part.id AND p.full_name IS NULL)
        SELECT max(id) FROM part",
    )?;
    //@ Where we are. If the job dies, it goes on from here.
    let mut last = 0; // the bookmark. A real job saves it in a table
    while let Some(next) = db.query_one(&portion, &[&last, &SIZE])?.get::<_, Option<i32>>(0) {
        last = next;
        //@ The brake. A real job looks at the delay of the reading copies here.
        thread::sleep(Duration::from_millis(5)); // breathe: the others want the disk too
    }
    Ok(())
}

/// Changes random rows and returns the longest time that it had to wait.
fn customer(stop: &AtomicBool) -> Result<Duration, Error> {
    let mut mine = connect()?;
    let visit = mine.prepare("UPDATE person SET visits = visits + 1 WHERE id = $1")?;
    let mut longest = Duration::ZERO;
    while !stop.load(Relaxed) {
        let id = rand::random_range(1..=ROWS);
        let start = Instant::now();
        mine.execute(&visit, &[&id])?;
        longest = longest.max(start.elapsed());
        thread::sleep(Duration::from_millis(2));
    }
    Ok(longest)
}

fn race(db: &mut Client, title: &str, job: fn(&mut Client) -> Result<(), Error>) -> Result<(), Error> {
    fresh(db)?;
    let stop = AtomicBool::new(false);
    let (took, longest) = thread::scope(|threads| {
        let crowd: Vec<_> = (0..4).map(|_| threads.spawn(|| customer(&stop))).collect();
        let start = Instant::now();
        let done = job(db);
        let took = start.elapsed();
        stop.store(true, Relaxed);
        let mut longest = Duration::ZERO;
        for person in crowd {
            longest = longest.max(person.join().expect("a customer panicked")?);
        }
        done.map(|()| (took, longest))
    })?;
    let left: i64 = db.query_one("SELECT count(*) FROM person WHERE full_name IS NULL", &[])?.get(0);
    let (took, longest) = (took.as_secs_f64(), longest.as_millis());
    println!("{title}: {took:4.1} s, longest customer {longest:6} ms, rows without a value {left}");
    Ok(())
}

fn show(db: &mut Client, title: &str) -> Result<(), Error> {
    let row = db.query_one("SELECT name, full_name FROM person WHERE id = 7", &[])?;
    println!("   {title}: {:?}", (row.get::<_, String>(0), row.get::<_, String>(1)));
    Ok(())
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    race(&mut db, "in one go  ", in_one_go)?;
    race(&mut db, "in portions", in_portions)?;

    println!("a copy that passes through the program");
    fresh(&mut db)?;
    // 1. the job reads the old value
    //@ The value travels through the program. From now on it can become old.
    let value: String = db.query_one("SELECT name FROM person WHERE id = 7", &[])?.get(0);
    // 2. a customer changes both
    db.batch_execute("UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7")?;
    // 3. the job writes what it read
    db.execute("UPDATE person SET full_name = $1 WHERE id = 7", &[&value])?;
    show(&mut db, "no condition    ")?;
    db.batch_execute("UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7")?;
    //@ The condition is checked at the moment of writing.
    db.execute("UPDATE person SET full_name = $1 WHERE id = 7 AND full_name IS NULL", &[&value])?;
    show(&mut db, "only if empty   ")
}
