// 3.2 Choosing a data model
// Program "metrics" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

// One day of measurements of 100 sensors, one point every 10 seconds, in Postgres.
use postgres::{Client, NoTls, SimpleQueryMessage};
use serde_json::Value;
use std::error::Error;

type Result<T> = std::result::Result<T, Box<dyn Error>>;

/// The first value of the first row, as text.
fn one(db: &mut Client, sql: &str) -> Result<String> {
    for message in db.simple_query(sql)? {
        if let SimpleQueryMessage::Row(row) = message {
            return Ok(row.get(0).unwrap_or_default().to_string());
        }
    }
    Err("the query gave no row".into())
}

fn number(db: &mut Client, sql: &str) -> Result<u64> {
    Ok(one(db, sql)?.parse()?)
}

/// Writes 10000 as 10,000.
fn thousands(n: u64) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() -> Result<()> {
    let dsn = std::env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    db.batch_execute("SET max_parallel_workers_per_gather = 0")?;
    db.batch_execute(
        "CREATE TABLE point (at timestamptz NOT NULL, sensor integer NOT NULL, celsius real NOT NULL)
         PARTITION BY RANGE (at)",
    )?;
    // one partition for each hour
    for h in 0..24 {
        db.batch_execute(&format!(
            "CREATE TABLE point_{h:02} PARTITION OF point
             FOR VALUES FROM ('2026-12-01 00:00+00'::timestamptz + interval '{h} hours')
             TO ('2026-12-01 00:00+00'::timestamptz + interval '{} hours')",
            h + 1
        ))?;
    }
    db.batch_execute(
        "INSERT INTO point SELECT t, s, 20 + s % 10 + extract(hour FROM t AT TIME ZONE 'UTC') / 4
         FROM generate_series('2026-12-01 00:00+00'::timestamptz, '2026-12-01 23:59:50+00', interval '10 seconds') t,
              generate_series(1, 100) s",
    )?;
    db.batch_execute("VACUUM ANALYZE point")?;
    let rows = number(&mut db, "SELECT count(*) FROM point")?;
    let size = number(&mut db, "SELECT sum(pg_relation_size(inhrelid)) FROM pg_inherits WHERE inhparent = 'point'::regclass")?;
    println!("raw points: {} rows, {:.0} MB, {:.0} bytes for each point", thousands(rows), size as f64 / 1e6, size as f64 / rows as f64);

    let text = one(
        &mut db,
        "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT avg(celsius) FROM point
         WHERE at >= '2026-12-01 22:00+00' AND at < '2026-12-01 23:00+00' AND sensor = 7",
    )?;
    let plan = &serde_json::from_str::<Value>(&text)?[0]["Plan"];
    let count = |name: &str| plan[name].as_u64().unwrap_or(0);
    let pages = count("Shared Hit Blocks") + count("Shared Read Blocks");
    println!("one hour of one sensor: {} of {} pages, the other hours are skipped", thousands(pages), thousands(size / 8192));

    db.batch_execute(
        "CREATE TABLE per_minute AS SELECT date_trunc('minute', at) AS minute, sensor, count(*) AS n,
         min(celsius) AS low, max(celsius) AS high, sum(celsius) AS total FROM point GROUP BY 1, 2",
    )?;
    let rows2 = number(&mut db, "SELECT count(*) FROM per_minute")?;
    let size2 = number(&mut db, "SELECT pg_relation_size('per_minute')")?;
    println!("one row per minute: {} rows, {:.0} MB", thousands(rows2), size2 as f64 / 1e6);

    let a = one(&mut db, "SELECT avg(celsius)::numeric(8,4) FROM point WHERE sensor = 7")?;
    let b = one(&mut db, "SELECT (sum(total) / sum(n))::numeric(8,4) FROM per_minute WHERE sensor = 7")?;
    println!("average of the day for sensor 7: {a} from the raw points, {b} from the minutes");

    db.batch_execute("DROP TABLE point_00")?; // retention: the oldest hour goes at once
    println!("after dropping the first hour: {} rows", thousands(number(&mut db, "SELECT count(*) FROM point")?));
    Ok(())
}
