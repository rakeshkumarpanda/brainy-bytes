//@note The method simple_query of the crate postgres returns every value as text, which is the easiest way to the JSON plan. The crate serde_json reads that text.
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
    //@ EXPLAIN with ANALYZE runs the query and reports what happened. BUFFERS adds the number of pages.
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
    //@ By default Postgres may use several workers for a large scan. One is easier to read.
    db.batch_execute("SET max_parallel_workers_per_gather = 0")?; // one worker, so the plan is easy to read
    db.batch_execute("CREATE TABLE customer (id bigint PRIMARY KEY, email text NOT NULL, city text NOT NULL)")?;
    //@ generate_series produces the numbers from 1 to a million, and each becomes a customer.
    db.batch_execute(
        "INSERT INTO customer
         SELECT n, 'user' || n || '@shop.example', 'city ' || n % 500 FROM generate_series(1, 1000000) AS n",
    )?;
    //@ VACUUM ANALYZE tidies up and collects statistics about the table.
    db.batch_execute("VACUUM ANALYZE customer")?;

    let query = "SELECT * FROM customer WHERE email = 'user777777@shop.example'";
    println!("the table has 1,000,000 rows in {} pages of 8 KB", thousands(table_pages(&mut db, "customer")?));
    let (name, pages) = pages_read(&mut db, query)?;
    println!("without an index:  {name}, {} pages read", thousands(pages));

    //@ One line creates the index. UNIQUE also forbids a second customer with the same address.
    db.batch_execute("CREATE UNIQUE INDEX customer_email ON customer (email)")?;
    let (name, pages) = pages_read(&mut db, query)?;
    println!("with an index:     {name}, {} pages read", thousands(pages));

    //@ pageinspect is an extension that ships with Postgres and shows the inside of pages.
    db.batch_execute("CREATE EXTENSION pageinspect")?; // lets us look inside the index
    let row = db.query_one("SELECT root, level FROM bt_metap('customer_email')", &[])?;
    let (root, level): (i64, i64) = (row.get(0), row.get(1));
    println!("the index has {} pages in {} levels", thousands(table_pages(&mut db, "customer_email")?), level + 1);
    let items = db.query_one("SELECT count(*) FROM bt_page_items('customer_email', $1)", &[&root])?;
    println!("entries in the root page: {}", items.get::<_, i64>(0));
    //@ Two conditions that ask about the email in a way that the index cannot answer.
    for condition in ["email LIKE '%777777%'", "upper(email) = 'USER777777@SHOP.EXAMPLE'"] {
        let (name, _) = pages_read(&mut db, &format!("SELECT * FROM customer WHERE {condition}"))?;
        println!("cannot use it: {condition} -> {name}");
    }
    Ok(())
}
