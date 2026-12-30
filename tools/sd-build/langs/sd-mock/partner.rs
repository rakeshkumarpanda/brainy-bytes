//@note HTTP is written by hand here on both sides, and the crate serde_json writes and reads the JSON. In a real project axum is the server and reqwest the client.
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::error::Error;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::time::Duration;
use std::{env, thread};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

#[derive(Clone, Serialize, Deserialize)]
struct Order {
    id: u32,
    version: u32,
    cents: u32,
}

#[derive(Default, Serialize, Deserialize)]
#[serde(default)]
struct Page {
    orders: Vec<Order>, // empty if the answer has none
    next: Option<usize>,
    error: Option<String>,
}

static COUNT: AtomicU32 = AtomicU32::new(0);

fn partner(mut stream: TcpStream, orders: &[Order]) -> Result<()> {
    let mut lines = BufReader::new(&stream).lines();
    let first = lines.next().ok_or("an empty request")??; // GET /orders?after=3 HTTP/1.1
    while lines.next().transpose()?.is_some_and(|line| !line.is_empty()) {}
    let at: usize = first.split("after=").nth(1).and_then(|rest| rest.split(' ').next()).ok_or("no page")?.parse()?;
    let end = orders.len().min(at + 3);
    let try_later = Page { error: Some("try later".into()), ..Default::default() };
    // the 2nd and the 4th request go wrong
    let (status, page) = match COUNT.fetch_add(1, Relaxed) + 1 {
        //@ The partner tells us how long we should wait.
        2 => ("429 Too Many Requests\r\nRetry-After: 1", try_later),
        4 => ("500 Internal Server Error", try_later),
        _ => ("200 OK", Page { orders: orders[at..end].to_vec(), next: Some(end).filter(|e| *e < orders.len()), error: None }),
    };
    let body = serde_json::to_string(&page)?;
    write!(stream, "HTTP/1.1 {status}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len())?;
    Ok(())
}

struct Answer {
    status: u16,
    retry_after: Option<f64>,
    body: Page,
}

fn get(port: u16, after: usize) -> Result<Answer> {
    let mut stream = TcpStream::connect(("127.0.0.1", port))?;
    stream.set_read_timeout(Some(Duration::from_secs(5)))?;
    write!(stream, "GET /orders?after={after} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")?;
    let mut text = String::new();
    stream.read_to_string(&mut text)?;
    let (head, body) = text.split_once("\r\n\r\n").ok_or("half an answer")?;
    Ok(Answer {
        status: head.split(' ').nth(1).ok_or("no status")?.parse()?,
        retry_after: head.lines().find_map(|line| line.strip_prefix("Retry-After: ")?.parse().ok()),
        body: serde_json::from_str(body)?,
    })
}

fn sum<'a>(orders: impl IntoIterator<Item = &'a Order>) -> u32 {
    orders.into_iter().map(|o| o.cents).sum()
}

/// Reads the first page, adds up, hopes.
//@ Written in five minutes. It never looks at the status.
fn hasty(port: u16) -> Result<u32> {
    let mut body = get(port, 0)?.body;
    let mut total = sum(&body.orders);
    while let Some(next) = body.next {
        body = get(port, next)?.body;
        //@ If the answer is an error, there is no list of orders, and the sum simply stays as it is.
        total += sum(&body.orders);
    }
    Ok(total)
}

/// Asks for one page until there is a real answer.
fn patient(port: u16, after: usize) -> Result<Page> {
    for attempt in 0..5 {
        let Answer { status, retry_after, body } = get(port, after)?;
        //@ Only a real answer ends the attempts.
        if status == 200 {
            return Ok(body);
        }
        if status != 429 && status < 500 {
            return Err(format!("our own mistake: {status}").into());
        }
        //@ What the partner says comes first. Without a word from him we wait a little longer each time.
        let wait = retry_after.unwrap_or(0.1 * 2f64.powi(attempt));
        println!("  {status}, waiting {wait} s");
        thread::sleep(Duration::from_secs_f64(wait));
    }
    Err(format!("the partner is down, go on later from {after}").into())
}

struct Store {
    after: Option<usize>,
    orders: HashMap<u32, Order>,
}

fn careful(port: u16, store: &mut Store) -> Result<u32> {
    while let Some(after) = store.after {
        let page = patient(port, after)?;
        for o in page.orders {
            //@ The id decides whether we know the order, and the version which one is newer.
            if store.orders.get(&o.id).is_none_or(|old| o.version > old.version) {
                store.orders.insert(o.id, o);
            }
        }
        //@ The number of the page is remembered after its orders are stored, and never before.
        store.after = page.next; // only now, after the page is stored
    }
    Ok(sum(store.orders.values()))
}

fn main() -> Result<()> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let mut orders: Vec<Order> =
        (1..).zip([1200, 800, 2500, 400, 1900, 3000, 700]).map(|(id, cents)| Order { id, version: 1, cents }).collect();
    orders.insert(5, Order { id: 2, version: 2, cents: 950 }); // order 2 was corrected and comes again
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for stream in listener.incoming().flatten() {
            if let Err(problem) = partner(stream, &orders) {
                eprintln!("{problem}");
            }
        }
    });

    println!("hasty:   {} cents after {} requests", hasty(port)?, COUNT.swap(0, Relaxed));
    let mut store = Store { after: Some(0), orders: HashMap::new() };
    let total = careful(port, &mut store)?;
    println!("careful: {total} cents after {} requests, {} orders", COUNT.load(Relaxed), store.orders.len());
    Ok(())
}
