//@note In Rust a Mutex holds the data that it protects. So the entry of the map, the database in which a small shard lives, stands inside the lock of this shard, and nobody can read it without taking the lock.
// Twelve small shards on two databases become twelve small shards on three, while somebody keeps writing.
use postgres::{Client, Config, NoTls};
use std::collections::{BTreeMap, HashMap};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Mutex, MutexGuard};
use std::time::{Duration, Instant};
use std::{env, error::Error, thread};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;
type Pages = HashMap<(i32, i32), i32>; // (workspace, id) -> version

//@ The boxes. A row is assigned to a box for ever, and only the box changes its house.
const SMALL: usize = 12; // logical shards. This number never changes.
const LETTERS: [&str; 3] = ["a", "b", "c"];

fn config() -> Res<Config> {
    Ok(env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into()).parse()?)
}

/// Connections to the databases 0, 1 and 2, which have the letters a, b and c.
fn connect_all() -> Res<Vec<Client>> {
    let base = config()?.get_dbname().unwrap_or("postgres").to_string();
    LETTERS.iter().map(|letter| Ok(config()?.dbname(&format!("{base}_{letter}")).connect(NoTls)?)).collect()
}

fn create(db: &mut Client, s: usize) -> Res<()> {
    Ok(db.batch_execute(&format!(
        "CREATE SCHEMA s{s};
         CREATE TABLE s{s}.page (workspace int, id int, version int, PRIMARY KEY (workspace, id))"
    ))?)
}

fn save(db: &mut Client, s: usize, (workspace, id): (i32, i32), version: i32, condition: &str) -> Res<()> {
    let sql = format!(
        "INSERT INTO s{s}.page VALUES ($1, $2, $3) ON CONFLICT (workspace, id)
         DO UPDATE SET version = excluded.version {condition}"
    );
    db.execute(&sql, &[&workspace, &id, &version])?;
    Ok(())
}

/// The pages of a small shard that have changed since the version seen.
fn newer(db: &mut Client, s: usize, seen: i32) -> Res<Pages> {
    //@ Only what is newer than the last round. A real tool reads the changes from the log.
    let rows = db.query(&format!("SELECT * FROM s{s}.page WHERE version > $1"), &[&seen])?;
    Ok(rows.iter().map(|row| ((row.get(0), row.get(1)), row.get(2))).collect())
}

/// Takes the lock. It can only fail if another thread has crashed while it held the lock.
fn lock(home: &Mutex<usize>) -> MutexGuard<'_, usize> {
    home.lock().expect("the other thread has crashed")
}

/// Writes until it is told to stop, and returns what it wrote and its longest wait.
fn write(homes: &[Mutex<usize>], stop: &AtomicBool) -> Res<(Pages, Duration)> {
    let mut me = connect_all()?;
    let (mut truth, mut slowest) = (Pages::new(), Duration::ZERO);
    for n in 1.. {
        if stop.load(Ordering::Relaxed) {
            break;
        }
        let page = (n % 60, n % 7);
        let s = page.0 as usize % SMALL; // in real life the hash of the workspace id
        let began = Instant::now();
        //@ In a real system the router holds back writes for this one shard, or the database takes a lock.
        let home = lock(&homes[s]); // stands for the short stop of one small shard
        save(&mut me[*home], s, page, n, "")?;
        truth.insert(page, n);
        drop(home); // gives the lock back
        slowest = slowest.max(began.elapsed());
    }
    Ok((truth, slowest))
}

fn move_shard(db: &mut [Client], homes: &[Mutex<usize>], s: usize, to: usize) -> Res<()> {
    let from = *lock(&homes[s]);
    create(&mut db[to], s)?;
    let mut seen = 0;
    let mut copy = |db: &mut [Client]| -> Res<()> {
        for (page, version) in newer(&mut db[from], s, seen)? {
            //@ Never write something old over something new.
            save(&mut db[to], s, page, version, "WHERE page.version < excluded.version")?;
            seen = seen.max(version);
        }
        Ok(())
    };
    //@ Three rounds. The first two run while the writer goes on.
    copy(db)?;
    copy(db)?; // what changed since then
    let mut home = lock(&homes[s]);
    copy(db)?; // the last bit
    *home = to; // one entry in the map changes
    drop(home);
    Ok(db[from].batch_execute(&format!("DROP SCHEMA s{s} CASCADE"))?)
}

fn show(title: &str, homes: &[Mutex<usize>]) {
    let mut all: BTreeMap<&str, Vec<usize>> = LETTERS.map(|letter| (letter, vec![])).into();
    for (s, home) in homes.iter().enumerate() {
        all.entry(LETTERS[*lock(home)]).or_default().push(s);
    }
    println!("{title} {all:?}");
}

fn reshard() -> Res<()> {
    let mut db = connect_all()?;
    //@ The list on the wall.
    let homes: Vec<Mutex<usize>> = (0..SMALL).map(|s| Mutex::new(s % 2)).collect(); // the map: small shard -> database
    for s in 0..SMALL {
        create(&mut db[s % 2], s)?;
    }

    let stop = AtomicBool::new(false);
    let (truth, slowest) = thread::scope(|threads| {
        let writer = threads.spawn(|| write(&homes, &stop));
        thread::sleep(Duration::from_millis(500));
        show("before:", &homes);
        let moved = [8, 9, 10, 11].iter().try_for_each(|&s| move_shard(&mut db, &homes, s, 2));
        show("after: ", &homes);
        thread::sleep(Duration::from_millis(300));
        stop.store(true, Ordering::Relaxed);
        moved?;
        writer.join().expect("the writer has crashed")
    })?;

    let mut found = Pages::new();
    for (s, home) in homes.iter().enumerate() {
        found.extend(newer(&mut db[*lock(home)], s, 0)?);
    }
    println!("pages written: {}  all there with the newest version: {}", truth.len(), found == truth);
    println!("small shards moved: 4 of 12, longest wait of a writer below half a second: {}", slowest < Duration::from_millis(500));
    Ok(())
}

fn main() -> Res<()> {
    let mut admin = config()?.connect(NoTls)?;
    let base = config()?.get_dbname().unwrap_or("postgres").to_string();
    for letter in LETTERS {
        admin.batch_execute(&format!("CREATE DATABASE {base}_{letter}"))?;
    }
    let result = reshard();
    for letter in LETTERS {
        admin.batch_execute(&format!("DROP DATABASE IF EXISTS {base}_{letter} WITH (FORCE)"))?;
    }
    result
}
