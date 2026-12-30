//@note A transaction in the crate postgres is a value. If it goes out of scope without commit, everything is taken back, so an early return is enough for the crash. Both a client and a transaction are a GenericClient, so the function add_up works with each of them.
// 1,000 clicks lie in a log. The counter that reads them falls over three times. Two ways to remember how far it came.
use postgres::{Client, Error, GenericClient, NoTls};
use rand::{RngExt, SeedableRng, rngs::StdRng, seq::index::sample};
use std::collections::{HashMap, HashSet};
use std::env;

#[derive(Clone, Copy)]
struct Click {
    id: i32,
    ad: i32,
    minute: i32, // in which it happened
}

const BATCH: usize = 100;
const CRASHES: [usize; 3] = [200, 500, 900];

enum Ending {
    Done,
    Crash,
}

fn add_up(db: &mut impl GenericClient, batch: &[Click], dedupe: bool) -> Result<(), Error> {
    let mut batch = batch.to_vec();
    if dedupe {
        // only clicks whose id is new count
        let ids: Vec<i32> = batch.iter().map(|click| click.id).collect();
        //@ Only ids that are new come back from this command.
        let rows = db.query("INSERT INTO seen SELECT unnest($1::int[]) ON CONFLICT DO NOTHING RETURNING click_id", &[&ids])?;
        let fresh: HashSet<i32> = rows.iter().map(|row| row.get(0)).collect();
        batch.retain(|click| fresh.contains(&click.id));
    }
    let mut sums: HashMap<(i32, i32), i32> = HashMap::new();
    for click in batch {
        *sums.entry((click.ad, click.minute)).or_insert(0) += 1;
    }
    for ((ad, minute), n) in sums {
        db.execute(
            "INSERT INTO per_minute VALUES ($1, $2, $3)
             ON CONFLICT (ad, minute) DO UPDATE SET clicks = per_minute.clicks + excluded.clicks",
            &[&ad, &minute, &n],
        )?;
    }
    Ok(())
}

fn work(db: &mut impl GenericClient, log: &[Click], at: usize, crashes: &mut HashSet<usize>, dedupe: bool) -> Result<Ending, Error> {
    add_up(db, &log[at..log.len().min(at + BATCH)], dedupe)?;
    //@ In the careless way the sums are saved now, and the place is not.
    if crashes.remove(&at) {
        return Ok(Ending::Crash);
    }
    db.execute("UPDATE progress SET next = $1", &[&((at + BATCH) as i32)])?;
    Ok(Ending::Done)
}

fn step(db: &mut Client, log: &[Click], at: usize, crashes: &mut HashSet<usize>, together: bool, dedupe: bool) -> Result<Ending, Error> {
    if !together {
        return work(db, log, at, crashes, dedupe);
    }
    //@ One stroke of the pen: the sums, the ids and the place, both or none.
    let mut transaction = db.transaction()?;
    let ending = work(&mut transaction, log, at, crashes, dedupe)?;
    if matches!(ending, Ending::Done) {
        transaction.commit()?;
    }
    Ok(ending)
}

fn count(db: &mut Client, log: &[Click], name: &str, together: bool, dedupe: bool) -> Result<(), Error> {
    db.batch_execute("TRUNCATE per_minute, progress, seen; INSERT INTO progress VALUES ('clicks', 0)")?;
    let mut crashes = HashSet::from(CRASHES);
    let (mut restarts, mut at) = (0, 0);
    while at < log.len() {
        if let Ending::Crash = step(db, log, at, &mut crashes, together, dedupe)? {
            restarts += 1; // a new process starts and reads the table progress
        }
        at = db.query_one("SELECT next FROM progress", &[])?.get::<_, i32>(0) as usize;
    }
    let total: i64 = db.query_one("SELECT sum(clicks) FROM per_minute", &[])?.get(0);
    println!("{name:38} {restarts} restarts, {total:5} clicks on the bill");
    Ok(())
}

fn main() -> Result<(), Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    //@ The sums, one row for each advertisement and minute.
    db.batch_execute("CREATE TABLE per_minute (ad int, minute int, clicks int NOT NULL, PRIMARY KEY (ad, minute))")?;
    //@ The notebook: how far have we read.
    db.batch_execute("CREATE TABLE progress (name text PRIMARY KEY, next int NOT NULL)")?;
    //@ Every click id that was counted.
    db.batch_execute("CREATE TABLE seen (click_id int PRIMARY KEY)")?;

    let mut random = StdRng::seed_from_u64(7);
    let mut log: Vec<Click> =
        (0..1000).map(|id| Click { id, ad: random.random_range(0..5), minute: random.random_range(0..3) }).collect();
    //@ 40 clicks are in the log twice.
    for n in sample(&mut random, 1000, 40) {
        log.push(log[n]); // 40 phones got no answer and sent their click again
    }

    let different: HashSet<i32> = log.iter().map(|click| click.id).collect();
    println!("true number of clicks: {}   lines in the log: {}", different.len(), log.len());
    count(&mut db, &log, "place saved after the sums", false, false)?;
    count(&mut db, &log, "place and sums in one transaction", true, false)?;
    count(&mut db, &log, "the same, and each click id once", true, true)?;
    Ok(())
}
