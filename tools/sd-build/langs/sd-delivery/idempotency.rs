//@note The value tx is the transaction. If it goes out of scope without a commit, for example after an error with ?, everything is taken back. HTTP is only text on a socket, so this program reads and writes it by hand. A real server in Rust uses the crate axum or hyper.
// A payment server that can be asked twice. The client loses an answer, clicks twice and makes mistakes.
use postgres::{Client, NoTls};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::HashSet;
use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, error::Error, thread, time::Duration};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;

fn connect() -> Res<Client> {
    Ok(Client::connect(&env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into()), NoTls)?)
}

fn pay(key: &str, raw: &[u8]) -> Res<(i32, String)> {
    //@ The same content gives the same hash.
    let fingerprint = hex::encode(Sha256::digest(raw));
    let mut conn = connect()?;
    //@ Everything from here to commit is saved together or not at all.
    let mut tx = conn.transaction()?;
    //@ Claim the key. If another transaction holds the same key, this line waits for it.
    let new = tx.execute("INSERT INTO idempotency VALUES ($1, $2) ON CONFLICT DO NOTHING", &[&key, &fingerprint])?;
    //@ Somebody was here before. Compare and send the stored answer.
    if new == 0 {
        let old = tx.query_one("SELECT fingerprint, status, body FROM idempotency WHERE key = $1", &[&key])?;
        let same = old.get::<_, String>("fingerprint") == fingerprint;
        return Ok(if same {
            (old.get("status"), old.get("body"))
        } else {
            (422, r#"{"error": "key was used for another request"}"#.into())
        });
    }
    let order: Value = serde_json::from_slice(raw)?;
    let rupees = order["rupees"].as_i64().ok_or("no rupees")? as i32;
    let number: i32 = tx.query_one("INSERT INTO payment (rupees) VALUES ($1) RETURNING id", &[&rupees])?.get(0);
    let (status, body) = (201, json!({"payment": number}).to_string());
    //@ The answer is saved in the same transaction as the payment.
    tx.execute("UPDATE idempotency SET status = $1, body = $2 WHERE key = $3", &[&status, &body, &key])?;
    tx.commit()?;
    Ok((status, body))
}

/// Reads one request and answers it. At the end the socket is dropped, which closes the line.
fn serve(line: TcpStream) -> Res<()> {
    let mut reader = BufReader::new(&line);
    let (mut length, mut key, mut lose) = (0, None, false);
    for header in reader.by_ref().lines() {
        match header?.split_once(": ") {
            Some(("Content-Length", value)) => length = value.parse()?,
            Some(("Idempotency-Key", value)) => key = Some(value.to_string()),
            Some(("X-Lose-Answer", _)) => lose = true,
            Some(_) => {}
            None if length > 0 => break, // the empty line behind the headers
            None => {}
        }
    }
    let mut raw = vec![0; length];
    reader.read_exact(&mut raw)?;
    let (status, body) = match key {
        Some(key) => pay(&key, &raw)?,
        None => (400, r#"{"error": "Idempotency-Key is missing"}"#.into()),
    };
    if lose {
        //@ The bad phone line.
        return Ok(()); // the work is done, the answer never leaves
    }
    write!(&line, "HTTP/1.1 {status} \r\nContent-Length: {}\r\n\r\n{body}", body.len())?;
    Ok(())
}

fn send(port: u16, rupees: i32, key: Option<&str>, lose: bool) -> io::Result<String> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    line.set_read_timeout(Some(Duration::from_secs(5)))?;
    let body = json!({"rupees": rupees}).to_string();
    let mut headers = format!("Host: shop\r\nContent-Length: {}\r\n", body.len());
    if let Some(key) = key {
        headers += &format!("Idempotency-Key: {key}\r\n");
    }
    if lose {
        headers += "X-Lose-Answer: yes\r\n";
    }
    write!(line, "POST /payments HTTP/1.1\r\n{headers}\r\n{body}")?;
    let mut text = String::new();
    line.read_to_string(&mut text)?;
    let (head, body) = text.split_once("\r\n\r\n").ok_or(ErrorKind::UnexpectedEof)?;
    Ok(format!("{} {body}", head.split(' ').nth(1).unwrap_or_default()))
}

/// 128 random bits. With so many, nobody ever draws the same key twice.
fn new_key() -> String {
    format!("{:032x}", rand::random::<u128>())
}

fn main() -> Res<()> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let mut db = connect()?;
    //@ The primary key of the table idempotency is what makes the claim safe.
    db.batch_execute(
        "CREATE TABLE payment (id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rupees int);
         CREATE TABLE idempotency (key text PRIMARY KEY, fingerprint text, status int, body text)",
    )?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            thread::spawn(|| serve(line).inspect_err(|error| eprintln!("a request failed: {error}")));
        }
    });
    let ask = |rupees, key, lose| send(port, rupees, key, lose).unwrap_or("no answer".into());
    let mut count = || db.query_one("SELECT count(*) FROM payment", &[]).map(|row| row.get::<_, i64>(0));

    //@ One key for one wish. The second try uses it again.
    let key = new_key(); // made once, before the first try
    println!("first try:         {}", ask(500, Some(&key), true));
    println!("second try:        {}  payments: {}", ask(500, Some(&key), false), count()?);

    let key = new_key();
    //@ Five threads at the same time with the same key. The scope waits for all of them.
    let answers: HashSet<String> = thread::scope(|s| {
        let clicks: Vec<_> = (0..5).map(|_| s.spawn(|| ask(800, Some(&key), false))).collect();
        clicks.into_iter().flat_map(|click| click.join()).collect()
    });
    println!("five at once:      {}  payments: {}", Vec::from_iter(answers).join(" and "), count()?);
    println!("same key, 900:     {}", ask(900, Some(&key), false));
    println!("no key:            {}", ask(100, None, false));
    println!("a new key, again 800: {}  payments: {}", ask(800, Some(&new_key()), false), count()?);
    Ok(())
}
