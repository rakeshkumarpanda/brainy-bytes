//@note Each worker is a thread with a connection of its own and gives back the list of its runs when it ends. The method execute says how many rows were changed, and this number is the answer of every rule here.
// An alarm clock for many machines: two schedulers, workers that borrow a job, and one worker that wakes up too late.
use postgres::{Client, Error, NoTls};
use std::collections::HashSet;
use std::{env, thread};

const LEASE: i32 = 60;

struct Loan {
    id: i64,
    job: String,
    token: i32,
}

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    Client::connect(&dsn, NoTls)
}

/// A scheduler writes down that this job is due. The key is the job and the planned time.
fn plan(con: &mut Client, job: &str, planned: i32) -> Result<u64, Error> {
    //@ Ten schedulers can call this. One row is the result.
    con.execute("INSERT INTO run (job, planned) VALUES ($1, $2) ON CONFLICT DO NOTHING", &[&job, &planned])
}

/// A worker borrows the oldest run that is due and that nobody holds. Rows locked by others are skipped.
fn take(con: &mut Client, now: i32) -> Result<Option<Loan>, Error> {
    //@ Borrow: set the end and count the number up.
    let row = con.query_opt(
        "UPDATE run SET state = 'running', until = $2, token = token + 1 WHERE id = (
             SELECT id FROM run WHERE planned <= $1 AND (state = 'waiting' OR (state = 'running' AND until <= $1))
             ORDER BY planned, id LIMIT 1 FOR UPDATE SKIP LOCKED)
         RETURNING id, job, token",
        &[&now, &(now + LEASE)],
    )?;
    Ok(row.map(|row| Loan { id: row.get("id"), job: row.get("job"), token: row.get("token") }))
}

/// The result counts only if the run still carries the number that this worker got.
fn finish(con: &mut Client, loan: &Loan, result: &str) -> Result<u64, Error> {
    //@ The number decides whether this worker still has a say.
    let sql = "UPDATE run SET state = 'done', result = $1 WHERE id = $2 AND token = $3 AND state = 'running'";
    con.execute(sql, &[&result, &loan.id, &loan.token])
}

fn work() -> Result<Vec<i64>, Error> {
    let mut con = connect()?;
    let mut got = Vec::new();
    while let Some(loan) = take(&mut con, 100)? {
        assert_eq!(finish(&mut con, &loan, "ok")?, 1, "somebody else has this run");
        got.push(loan.id);
    }
    Ok(got)
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    //@ One row for each run. The job and the planned time together are unique.
    db.batch_execute(
        "CREATE TABLE run (id bigserial PRIMARY KEY, job text NOT NULL, planned int NOT NULL,
                           state text NOT NULL DEFAULT 'waiting', until int NOT NULL DEFAULT 0,
                           token int NOT NULL DEFAULT 0, result text, UNIQUE (job, planned))",
    )?;
    let (first, second) = (plan(&mut db, "invoices", 0)?, plan(&mut db, "invoices", 0)?);
    println!("two schedulers plan the invoice run of minute 0: {first} and {second} row");
    let a = take(&mut db, 5)?.expect("the run is due");
    println!("  5 s  worker A borrows {} with number {} until second 65, and then stands still", a.job, a.token);
    println!(" 30 s  worker B looks for work: {:?}", take(&mut db, 30)?.map(|loan| loan.job));
    let b = take(&mut db, 70)?.expect("the loan of A is over");
    println!(" 70 s  worker B borrows {} with number {}", b.job, b.token);
    println!(" 90 s  worker B finishes:  {} row changed", finish(&mut db, &b, "sent by B")?);
    println!(" 95 s  worker A wakes up:  {} rows changed", finish(&mut db, &a, "sent by A")?);
    let row = db.query_one("SELECT state, result FROM run", &[])?;
    println!("       the run says: ({}, {})", row.get::<_, String>(0), row.get::<_, String>(1));

    for n in 0..400 {
        plan(&mut db, &format!("report {n}"), 100)?;
    }
    let crew: Vec<_> = (0..8).map(|_| thread::spawn(work)).collect();
    let mut got = Vec::new();
    for worker in crew {
        got.extend(worker.join().expect("a worker panicked")?);
    }
    let twice = got.len() - got.iter().collect::<HashSet<_>>().len();
    let waiting: i64 = db.query_one("SELECT count(*) FROM run WHERE state <> 'done'", &[])?.get(0);
    println!("eight workers, 400 runs due at once: done {}   done twice {twice}   still waiting {waiting}", got.len());
    Ok(())
}
