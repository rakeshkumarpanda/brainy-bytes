//@note The crate serde_json turns the plan into a tree of values. The function walk visits a step and then calls itself for the steps below it.
// The planner chooses by estimates. We give it old statistics, look at its guess, then refresh them.
use postgres::{Client, NoTls, SimpleQueryMessage};
use serde_json::Value;
use std::error::Error;

const SETUP: [&str; 9] = [
    "SET max_parallel_workers_per_gather = 0",
    "CREATE TABLE customer (id bigint PRIMARY KEY, name text)",
    "INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 50000) AS n",
    //@ autovacuum_enabled = false also stops the automatic ANALYZE for this table. Never do this on a real system without a reason.
    "CREATE TABLE job (id bigint PRIMARY KEY, customer_id bigint, state text) WITH (autovacuum_enabled = false)",
    "CREATE INDEX job_state ON job (state)",
    "INSERT INTO job SELECT n, n % 50000 + 1, 'done' FROM generate_series(1, 200000) AS n",
    "ANALYZE customer",
    //@ At this moment every job is done, and the statistics say so.
    "ANALYZE job", // statistics: every job is done
    //@ Now 60,000 jobs are waiting, and the statistics do not know it.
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

//@ The program walks through the plan, which is a tree of steps.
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
        //@ Refresh the statistics after the first round, then ask again.
        db.batch_execute("ANALYZE job")?;
    }
    Ok(())
}
