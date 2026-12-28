//@note HTTP is only text on a socket, so this program reads and writes it by hand. A real door in Rust is built with the crate pingora or with axum. The threads of the servers share the settings of the door in atomic numbers and in a list with a lock.
// A door in front of an old and a new program. First the new one only gets copies, then real customers.
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::SeqCst};
use std::sync::{Mutex, PoisonError};
use std::{env, error::Error, thread, time::Duration};

type Res<T> = Result<T, Box<dyn Error>>;
type Differences = Vec<(u32, String, String)>;

static REPAIRED: AtomicBool = AtomicBool::new(false);
static SHADOW: AtomicBool = AtomicBool::new(false);
static PERCENT: AtomicU32 = AtomicU32::new(0);
static DIFFER: Mutex<Differences> = Mutex::new(Vec::new());

fn old_price(user: u32, amount: f64) -> f64 {
    //@ The secret of the old program. Every 50th customer is a student.
    if user % 50 == 0 { amount * 0.9 } else { amount } // every 50th is a student. It is written nowhere
}

fn new_price(user: u32, amount: f64) -> f64 {
    //@ The new program learns the rule only in phase 3.
    if REPAIRED.load(SeqCst) && user % 50 == 0 { amount * 0.9 } else { amount }
}

/// Reads one request and answers it with a body and the name of the program that answered.
fn reply(mut line: TcpStream, program: impl Fn(&str) -> Res<(String, String)>) -> Res<()> {
    let head: Vec<String> = BufReader::new(&line).lines().map_while(Result::ok).take_while(|l| !l.is_empty()).collect();
    let path = head.first().and_then(|first| first.split(' ').nth(1)).ok_or("no path")?;
    let (body, by) = program(path)?;
    write!(line, "HTTP/1.1 200 OK\r\nX-Answered-By: {by}\r\nContent-Length: {}\r\n\r\n{body}", body.len())?;
    Ok(())
}

fn listen(port: u16, program: impl Fn(&str) -> Res<(String, String)> + Copy + Send + 'static) -> Res<()> {
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            thread::spawn(move || {
                if let Err(error) = reply(line, program) {
                    eprintln!("a request failed: {error}");
                }
            });
        }
    });
    Ok(())
}

fn user_and_amount(path: &str) -> Res<(u32, f64)> {
    let mut parts = path.split('/').skip(2);
    Ok((parts.next().ok_or("no user")?.parse()?, parts.next().ok_or("no amount")?.parse()?))
}

fn fetch(port: u16, path: &str) -> Res<(String, String)> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    line.set_read_timeout(Some(Duration::from_secs(5)))?;
    write!(line, "GET {path} HTTP/1.1\r\nHost: shop\r\nConnection: close\r\n\r\n")?;
    let mut answer = String::new();
    line.read_to_string(&mut answer)?;
    let (head, body) = answer.split_once("\r\n\r\n").ok_or("the answer was cut off")?;
    let by = head.lines().find_map(|l| l.strip_prefix("X-Answered-By: ")).unwrap_or_default();
    Ok((body.to_string(), by.to_string()))
}

fn door(old: u16, new: u16, path: &str) -> Res<(String, String)> {
    let (user, _) = user_and_amount(path)?;
    //@ Decided by the number of the customer. Chance would show him two different prices in one hour.
    if user % 100 < PERCENT.load(SeqCst) {
        return fetch(new, path); // the same customer always meets the same program
    }
    let (body, by) = fetch(old, path)?;
    if SHADOW.load(SeqCst) {
        //@ The new program answers as well, and nobody is told.
        let (copy, _) = fetch(new, path)?; // compared and thrown away
        if copy != body {
            //@ This list is worth more than any document about the old system.
            DIFFER.lock().unwrap_or_else(PoisonError::into_inner).push((user, body.clone(), copy));
        }
    }
    Ok((body, by))
}

fn customers(port: u16, what: &str) -> Res<Differences> {
    let mut by = Vec::new();
    for user in 1..=200 {
        by.push(fetch(port, &format!("/price/{user}/200"))?.1);
    }
    let count = |name: &str| by.iter().filter(|b| *b == name).count();
    let differ = std::mem::take(&mut *DIFFER.lock().unwrap_or_else(PoisonError::into_inner));
    println!("{what:32} old: {:3}  new: {:3}  differences: {}", count("old"), count("new"), differ.len());
    Ok(differ)
}

fn main() -> Res<()> {
    let base: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let (old, new, front) = (base, base + 1, base + 2);
    let price = |(user, amount), rule: fn(u32, f64) -> f64| format!("{:.2}", rule(user, amount));
    listen(old, move |path| Ok((price(user_and_amount(path)?, old_price), "old".into())))?;
    listen(new, move |path| Ok((price(user_and_amount(path)?, new_price), "new".into())))?;
    listen(front, move |path| door(old, new, path))?;

    customers(front, "1. the door only passes on")?;
    SHADOW.store(true, SeqCst);
    let differ = customers(front, "2. copies for the new program")?;
    println!("   customer, old, new: {:?}", &differ[..differ.len().min(2)]);
    REPAIRED.store(true, SeqCst);
    customers(front, "3. copies after the repair")?;
    PERCENT.store(10, SeqCst);
    customers(front, "4. a tenth of the customers")?;
    PERCENT.store(100, SeqCst);
    customers(front, "5. everybody")?;
    Ok(())
}
