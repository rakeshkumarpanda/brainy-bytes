//@note Each worker is a thread with its own connection. The function thread::scope ends when all four have ended, so no join is needed. When a connection is dropped, it closes. A job that may be missing is an Option, so it is printed as Some(41) or None.
// A job queue in one Postgres table. Four workers take jobs at the same time, first with plain row locks,
// then with SKIP LOCKED. At the end a worker dies in the middle of a job.
use postgres::{Client, Error, GenericClient, NoTls};
use std::collections::HashMap;
use std::sync::mpsc::{Sender, channel};
use std::time::{Duration, Instant};
use std::{env, thread};

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    Client::connect(&dsn, NoTls)
}

fn take_job(db: &mut impl GenericClient, skip: &str) -> Result<Option<i32>, Error> {
    //@ The first ready row, locked for this worker. The skip part is added for the second run.
    let take = format!("SELECT id FROM job WHERE state = 'ready' ORDER BY id LIMIT 1 FOR UPDATE {skip}");
    Ok(db.query_opt(&take, &[])?.map(|row| row.get(0)))
}

fn worker(skip: &str, log: Sender<i32>) -> Result<(), Error> {
    let mut conn = connect()?; // each worker has its own connection
    loop {
        //@ The lock lives as long as this transaction.
        let mut tx = conn.transaction()?; // one job, one transaction
        let Some(id) = take_job(&mut tx, skip)? else { return Ok(()) };
        thread::sleep(Duration::from_millis(50)); // the work itself
        tx.execute("UPDATE job SET state = 'done' WHERE id = $1", &[&id])?;
        //@ Work and state are saved together when the transaction ends.
        tx.commit()?;
        let _ = log.send(id);
    }
}

fn shift(db: &mut Client, skip: &str) -> Result<(), Error> {
    db.batch_execute("TRUNCATE job; INSERT INTO job SELECT n, 'send receipt ' || n FROM generate_series(1, 40) n")?;
    let (log, done) = channel();
    let start = Instant::now();
    thread::scope(|team| {
        for _ in 0..4 {
            let log = log.clone();
            team.spawn(move || worker(skip, log).expect("a worker failed"));
        }
    });
    let took = start.elapsed().as_secs_f64();
    let mut times: HashMap<i32, u32> = HashMap::new(); // how often each job was done
    for id in done.try_iter() {
        *times.entry(id).or_default() += 1;
    }
    let most = times.values().max().unwrap_or(&0);
    let name = if skip.is_empty() { "plain lock" } else { skip };
    println!("{name:12} {} jobs in {took:.1} s, most often done: {most} time", times.len());
    Ok(())
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    db.batch_execute("CREATE TABLE job (id int PRIMARY KEY, task text, state text DEFAULT 'ready')")?;
    shift(&mut db, "")?;
    shift(&mut db, "SKIP LOCKED")?;

    let left: i64 = db.query_one("SELECT count(*) FROM job WHERE state = 'ready'", &[])?.get(0);
    println!("jobs left: {left}");
    db.batch_execute("INSERT INTO job VALUES (41, 'send receipt 41')")?;
    let mut dying = connect()?; // this worker takes job 41 and will crash
    //@ This worker never commits.
    dying.batch_execute("BEGIN")?;
    println!("dying worker holds job {:?}", take_job(&mut dying, "SKIP LOCKED")?);
    println!("another worker sees {:?}", take_job(&mut db, "SKIP LOCKED")?);
    //@ Postgres notices the broken connection and takes everything back.
    drop(dying); // the connection breaks, no commit
    thread::sleep(Duration::from_millis(200));
    println!("after the crash another worker sees job {:?}", take_job(&mut db, "SKIP LOCKED")?);
    Ok(())
}
