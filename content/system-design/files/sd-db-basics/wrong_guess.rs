// 3.1 Database basics for design
// Program "wrong_guess" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

// The planner chooses by estimates. We give it old statistics, look at its guess, then refresh them.
use postgres::{Client, NoTls, SimpleQueryMessage};
use serde_json::Value;
use std::error::Error;

const SETUP: [&str; 9] = [
    "SET max_parallel_workers_per_gather = 0",
    "CREATE TABLE customer (id bigint PRIMARY KEY, name text)",
    "INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 50000) AS n",
    "CREATE TABLE job (id bigint PRIMARY KEY, customer_id bigint, state text) WITH (autovacuum_enabled = false)",
    "CREATE INDEX job_state ON job (state)",
    "INSERT INTO job SELECT n, n % 50000 + 1, 'done' FROM generate_series(1, 200000) AS n",
    "ANALYZE customer",
    "ANALYZE job", // statistics: every job is done
    "UPDATE job SET state = 'waiting' WHERE id <= 60000", // then the world changes
];
const QUERY: &str = "SELECT count(c.name) FROM job j JOIN customer c ON c.id = j.customer_id WHERE j.state = 'waiting'";

/// Writes 10000 as 10,000.
fn thousands(n: u64) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn walk(step: &Value, depth: usize) {
    let number = |field: &str| step[field].as_u64().unwrap_or(0);
    let mut name = "  ".repeat(depth) + step["Node Type"].as_str().unwrap_or("?");
    if let Some(table) = step["Relation Name"].as_str() {
        name += &format!(" on {table}");
    }
    if depth > 0 {
        println!(
            "  {name:34} guessed {:>6} rows, got {:>6}, pages {:>7}",
            thousands(number("Plan Rows")),
            thousands(number("Actual Rows") * number("Actual Loops")),
            thousands(number("Shared Hit Blocks") + number("Shared Read Blocks"))
        );
    }
    for child in step["Plans"].as_array().into_iter().flatten() {
        walk(child, depth + 1);
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let dsn = std::env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    for sql in SETUP {
        db.batch_execute(sql)?;
    }

    for label in ["old statistics", "after ANALYZE job"] {
        println!("{label}");
        // simple_query gives every value as text, here the plan as JSON
        for message in db.simple_query(&format!("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {QUERY}"))? {
            if let SimpleQueryMessage::Row(row) = message {
                let answer: Value = serde_json::from_str(row.get(0).unwrap_or("[]"))?;
                walk(&answer[0]["Plan"], 0);
            }
        }
        db.batch_execute("ANALYZE job")?;
    }
    Ok(())
}
