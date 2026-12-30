//@note HTTP is only text on a socket, so the bank and our question write it by hand here. In a project the crates axum and reqwest do this work. Rust has no exceptions. The death of our server is a value of the error type Failure, and the function that pays returns it in place of an answer.
// One payment, a server that dies at the worst moment, and a customer who presses again. Real HTTP, real Postgres.
use postgres::{Client, NoTls};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::error::Error;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex, PoisonError};
use std::{env, thread};

/// Another company. It remembers keys too: key -> (reference, amount).
type Done = Arc<Mutex<HashMap<String, (String, i64)>>>;

/// Reads one HTTP message and returns its head and its body.
fn read_message(line: &TcpStream) -> Result<(HashMap<String, String>, Value), Box<dyn Error>> {
    let mut reader = BufReader::new(line);
    let mut head = HashMap::new();
    let mut text = String::new();
    while reader.read_line(&mut text)? > 2 {
        if let Some((name, value)) = text.split_once(": ") {
            head.insert(name.to_lowercase(), value.trim_end().to_string());
        }
        text.clear();
    }
    let length: usize = head.get("content-length").map_or("0", String::as_str).parse()?;
    let mut body = vec![0; length];
    reader.read_exact(&mut body)?;
    Ok((head, serde_json::from_slice(&body)?))
}

fn charge(mut line: TcpStream, done: &Done) -> Result<(), Box<dyn Error>> {
    let (head, body) = read_message(&line)?;
    let amount = body["amount"].as_i64().ok_or("a charge needs an amount")?;
    let answer = {
        let mut done = done.lock().unwrap_or_else(PoisonError::into_inner);
        let count = done.len();
        let key = head.get("idempotency-key").cloned().unwrap_or(format!("no key {count}"));
        //@ The bank keeps the key too. A known key gives back the first result.
        let (first, _) = done.entry(key).or_insert((format!("ref-{}", count + 1), amount));
        json!({ "ref": first }).to_string()
    };
    write!(line, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{answer}", answer.len())?;
    Ok(())
}

enum Failure {
    Crash,
    Other(Box<dyn Error>),
}

impl<E: Into<Box<dyn Error>>> From<E> for Failure {
    fn from(e: E) -> Self {
        Failure::Other(e.into())
    }
}

type Answer = Result<(u16, String), Failure>;

struct Shop {
    port: u16,
    db: Client,
}

impl Shop {
    fn bank(&self, amount: i64, key: Option<&str>) -> Result<String, Box<dyn Error>> {
        let body = json!({ "amount": amount }).to_string();
        let key = key.map_or(String::new(), |key| format!("Idempotency-Key: {key}\r\n"));
        let mut line = TcpStream::connect(("127.0.0.1", self.port))?;
        write!(line, "POST /charge HTTP/1.1\r\nHost: bank\r\n{key}Content-Length: {}\r\n\r\n{body}", body.len())?;
        let (_, answer) = read_message(&line)?;
        Ok(answer["ref"].as_str().ok_or("the bank gave no reference")?.to_string())
    }

    fn careless(&mut self, amount: i64, crash: bool) -> Answer {
        //@ The careless way asks the bank and has written nothing down before.
        let reference = self.bank(amount, None)?;
        if crash {
            return Err(Failure::Crash);
        }
        Ok((200, reference))
    }

    fn careful(&mut self, key: &str, amount: i64, crash: bool) -> Answer {
        let body = hex::encode(&Sha256::digest(amount.to_string())[..6]);
        // 1. write the intention
        //@ Step 1. If the key exists already, nothing is inserted, and we go on with the old row.
        self.db.execute("INSERT INTO payment VALUES ($1, $2, 'started') ON CONFLICT DO NOTHING", &[&key, &body])?;
        let old = self.db.query_one("SELECT body, state, bank_ref FROM payment WHERE key = $1", &[&key])?;
        //@ The same key with another amount is a mistake in the program of the caller. Say so.
        if old.get::<_, &str>("body") != body {
            return Ok((422, "this key belongs to another request".into()));
        }
        if old.get::<_, &str>("state") == "done" {
            return Ok((200, format!("{} (the stored answer)", old.get::<_, &str>("bank_ref"))));
        }
        //@ Step 2. If the state is started, we ask again. This is safe because the key is the same.
        let reference = self.bank(amount, Some(key))?; // 2. ask the bank, with the same key every time
        if crash {
            return Err(Failure::Crash);
        }
        let mut tx = self.db.transaction()?; // 3. result and entries together
        //@ Step 3. Only one attempt can turn started into done, so the entries are written once.
        let won = tx.execute("UPDATE payment SET state = 'done', bank_ref = $1 WHERE key = $2 AND state = 'started'", &[&reference, &key])?;
        if won == 1 {
            tx.execute("INSERT INTO entry VALUES ($1, 'customer', $2), ($1, 'shop', $3)", &[&key, &-amount, &amount])?;
        }
        tx.commit()?;
        Ok((200, reference))
    }
}

fn press(times: u32, mut way: impl FnMut(bool) -> Answer) -> Result<(), Box<dyn Error>> {
    for n in 1..=times {
        match way(n == 1) {
            Ok((status, text)) => println!("  press {n}: {status} {text}"),
            Err(Failure::Crash) => println!("  press {n}: no answer, the server died after the bank had said yes"),
            Err(Failure::Other(e)) => return Err(e),
        }
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    let mut shop = Shop { port, db: Client::connect(&dsn, NoTls)? };
    shop.db.batch_execute(
        "CREATE TABLE payment (key text PRIMARY KEY, body text NOT NULL, state text NOT NULL, bank_ref text);
         CREATE TABLE entry (key text NOT NULL, account text NOT NULL, amount bigint NOT NULL)",
    )?;

    let done = Done::default();
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let book = Arc::clone(&done);
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            if let Err(e) = charge(line, &book) {
                eprintln!("the bank could not answer: {e}");
            }
        }
    });
    let taken = || done.lock().unwrap_or_else(PoisonError::into_inner).values().map(|(_, amount)| amount).sum::<i64>() as f64 / 100.0;

    println!("without a key");
    press(2, |crash| shop.careless(45_000, crash))?;
    println!("  the bank took {}", taken());

    done.lock().unwrap_or_else(PoisonError::into_inner).clear();
    println!("with a key");
    press(3, |crash| shop.careful("k-5f0c", 45_000, crash))?;
    let entries: i64 = shop.db.query_one("SELECT count(*) FROM entry", &[])?.get(0);
    println!("  the bank took {}   entries in our ledger: {entries}", taken());
    let (status, text) = shop.careful("k-5f0c", 99_000, false).map_err(|e| match e {
        Failure::Crash => "the server died".into(),
        Failure::Other(e) => e,
    })?;
    println!("  same key, other amount: {status} {text}");
    Ok(())
}
