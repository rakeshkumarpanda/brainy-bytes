//@note HTTP is only text on a socket, so this program reads and writes it by hand. A real server in Rust uses the crate axum or hyper, and tower has a layer for limits. The buckets are inside a Mutex, so the compiler does not let anybody touch them without the lock.
// A server with a limit and two clients that each need 10 answers. One reads the waiting time, one does not.
use std::collections::HashMap;
use std::error::Error;
use std::io::{self, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use std::{env, thread};

//@ Four at once, then two per second for each key.
const SIZE: f64 = 4.0;
const RATE: f64 = 2.0;

type Buckets = Arc<Mutex<HashMap<String, (f64, Instant)>>>;

fn header<'a>(text: &'a str, name: &str) -> Option<&'a str> {
    text.lines().filter_map(|line| line.split_once(": ")).find(|(key, _)| key.eq_ignore_ascii_case(name)).map(|(_, value)| value)
}

fn shop(mut client: TcpStream, buckets: &Buckets) -> io::Result<()> {
    let mut bytes = [0; 1024];
    let length = client.read(&mut bytes)?; // a request this short arrives in one piece
    let request = String::from_utf8_lossy(&bytes[..length]);
    let who = header(&request, "X-Api-Key").unwrap_or("").to_string();
    let now = Instant::now();
    let tokens = {
        //@ One process, so a lock around the decision is enough here.
        let mut buckets = buckets.lock().unwrap();
        let (tokens, last) = buckets.entry(who).or_insert((SIZE, now));
        let there = SIZE.min(*tokens + now.duration_since(*last).as_secs_f64() * RATE);
        *tokens = if there >= 1.0 { there - 1.0 } else { there };
        *last = now;
        there
    };
    let (status, wait, body) = if tokens >= 1.0 {
        ("200 OK", String::new(), "here you are")
    } else {
        let seconds = (1.0 - tokens) / RATE;
        //@ The status tells the program what happened.
        //@ Retry-After has whole seconds, so round up, or the client is early.
        ("429 Too Many Requests", format!("Retry-After: {}\r\n", seconds as u64 + 1), "too many requests")
    };
    let length = body.len();
    client.write_all(format!("HTTP/1.1 {status}\r\n{wait}Content-Length: {length}\r\nConnection: close\r\n\r\n{body}").as_bytes())
}

/// Returns nothing after a good answer, or the waiting time after a refusal.
fn ask(port: u16, who: &str) -> Result<Option<Duration>, Box<dyn Error>> {
    let mut server = TcpStream::connect(("127.0.0.1", port))?;
    server.write_all(format!("GET / HTTP/1.1\r\nHost: shop\r\nX-Api-Key: {who}\r\n\r\n").as_bytes())?;
    let mut answer = String::new();
    server.read_to_string(&mut answer)?;
    if answer.starts_with("HTTP/1.1 200") {
        return Ok(None);
    }
    let seconds = header(&answer, "Retry-After").ok_or("no waiting time in the answer")?.parse()?;
    Ok(Some(Duration::from_secs(seconds)))
}

fn client(port: u16, who: &str, patient: bool) -> Result<(), Box<dyn Error>> {
    let (mut good, mut refused) = (0, 0);
    let start = Instant::now();
    while good < 10 {
        match ask(port, who)? {
            None => good += 1,
            Some(wait) => {
                refused += 1;
                //@ The only difference between the two clients.
                thread::sleep(if patient { wait } else { Duration::from_millis(10) });
            }
        }
    }
    let shown = if patient { refused.to_string() } else { format!("more than {}", refused / 100 * 100) };
    let seconds = start.elapsed().as_secs_f64();
    println!("{who:8} {good} answers, refused {shown} times, finished after about {seconds:.0} s");
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8000".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let buckets = Buckets::default();
    thread::spawn(move || {
        for stream in listener.incoming().flatten() {
            let buckets = buckets.clone();
            thread::spawn(move || shop(stream, &buckets));
        }
    });
    client(port, "patient", true)?;
    client(port, "hasty", false)
}
