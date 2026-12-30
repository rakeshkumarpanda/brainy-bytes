//@note The method simple_query returns the plan as text, and the crate serde_json takes it apart. The method execute returns the number of added rows, as rowcount does in Python.
// The scan table of the parcel service in a real Postgres: a good key, a poor key, and the same scan sent twice.
use postgres::{Client, NoTls, SimpleQueryMessage};
use serde_json::Value;
use std::env;
use std::error::Error;

const QUESTION: &str = "SELECT scanned_at, place, status FROM scan WHERE parcel_id = 777 ORDER BY scanned_at DESC";

fn look(db: &mut Client, label: &str) -> Result<(), Box<dyn Error>> {
    //@ Postgres tells us how it found the rows and how many pages it touched.
    let answer = db.simple_query(&format!("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {QUESTION}"))?;
    let text = answer.iter().find_map(|message| match message {
        SimpleQueryMessage::Row(row) => row.get(0),
        _ => None,
    });
    let plan: Value = serde_json::from_str(text.ok_or("Postgres sent no plan")?)?;
    let number = |name: &str| plan[0]["Plan"][name].as_f64().ok_or(format!("the plan has no {name}"));
    let pages = number("Shared Hit Blocks")? + number("Shared Read Blocks")?;
    println!("{label:28} {} rows found, {:>5} pages of 8 kB read", number("Actual Rows")?, thousands(pages as i64));
    Ok(())
}

/// Writes 240000 as 240,000.
fn thousands(n: i64) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() -> Result<(), Box<dyn Error>> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    db.batch_execute("DROP TABLE IF EXISTS scan")?;
    //@ One row for each scan. No row is ever changed.
    db.batch_execute(
        "CREATE TABLE scan (
            parcel_id  bigint      NOT NULL,
            scanned_at timestamptz NOT NULL,
            event_id   bigint      NOT NULL,
            place      text        NOT NULL,
            status     text        NOT NULL
        )",
    )?;
    db.batch_execute(
        "INSERT INTO scan
        SELECT p, timestamptz '2026-12-01 08:00+00' + n * interval '3 hours', p * 100 + n, 'depot ' || n, 'moved'
        FROM generate_series(1, 12) n, generate_series(1, 20000) p",
    )?;
    db.batch_execute("ANALYZE scan")?;

    let count: i64 = db.query_one("SELECT count(*) FROM scan", &[])?.get(0);
    println!("rows in the table: {}", thousands(count));
    look(&mut db, "no key")?;
    //@ A key that is unique, but does not help with our question.
    db.batch_execute("ALTER TABLE scan ADD PRIMARY KEY (event_id)")?;
    look(&mut db, "key on event_id")?;
    db.batch_execute("ALTER TABLE scan DROP CONSTRAINT scan_pkey")?;
    //@ Parcel first, then the time, then the event to tell two scans apart.
    db.batch_execute("ALTER TABLE scan ADD PRIMARY KEY (parcel_id, scanned_at, event_id)")?;
    look(&mut db, "key starts with parcel_id")?;

    for attempt in 1..=2 {
        //@ If the key exists already, do nothing and do not fail.
        let added = db.execute(
            "INSERT INTO scan VALUES (777, '2026-12-03 09:00+00', 77799, 'depot 13', 'delivered')
            ON CONFLICT DO NOTHING",
            &[],
        )?;
        println!("attempt {attempt} to store event 77799: {added} row added");
    }
    Ok(())
}
