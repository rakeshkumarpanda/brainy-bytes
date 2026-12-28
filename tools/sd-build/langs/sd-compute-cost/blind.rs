//@note The pool is a channel with four connections. The requests are tasks of tokio, and all of them run in one thread. So the time that Linux has counted for this thread is the time of the whole program.
// Four connections to the database, and more and more customers. What does the processor meter show?
use std::error::Error;
use std::sync::Arc;
use std::time::Duration;
use std::{env, fs};
use tokio::sync::{Mutex, mpsc};
use tokio::task::JoinSet;
use tokio::time::{Instant, sleep_until};
use tokio_postgres::{Client, NoTls};

type Result<T> = std::result::Result<T, Box<dyn Error + Send + Sync>>;

//@ Four connections, and each request needs one of them for 0.1 seconds.
const CONNECTIONS: usize = 4;
const WORK: f64 = 0.1; // each question keeps the database connection for 0.1 s

struct Pool {
    give: mpsc::Sender<Client>,
    take: Mutex<mpsc::Receiver<Client>>,
}

/// Returns how long this request had to wait for a connection.
async fn request(pool: Arc<Pool>) -> Result<Duration> {
    let arrived = Instant::now();
    //@ If all four are taken, the request stands here and costs no processor time.
    let c = pool.take.lock().await.recv().await.ok_or("the pool is closed")?; // wait here until a connection is free
    let waited = arrived.elapsed();
    //@ The database works or waits. Our program does nothing in the meantime.
    c.execute("SELECT pg_sleep($1)", &[&WORK]).await?; // the database works, our own processor does nothing
    pool.give.send(c).await?;
    Ok(waited)
}

/// The seconds that this thread has used a processor so far.
fn processor_time() -> Result<f64> {
    let nanoseconds: f64 = fs::read_to_string("/proc/thread-self/schedstat")?.split(' ').next().unwrap_or_default().parse()?;
    Ok(nanoseconds / 1e9)
}

async fn round(pool: &Arc<Pool>, rate: u32, seconds: u32) -> Result<(f64, f64, usize)> {
    let (mut longest, mut most, mut requests) = (Duration::ZERO, 0, JoinSet::new());
    let (cpu, start) = (processor_time()?, Instant::now());
    for i in 0..rate * seconds {
        //@ The requests arrive in even steps, whether the old ones are done or not.
        sleep_until(start + Duration::from_secs(1) * i / rate).await;
        requests.spawn(request(pool.clone()));
        while let Some(done) = requests.try_join_next() {
            longest = longest.max(done??);
        }
        most = most.max(requests.len()); // those that are not done yet
    }
    while let Some(done) = requests.join_next().await {
        longest = longest.max(done??);
    }
    //@ Processor time divided by time on the clock.
    let share = (processor_time()? - cpu) / start.elapsed().as_secs_f64();
    Ok((share, longest.as_secs_f64(), most))
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    let (give, take) = mpsc::channel(CONNECTIONS);
    for _ in 0..CONNECTIONS {
        let (client, connection) = tokio_postgres::connect(&env::var("SD_PG_DSN")?, NoTls).await?;
        tokio::spawn(connection); // this task carries the bytes to and fro
        give.send(client).await?;
    }
    let pool = Arc::new(Pool { give, take: Mutex::new(take) });

    println!("room for {:.0} requests per second", CONNECTIONS as f64 / WORK);
    for rate in [20, 60] {
        let (share, wait, most) = round(&pool, rate, 3).await?;
        let processor = if share < 0.25 { "below 25%" } else { "busy" };
        let waited = if wait < 0.1 { "under 0.1 s".to_string() } else { format!("about {wait:.0} s") };
        let inside = if most < 10 { "under 10".to_string() } else { format!("about {}", (most + 5) / 10 * 10) };
        println!("{rate} per second: processor {processor}, longest wait {waited}, most requests inside at once: {inside}");
    }
    Ok(())
}
