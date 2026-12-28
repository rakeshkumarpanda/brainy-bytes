// 3.2 Choosing a data model
// Program "friends" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

// Friends of friends in Postgres: a table of edges and a query that calls itself.
use postgres::{Client, NoTls, SimpleQueryMessage};
use serde_json::Value;
use std::error::Error;

type Result<T> = std::result::Result<T, Box<dyn Error>>;

const PEOPLE: i64 = 100000;
const FRIENDS: i64 = 20;

fn walk(depth: u32) -> String {
    format!(
        "
WITH RECURSIVE reach (person, hops) AS (
    SELECT 1::bigint, 0
  UNION                                     -- UNION drops duplicates, so a pair is followed once
    SELECT k.b, r.hops + 1 FROM reach r JOIN knows k ON k.a = r.person WHERE r.hops < {depth}
)
SELECT count(DISTINCT person) - 1 FROM reach"
    )
}

/// The first value of the first row, as text.
fn one(db: &mut Client, sql: &str) -> Result<String> {
    for message in db.simple_query(sql)? {
        if let SimpleQueryMessage::Row(row) = message {
            return Ok(row.get(0).unwrap_or_default().to_string());
        }
    }
    Err("the query gave no row".into())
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
    db.batch_execute("CREATE TABLE knows (a bigint, b bigint, PRIMARY KEY (a, b))")?;
    // everybody gets 20 friends, spread over the whole network by a simple formula
    db.execute(
        "INSERT INTO knows SELECT p, (p * 31 + k * 7919 + p * k) % $1::bigint + 1
         FROM generate_series(1, $1::bigint) p, generate_series(1, $2::bigint) k ON CONFLICT DO NOTHING",
        &[&PEOPLE, &FRIENDS],
    )?;
    db.batch_execute("VACUUM ANALYZE knows")?;

    for depth in 1..=4 {
        let text = one(&mut db, &format!("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {}", walk(depth)))?;
        let plan = &serde_json::from_str::<Value>(&text)?[0]["Plan"];
        let count = |name: &str| plan[name].as_u64().unwrap_or(0);
        let pages = count("Shared Hit Blocks") + count("Shared Read Blocks");
        let found: u64 = one(&mut db, &walk(depth))?.parse()?;
        println!("up to {depth} hops: {:>7} people reached, {:>9} page reads", thousands(found), thousands(pages));
    }
    Ok(())
}
