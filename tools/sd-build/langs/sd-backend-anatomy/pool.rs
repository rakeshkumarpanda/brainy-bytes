//@note The pool is a list behind a mutex, with a condition variable that wakes a waiting thread. The crate r2d2 is a complete pool of this kind, and deadpool-postgres is one for async programs.
// What a connection costs, and what the size of a pool really decides. On a real Postgres.
use postgres::{Client, NoTls};
use std::env;
use std::error::Error;
use std::sync::{Condvar, Mutex, PoisonError};
use std::thread::{self, sleep};
use std::time::{Duration, Instant};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;

fn connect() -> Res<Client> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Ok(Client::connect(&dsn, NoTls)?)
}

struct Pool {
    free: Mutex<Vec<Client>>,
    returned: Condvar,
}

impl Pool {
    fn new(size: usize) -> Res<Pool> {
        let free = (0..size).map(|_| connect()).collect::<Res<Vec<_>>>()?;
        Ok(Pool { free: Mutex::new(free), returned: Condvar::new() })
    }

    fn run(&self, work: impl Fn(&mut Client) -> Res<()>) -> Res<()> {
        let free = self.free.lock().unwrap_or_else(PoisonError::into_inner);
        //@ Whoever finds the shelf empty waits here. Without a limit it would wait for ever.
        let waiting = self.returned.wait_timeout_while(free, Duration::from_secs(5), |free| free.is_empty()); // but not for ever
        let conn = waiting.unwrap_or_else(PoisonError::into_inner).0.pop(); // the list is open again after this line
        let mut conn = conn.ok_or("no connection was free")?;
        let result = work(&mut conn);
        //@ The connection must go back, whatever happened. A connection that never returns is called a leak.
        self.free.lock().unwrap_or_else(PoisonError::into_inner).push(conn); // give it back, also after an error
        self.returned.notify_one();
        result
    }
}

/// 60 requests arrive together. How long until the last one is done?
fn crowd(size: usize, job: fn(&Pool) -> Res<()>) -> Res<f64> {
    let pool = Pool::new(size)?;
    let start = Instant::now();
    thread::scope(|scope| {
        let people: Vec<_> = (0..60).map(|_| scope.spawn(|| job(&pool))).collect();
        people.into_iter().try_for_each(|person| person.join().map_err(|_| "a thread failed")?)
    })?;
    Ok(start.elapsed().as_secs_f64())
}

fn query(conn: &mut Client) -> Res<()> {
    Ok(conn.batch_execute("SELECT pg_sleep(0.02)")?) // a query of 20 ms
}

fn talk() {
    sleep(Duration::from_millis(80)); // another service answers slowly
}

fn tidy(pool: &Pool) -> Res<()> {
    //@ Tidy: the query, then the connection goes back.
    pool.run(query)?;
    //@ The slow talk happens without a connection.
    talk();
    Ok(())
}

fn greedy(pool: &Pool) -> Res<()> {
    //@ Greedy: query and talk both happen while the connection is held.
    pool.run(|conn| {
        query(conn)?;
        talk(); // the same talk, with the connection in the hand
        Ok(())
    })
}

fn main() -> Res<()> {
    let start = Instant::now();
    for _ in 0..100 {
        connect()?.batch_execute("SELECT 1")?;
    }
    let fresh = start.elapsed();

    let pool = Pool::new(1)?;
    let start = Instant::now();
    for _ in 0..100 {
        pool.run(|conn| Ok(conn.batch_execute("SELECT 1")?))?;
    }
    let kept = start.elapsed();
    println!("100 queries, each with a new connection, are more than 10 times slower: {}", fresh > 10 * kept);

    for size in [2, 6, 20] {
        println!("pool of {size:2}: tidy {:.1} s, greedy {:.1} s", crowd(size, tidy)?, crowd(size, greedy)?);
    }
    Ok(())
}
