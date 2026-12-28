//@note HTTP is only text on a socket, so this program reads and writes it by hand. A real server in Rust uses the crate axum or hyper. When the server drops its end of the socket, the line is closed, and the client reads nothing.
// The money moves, and the answer gets lost. What does the client know, and what may it do?
use serde_json::{Value, json};
use std::collections::{HashMap, HashSet};
use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::{env, error::Error, thread, time::Duration};

#[derive(Default)]
struct Bank {
    asha: i64,                        // her balance
    answers: HashMap<String, String>, // request key -> the answer that was given for it
    //@ The numbers of the requests whose answer will get lost. We choose the accident ourselves, so that it happens every time.
    lose_reply: HashSet<u32>,
    seen: u32,
}

impl Bank {
    /// Gives the answer, or None if it gets lost.
    fn pay(&mut self, key: Option<String>, amount: i64) -> Option<String> {
        self.seen += 1;
        let old = key.as_ref().and_then(|key| self.answers.get(key));
        let text = if let Some(text) = old {
            //@ Seen before. The old answer is given again, and the account is not touched.
            text.clone()
        } else {
            //@ The work itself.
            self.asha -= amount;
            let text = json!({"left": self.asha}).to_string();
            if let Some(key) = key {
                self.answers.insert(key, text.clone());
            }
            text
        };
        //@ The work is done, and now the line breaks before any answer.
        if self.lose_reply.contains(&self.seen) { None } else { Some(text) }
    }
}

/// Reads one request and answers it. At the end the socket is dropped, which closes the line.
fn serve(line: TcpStream, bank: &Mutex<Bank>) -> Result<(), Box<dyn Error>> {
    let mut reader = BufReader::new(&line);
    let (mut length, mut key) = (0, None);
    loop {
        let mut header = String::new();
        reader.read_line(&mut header)?;
        match header.trim_end().split_once(": ") {
            Some(("Content-Length", value)) => length = value.parse()?,
            Some(("Request-Key", value)) => key = Some(value.to_string()),
            _ if header.trim_end().is_empty() => break,
            _ => {}
        }
    }
    let mut body = vec![0; length];
    reader.read_exact(&mut body)?;
    let order: Value = serde_json::from_slice(&body)?;
    let amount = order["amount"].as_i64().ok_or("no amount")?;
    if let Some(text) = open(bank).pay(key, amount) {
        write!(&line, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{text}", text.len())?;
    }
    Ok(())
}

fn open(bank: &Mutex<Bank>) -> MutexGuard<'_, Bank> {
    bank.lock().unwrap_or_else(PoisonError::into_inner)
}

fn ask(port: u16, amount: i64, key: Option<&str>) -> io::Result<String> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    line.set_read_timeout(Some(Duration::from_secs(2)))?;
    let body = json!({"amount": amount}).to_string();
    let key = key.map_or(String::new(), |key| format!("Request-Key: {key}\r\n"));
    write!(line, "POST /pay HTTP/1.1\r\nHost: bank\r\nContent-Length: {}\r\n{key}\r\n{body}", body.len())?;
    let mut text = String::new();
    line.read_to_string(&mut text)?;
    match text.split_once("\r\n\r\n") {
        Some((_, answer)) => Ok(answer.to_string()),
        None => Err(ErrorKind::UnexpectedEof.into()),
    }
}

fn pay(port: u16, amount: i64, key: Option<&str>) -> String {
    match ask(port, amount, key) {
        Ok(text) => format!("answer {text}"),
        //@ All that the client learns is that no answer came.
        Err(error) => format!("no answer ({error})"),
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let bank = Arc::new(Mutex::new(Bank { asha: 1000, ..Bank::default() }));
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let shared = bank.clone();
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            if let Err(error) = serve(line, &shared) {
                eprintln!("a request failed: {error}");
            }
        }
    });
    let show = |what: &str, answer: String| println!("{what} {answer} | balance on the server {}", open(&bank).asha);

    match TcpStream::connect(("127.0.0.1", port + 1)) {
        Err(error) if error.kind() == ErrorKind::ConnectionRefused => {
            println!("1. never reached:   refused, so nothing happened. Balance {}", open(&bank).asha);
        }
        other => println!("somebody listens there: {other:?}"),
    }

    open(&bank).lose_reply.insert(1);
    show("2. pay 100:        ", pay(port, 100, None));
    show("   tried again:    ", pay(port, 100, None));

    open(&bank).asha = 1000;
    open(&bank).lose_reply.insert(3);
    //@ First and second try carry the same key.
    show("3. pay 100 with key", pay(port, 100, Some("order-7")));
    show("   tried again:    ", pay(port, 100, Some("order-7")));
    show("   a new order:    ", pay(port, 100, Some("order-8")));
    Ok(())
}
