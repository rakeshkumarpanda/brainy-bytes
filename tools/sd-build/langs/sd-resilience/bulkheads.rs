//@note A pool is a channel of jobs and a fixed number of threads that take from it. HTTP is written by hand here. In a real project hyper or axum does this, and the crate tokio has a Semaphore that limits the number of calls to one neighbour.
// One service, two neighbours on a real server. The reviews hang, the stock is healthy.
use std::env;
use std::io::{BufRead, BufReader, Read, Result, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::mpsc::{Sender, channel};
use std::sync::{Arc, Mutex, PoisonError};
use std::thread::{self, sleep};
use std::time::{Duration, Instant};

fn neighbours(mut stream: TcpStream) -> Result<()> {
    let head: Vec<String> = BufReader::new(&stream).lines().map_while(Result::ok).take_while(|line| !line.is_empty()).collect();
    //@ The reviews hang. The stock is as quick as ever.
    let reviews = head.first().is_some_and(|line| line.starts_with("GET /reviews "));
    sleep(Duration::from_millis(if reviews { 2000 } else { 20 }));
    stream.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
}

fn fetch(port: u16, path: &str) -> Result<String> {
    let mut stream = TcpStream::connect(("127.0.0.1", port))?;
    write!(stream, "GET {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")?;
    let mut answer = String::new();
    stream.read_to_string(&mut answer)?;
    Ok(answer)
}

type Job = Box<dyn FnOnce() + Send>;

fn new_pool(workers: usize) -> Sender<Job> {
    let (pool, line) = channel::<Job>();
    let line = Arc::new(Mutex::new(line));
    for _ in 0..workers {
        let line = line.clone();
        thread::spawn(move || {
            loop {
                let next = line.lock().unwrap_or_else(PoisonError::into_inner).recv();
                let Ok(job) = next else { break }; // the pool is closed
                job();
            }
        });
    }
    pool
}

/// 20 customers want reviews and 20 want to buy. Who has waited less than half a second?
fn minute(port: u16, reviews: &Sender<Job>, stock: &Sender<Job>) -> usize {
    let (done, results) = channel();
    for _ in 0..20 {
        for (path, pool) in [("/reviews", reviews), ("/stock", stock)] {
            let done = done.clone();
            //@ The clock starts when the customer comes and not when a worker has time for him.
            let came = Instant::now();
            let visit = move || {
                let served = fetch(port, path).is_ok_and(|answer| answer.ends_with("ok"));
                let quick = served && came.elapsed() < Duration::from_millis(500);
                done.send(path == "/stock" && quick).unwrap_or(());
            };
            pool.send(Box::new(visit)).unwrap_or(());
        }
    }
    drop(done); // the loop over the results ends when the last job is done
    results.iter().filter(|quick| *quick).count()
}

fn main() -> Result<()> {
    let port = env::var("SD_HTTP_PORT").ok().and_then(|port| port.parse().ok()).unwrap_or(8601);
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for stream in listener.incoming().flatten() {
            thread::spawn(|| neighbours(stream));
        }
    });
    //@ Everybody shares the same ten workers.
    let one = new_pool(10);
    println!("one pool of 10 workers:     buyers served quickly: {} of 20", minute(port, &one, &one));
    //@ The same ten workers, divided.
    let (reviews, stock) = (new_pool(4), new_pool(6));
    println!("4 for reviews, 6 for stock: buyers served quickly: {} of 20", minute(port, &reviews, &stock));
    Ok(())
}
