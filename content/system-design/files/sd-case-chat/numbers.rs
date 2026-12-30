// 8.3 Chat and presence
// Program "numbers" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres rand in it.
// Save the file as src/main.rs and run it with cargo run.

// Numbers for messages on a real Postgres: a global counter that hides a message, and a counter for each chat.
use postgres::{Client, Error, NoTls};
use rand::{RngExt, SeedableRng, rngs::StdRng};
use std::{env, thread};

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Client::connect(&dsn, NoTls)
}

fn hidden_message(db: &mut Client) -> Result<(), Error> {
    println!("one counter for everything");
    let (mut one, mut two) = (connect()?, connect()?);
    let (mut a, mut b) = (one.transaction()?, two.transaction()?);
    let insert = "INSERT INTO simple (body) VALUES ($1) RETURNING id";
    println!("  A takes number {} and is slow", a.query_one(insert, &[&"from A"])?.get::<_, i64>(0));
    println!("  B takes number {} and is fast", b.query_one(insert, &[&"from B"])?.get::<_, i64>(0));
    b.commit()?;
    let seen: i64 = db.query_one("SELECT max(id) FROM simple", &[])?.get(0);
    println!("  the phone loads everything and remembers {seen}");
    a.commit()?;
    let news = db.query("SELECT body FROM simple WHERE id > $1", &[&seen])?;
    let news: Vec<&str> = news.iter().map(|row| row.get(0)).collect();
    let count = db.query("SELECT id FROM simple", &[])?.len();
    println!("  A is done. News after {seen} for the phone: {news:?} but the table holds {count}");
    Ok(())
}

/// Gives the number of the message, and whether it is new.
fn send(con: &mut Client, chat: i32, client_id: &str, body: &str) -> Result<(i32, bool), Error> {
    let mut tx = con.transaction()?;
    let last: i32 = tx.query_one("SELECT last FROM chat WHERE id = $1 FOR UPDATE", &[&chat])?.get(0); // wait for your turn
    let old = tx.query_opt("SELECT n FROM message WHERE chat = $1 AND client_id = $2", &[&chat, &client_id])?;
    if let Some(old) = old {
        return Ok((old.get(0), false));
    }
    tx.execute("INSERT INTO message VALUES ($1, $2, $3, $4)", &[&chat, &(last + 1), &client_id, &body])?;
    tx.execute("UPDATE chat SET last = last + 1 WHERE id = $1", &[&chat])?;
    tx.commit()?;
    Ok((last + 1, true))
}

/// Writes 100 messages. Gives for each repetition whether it got the old number back.
fn phone(number: u64) -> Result<Vec<bool>, Error> {
    let mut random = StdRng::seed_from_u64(number);
    let mut con = connect()?;
    let mut repeats = Vec::new();
    for i in 0..100 {
        let key = format!("p{number}-{i}");
        let (n, _) = send(&mut con, 1, &key, "hello")?;
        if random.random_bool(0.3) {
            // no answer, so once more
            repeats.push(send(&mut con, 1, &key, "hello")? == (n, false));
        }
    }
    Ok(repeats)
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    db.batch_execute(
        "CREATE TABLE simple (id bigserial PRIMARY KEY, body text);
         CREATE TABLE chat (id int PRIMARY KEY, last int NOT NULL DEFAULT 0);
         CREATE TABLE message (chat int, n int, client_id text, body text,
                               PRIMARY KEY (chat, n), UNIQUE (chat, client_id));
         INSERT INTO chat VALUES (1), (2)",
    )?;
    hidden_message(&mut db)?;

    println!("\na counter for each chat, 8 phones write 100 messages each into chat 1");
    let repeats: Vec<bool> = thread::scope(|scope| {
        let phones: Vec<_> = (0..8).map(|number| scope.spawn(move || phone(number))).collect();
        let results = phones.into_iter().map(|phone| phone.join().expect("a phone stopped in a panic"));
        Ok::<_, Error>(results.collect::<Result<Vec<_>, _>>()?.concat())
    })?;
    let stored = db.query_one("SELECT count(*), min(n), max(n) FROM message WHERE chat = 1", &[])?;
    let (count, low, high): (i64, i32, i32) = (stored.get(0), stored.get(1), stored.get(2));
    println!("  800 messages, {} of them sent twice", repeats.len());
    println!("  stored: {count}, numbers from {low} to {high}, so there is no hole and no double");
    println!("  every repetition got the old number back: {}", repeats.iter().all(|&right| right));
    let other: i32 = db.query_one("SELECT last FROM chat WHERE id = 2", &[])?.get(0);
    println!("  chat 2 was not touched, its last number is {other}");
    Ok(())
}
