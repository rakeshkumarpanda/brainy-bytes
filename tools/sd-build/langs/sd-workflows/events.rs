//@note The two workers are threads with a connection of their own, and a Barrier lets both of them read before anybody writes. The amount is taken out of the JSON text by Postgres with the operator ->>.
// An account that is stored as the list of what happened to it.
use postgres::error::SqlState;
use postgres::{Client, Error, NoTls};
use serde_json::json;
use std::sync::Barrier;
use std::time::{Duration, Instant};
use std::{env, thread};

#[derive(Debug, Default)]
struct Account {
    rupees: i32,
}

struct Event {
    version: i32,
    kind: String,
    rupees: i32,
}

/// The only place that knows what an event means.
//@ All knowledge about the meaning of events is here.
fn apply(state: Account, event: &Event) -> Account {
    match event.kind.as_str() {
        "Opened" | "PaidIn" => Account { rupees: state.rupees + event.rupees },
        "PaidOut" => Account { rupees: state.rupees - event.rupees },
        //@ Old programs must survive new kinds of events.
        _ => state, // a type we do not know changes nothing
    }
}

fn connect() -> Result<Client, Error> {
    Client::connect(&env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into()), NoTls)
}

fn events_after(db: &mut Client, stream: &str, version: i32) -> Result<Vec<Event>, Error> {
    let sql = "SELECT version, type, (data->>'rupees')::int FROM event WHERE stream = $1 AND version > $2 ORDER BY version";
    let rows = db.query(sql, &[&stream, &version])?;
    Ok(rows.iter().map(|row| Event { version: row.get(0), kind: row.get(1), rupees: row.get(2) }).collect())
}

fn load(db: &mut Client, stream: &str, use_snapshot: bool) -> Result<(Account, i32), Error> {
    let (mut state, mut version) = (Account::default(), 0);
    let sql = "SELECT version, (state->>'rupees')::int FROM snapshot WHERE stream = $1";
    if let Some(row) = db.query_opt(sql, &[&stream])?.filter(|_| use_snapshot) {
        //@ Begin at the snapshot in place of an empty state.
        (version, state) = (row.get(0), Account { rupees: row.get(1) });
    }
    for event in events_after(db, stream, version)? {
        state = apply(state, &event);
        version = event.version;
    }
    Ok((state, version))
}

fn append(db: &mut Client, stream: &str, expected: i32, kind: &str, rupees: i32) -> Result<(), Error> {
    let data = json!({"rupees": rupees}).to_string();
    let sql = "INSERT INTO event (stream, version, type, data) VALUES ($1, $2, $3, $4::text::jsonb)";
    //@ I have seen everything up to expected, so mine is the next number.
    db.execute(sql, &[&stream, &(expected + 1), &kind, &data])?;
    Ok(())
}

/// Load, decide, write. If somebody else was quicker, begin again.
fn pay_out(rupees: i32, barrier: &Barrier) -> Result<String, Error> {
    let mut db = connect()?;
    for attempt in 1.. {
        let (state, version) = load(&mut db, "acc-1", true)?;
        if attempt == 1 {
            //@ For the demonstration both read before anybody writes.
            barrier.wait(); // both have read the same state
        }
        if state.rupees < rupees {
            return Ok(format!("refused at try {attempt}, only {} left", state.rupees));
        }
        match append(&mut db, "acc-1", version, "PaidOut", rupees) {
            Ok(()) => return Ok(format!("paid at try {attempt}")),
            //@ Somebody else wrote this number. Load again and decide again.
            Err(error) if error.code() == Some(&SqlState::UNIQUE_VIOLATION) => {} // the version is taken
            Err(error) => return Err(error),
        }
    }
    unreachable!("the loop has no end")
}

fn clock(db: &mut Client, use_snapshot: bool) -> Result<(Account, i32, Duration), Error> {
    let start = Instant::now();
    let (state, version) = load(db, "acc-2", use_snapshot)?;
    Ok((state, version, start.elapsed()))
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    //@ Only one event can be number 4 of an account.
    db.batch_execute(
        "CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY, stream text, version int, type text, data jsonb,
                             PRIMARY KEY (stream, version));
         CREATE TABLE snapshot (stream text PRIMARY KEY, version int, state jsonb)",
    )?;
    append(&mut db, "acc-1", 0, "Opened", 1000)?;
    append(&mut db, "acc-1", 1, "PaidIn", 500)?;
    append(&mut db, "acc-1", 2, "PaidOut", 300)?;
    println!("now: {:?}", load(&mut db, "acc-1", true)?);

    let barrier = Barrier::new(2);
    let (one, two) = thread::scope(|s| {
        let other = s.spawn(|| pay_out(700, &barrier));
        (pay_out(700, &barrier), other.join().expect("the thread ended in a panic"))
    });
    let mut notes = [one?, two?];
    notes.sort();
    println!("two want 700 at once: {notes:?}");
    println!("now: {:?}", load(&mut db, "acc-1", true)?);
    let mut past = Account::default();
    for event in events_after(&mut db, "acc-1", 0)? {
        println!("   {} {} {}", event.version, event.kind, event.rupees);
        //@ Play only the first two events.
        if event.version <= 2 {
            past = apply(past, &event);
        }
    }
    println!("after event 2 it was: {past:?}");

    //@ A second account with 50,000 events.
    db.batch_execute(
        r#"INSERT INTO event (stream, version, type, data)
           SELECT 'acc-2', n, CASE WHEN n = 1 THEN 'Opened' ELSE 'PaidIn' END, '{"rupees": 1}' FROM generate_series(1, 50000) n"#,
    )?;
    let (state, version, slow) = clock(&mut db, false)?;
    let text = json!({"rupees": state.rupees}).to_string();
    db.execute("INSERT INTO snapshot VALUES ('acc-2', $1, $2::text::jsonb)", &[&version, &text])?;
    append(&mut db, "acc-2", version, "PaidIn", 5)?;
    let (state2, version2, quick) = clock(&mut db, true)?;
    println!(
        "50,000 events: {} rupees, with a snapshot one event more: {} at version {version2}",
        state.rupees, state2.rupees
    );
    println!("the snapshot is more than 10 times quicker: {}", slow > 10 * quick);
    Ok(())
}
