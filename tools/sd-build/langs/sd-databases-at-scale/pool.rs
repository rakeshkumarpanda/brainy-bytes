//@note Real Rust programs take a finished pool from the crates r2d2 or deadpool. Here it is written by hand, so that you can see how little is in it: a channel of connections. Taking from an empty channel waits, and the Mutex lets one client after the other wait at its end.
use postgres::{Client, NoTls, SimpleQueryMessage};
use std::collections::HashSet;
use std::sync::Mutex;
use std::sync::mpsc::{Receiver, Sender, channel};
use std::time::{Duration, Instant};
use std::{env, error::Error, thread};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;

fn connect() -> Result<Client, postgres::Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Client::connect(&dsn, NoTls)
}

/// The first value of the first row, as text.
fn first(c: &mut Client, sql: &str) -> Res<String> {
    for message in c.simple_query(sql)? {
        if let SimpleQueryMessage::Row(row) = message {
            return Ok(row.get(0).unwrap_or("").to_string());
        }
    }
    Err("no row came back".into())
}

// 2. A pool. Ten connections that are lent out and given back.
//@ The whole pool is a channel of free connections. One end gives them back, the other end lends them out.
struct Pool(Sender<Client>, Mutex<Receiver<Client>>);

impl Pool {
    fn new(size: usize) -> Res<Pool> {
        let (give_back, free) = channel();
        for _ in 0..size {
            give_back.send(connect()?).map_err(|_| "the pool is closed")?;
        }
        Ok(Pool(give_back, Mutex::new(free)))
    }

    fn run(&self, sql: &str) -> Res<String> {
        //@ Waiting happens here, in an orderly line, and not inside the database.
        let mut c = self.1.lock().map_err(|_| "another client has crashed")?.recv()?;
        let answer = first(&mut c, sql);
        self.0.send(c).map_err(|_| "the pool is closed")?;
        answer
    }
}

fn fresh(sql: &str) -> Res<String> {
    first(&mut connect()?, sql)
}

fn measure(work: impl Fn(&str) -> Res<String>, n: u32) -> Res<Duration> {
    let began = Instant::now();
    for _ in 0..n {
        work("SELECT 1")?;
    }
    Ok(began.elapsed() / n)
}

fn main() -> Res<()> {
    // 1. How many can come in at all?
    let mut guests = Vec::new();
    //@ Open connections until the server says no.
    let refused = loop {
        match connect() {
            Ok(guest) => guests.push(guest),
            Err(e) => break e.as_db_error().map_or(e.to_string(), |answer| answer.message().to_string()),
        }
    };
    println!("{} connections were opened, the next one: {refused}", guests.len());
    drop(guests); // closes all of them
    thread::sleep(Duration::from_millis(500));

    let pool = Pool::new(10)?;
    let (slow, fast) = (measure(fresh, 100)?, measure(|sql| pool.run(sql), 100)?);
    println!("SELECT 1 with a new connection takes at least 5 times as long as with one from the pool: {}", slow > 5 * fast);

    // 3. 400 clients at the same moment, ten connections
    let answers: Vec<String> = thread::scope(|threads| {
        let clients: Vec<_> = (0..400).map(|_| threads.spawn(|| pool.run("SELECT pg_backend_pid()"))).collect();
        clients.into_iter().map(|client| client.join().unwrap_or(Err("a client has crashed".into()))).collect::<Res<_>>()
    })?;
    let processes: HashSet<&String> = answers.iter().collect();
    println!("{} clients were served by at most ten processes of Postgres: {}", answers.len(), processes.len() <= 10);

    // 4. What the next client finds in a shared connection
    let one = Pool::new(1)?;
    println!("client B before:             {}", one.run("SHOW statement_timeout")?);
    //@ The third argument false means for the whole session.
    one.run("SELECT set_config('statement_timeout', '50ms', false)")?; // client A changes the session
    println!("client B after client A:     {}", one.run("SHOW statement_timeout")?);
    one.run("SELECT set_config('statement_timeout', '0', false)")?;
    //@ And true means only until the end of the transaction, like SET LOCAL.
    one.run("SELECT set_config('statement_timeout', '50ms', true)")?; // true: only for this transaction
    println!("with a setting that is local: {}", one.run("SHOW statement_timeout")?);
    Ok(())
}
