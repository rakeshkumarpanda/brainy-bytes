//@note Condvar is the condition variable of Rust. Its method wait_timeout_while looks, sleeps and looks again, all under the lock of the Mutex. HTTP is only text on a socket, so this program reads and writes it by hand. In a project take axum with Tokio, where a waiting request costs no thread.
// Three pieces of news in three seconds. A client that asks every half second against one whose question stays open.
use std::error::Error;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::time::{Duration, Instant};
use std::{env, thread};

const MS: Duration = Duration::from_millis(1);

#[derive(Default)]
struct Board {
    news: Mutex<Vec<(&'static str, Instant)>>,
    arrived: Condvar,
    requests: Mutex<u32>,
}

fn open<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

/// Answers GET /news?after=2&wait=10 with one line for each piece of news: its number.
fn serve(mut line: TcpStream, board: &Board) -> Result<(), Box<dyn Error>> {
    let mut first = String::new();
    BufReader::new(&line).read_line(&mut first)?;
    let value = |name: &str| -> Option<u64> { first.split_once(name)?.1.split([' ', '&']).next()?.parse().ok() };
    let after = value("after=").ok_or("no after")? as usize;
    let wait = Duration::from_secs(value("wait=").ok_or("no wait")?);
    *open(&board.requests) += 1;
    //@ The heart of long polling. The request sleeps here until there is something newer or the time is over. With wait=0 it does not sleep at all.
    let waited = board.arrived.wait_timeout_while(open(&board.news), wait, |news| news.len() <= after);
    let (news, _) = waited.unwrap_or_else(PoisonError::into_inner);
    let body: String = (after..news.len()).map(|number| format!("{number}\n")).collect();
    drop(news); // give the lock back before writing
    write!(line, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len())?;
    Ok(())
}

// something happens after 0.7, 1.3 and 2.8 seconds
fn writer(board: &Board) {
    for (pause, text) in [(700, "goal"), (600, "goal"), (1500, "end")] {
        thread::sleep(pause * MS);
        open(&board.news).push((text, Instant::now()));
        //@ Whoever adds news wakes all waiting requests.
        board.arrived.notify_all(); // wake every open question
    }
}

/// Gives the numbers of the news that are newer.
fn ask(port: u16, after: usize, wait: u32) -> Result<Vec<usize>, Box<dyn Error>> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    //@ The client says what it knows already, so nothing is lost between two requests.
    write!(line, "GET /news?after={after}&wait={wait} HTTP/1.1\r\nHost: news\r\n\r\n")?;
    let mut answer = String::new();
    line.read_to_string(&mut answer)?;
    let (_, body) = answer.split_once("\r\n\r\n").ok_or("no answer")?;
    Ok(body.lines().map(str::parse).collect::<Result<_, _>>()?)
}

fn reader(port: u16, board: &Arc<Board>, name: &str, pause: Duration, wait: u32) -> Result<(), Box<dyn Error>> {
    open(&board.news).clear();
    *open(&board.requests) = 0;
    let mut delays = vec![];
    let shared = board.clone();
    thread::spawn(move || writer(&shared));
    while delays.len() < 3 {
        for number in ask(port, delays.len(), wait)? {
            delays.push(format!("{:.1}", open(&board.news)[number].1.elapsed().as_secs_f64()));
        }
        thread::sleep(pause);
    }
    let count = *open(&board.requests);
    println!("{name:16} about {count:2} requests, the news arrived [{}] s late", delays.join(", "));
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let board = Arc::new(Board::default());
    let shared = board.clone();
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            let board = shared.clone();
            thread::spawn(move || serve(line, &board).inspect_err(|error| eprintln!("a request failed: {error}")).is_ok());
        }
    });
    reader(port, &board, "ask every 0.5 s", 500 * MS, 0)?;
    reader(port, &board, "ask every 0.1 s", 100 * MS, 0)?;
    reader(port, &board, "long polling", 0 * MS, 10)
}
