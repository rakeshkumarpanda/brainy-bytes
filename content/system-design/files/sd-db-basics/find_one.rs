// 3.1 Database basics for design
// Program "find_one" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

// Find one customer among a million, first without an index on the email, then with one.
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

fn pages_read(db: &mut Client, sql: &str) -> Result<(String, u64)> {
    let text = one(db, &format!("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}"))?;
    let plan = &serde_json::from_str::<Value>(&text)?[0]["Plan"];
    let count = |name: &str| plan[name].as_u64().unwrap_or(0);
    Ok((plan["Node Type"].as_str().unwrap_or("?").to_string(), count("Shared Hit Blocks") + count("Shared Read Blocks")))
}

fn table_pages(db: &mut Client, name: &str) -> Result<u64> {
    Ok(one(db, &format!("SELECT pg_relation_size('{name}') / 8192"))?.parse()?)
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
    db.batch_execute("SET max_parallel_workers_per_gather = 0")?; // one worker, so the plan is easy to read
    db.batch_execute("CREATE TABLE customer (id bigint PRIMARY KEY, email text NOT NULL, city text NOT NULL)")?;
    db.batch_execute(
        "INSERT INTO customer
         SELECT n, 'user' || n || '@shop.example', 'city ' || n % 500 FROM generate_series(1, 1000000) AS n",
    )?;
    db.batch_execute("VACUUM ANALYZE customer")?;

    let query = "SELECT * FROM customer WHERE email = 'user777777@shop.example'";
    println!("the table has 1,000,000 rows in {} pages of 8 KB", thousands(table_pages(&mut db, "customer")?));
    let (name, pages) = pages_read(&mut db, query)?;
    println!("without an index:  {name}, {} pages read", thousands(pages));

    db.batch_execute("CREATE UNIQUE INDEX customer_email ON customer (email)")?;
    let (name, pages) = pages_read(&mut db, query)?;
    println!("with an index:     {name}, {} pages read", thousands(pages));

    db.batch_execute("CREATE EXTENSION pageinspect")?; // lets us look inside the index
    let row = db.query_one("SELECT root, level FROM bt_metap('customer_email')", &[])?;
    let (root, level): (i64, i64) = (row.get(0), row.get(1));
    println!("the index has {} pages in {} levels", thousands(table_pages(&mut db, "customer_email")?), level + 1);
    let items = db.query_one("SELECT count(*) FROM bt_page_items('customer_email', $1)", &[&root])?;
    println!("entries in the root page: {}", items.get::<_, i64>(0));
    for condition in ["email LIKE '%777777%'", "upper(email) = 'USER777777@SHOP.EXAMPLE'"] {
        let (name, _) = pages_read(&mut db, &format!("SELECT * FROM customer WHERE {condition}"))?;
        println!("cannot use it: {condition} -> {name}");
    }
    Ok(())
}
