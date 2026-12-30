//@note The query gives the time as text with placed::text, so every digit stays, and the cursor is packed with the crates serde_json and base64. The cursor is an Option: None before the first page and None after the last one.
//@varies The text inside the cursor is written a little differently here, so its packed letters are others than in the Python version. It carries the same time and the same number.
// Two ways to turn pages over the same 200,000 orders in a real Postgres.
use base64::{Engine, prelude::BASE64_URL_SAFE};
use postgres::{Client, NoTls, SimpleQueryMessage, types::ToSql};
use serde_json::Value;
use std::{collections::HashSet, env, error::Error};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

struct Row {
    id: i64,
    placed: String,
}

// orders.placed means the column. A bare placed after ORDER BY would mean the text that is selected.
const OFFSET: &str = "SELECT id, placed::text FROM orders ORDER BY orders.placed DESC, id DESC LIMIT $1 OFFSET $2";
const FIRST: &str = "SELECT id, placed::text FROM orders ORDER BY orders.placed DESC, id DESC LIMIT $1";
//@ The pair comparison jumps to the right place in the index.
const AFTER: &str = "SELECT id, placed::text FROM orders WHERE (orders.placed, id) < ($1::text::timestamptz, $2)
                     ORDER BY orders.placed DESC, id DESC LIMIT $3";

fn query(db: &mut Client, sql: &str, args: &[&(dyn ToSql + Sync)]) -> Result<Vec<Row>> {
    let rows = db.query(sql, args)?;
    Ok(rows.iter().map(|row| Row { id: row.get(0), placed: row.get(1) }).collect())
}

fn ids(rows: &[Row]) -> Vec<i64> {
    rows.iter().map(|row| row.id).collect()
}

/// Counts the pages of 8 kB that Postgres had to look at.
//@ We count blocks and not milliseconds, since blocks are the same on every computer.
fn blocks(db: &mut Client, sql: &str) -> Result<i64> {
    for message in db.simple_query(&format!("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}"))? {
        if let SimpleQueryMessage::Row(row) = message {
            let answer: Value = serde_json::from_str(row.get(0).unwrap_or(""))?;
            let plan = &answer[0]["Plan"];
            let read = |name| plan[name].as_i64().ok_or("the plan has no block numbers");
            return Ok(read("Shared Hit Blocks")? + read("Shared Read Blocks")?);
        }
    }
    Err("no plan".into())
}

/// The cursor: where the last page stopped.
//@ The cursor is packed, so that nobody is tempted to build one by hand.
fn encode(row: &Row) -> Result<String> {
    Ok(BASE64_URL_SAFE.encode(serde_json::to_string(&(&row.placed, row.id))?))
}

fn decode(cursor: &str) -> Result<String> {
    Ok(String::from_utf8(BASE64_URL_SAFE.decode(cursor)?)?)
}

fn page(db: &mut Client, size: usize, cursor: Option<&str>) -> Result<(Vec<i64>, Option<String>)> {
    let limit = size as i64 + 1;
    let mut rows = match cursor {
        None => query(db, FIRST, &[&limit])?,
        Some(cursor) => {
            let (placed, id): (String, i64) = serde_json::from_str(&decode(cursor)?)?;
            query(db, AFTER, &[&placed, &id, &limit])?
        }
    };
    //@ Fetch one row too many. If it is there, a next page exists.
    let more = rows.len() > size;
    rows.truncate(size);
    let next = match rows.last() {
        Some(last) if more => Some(encode(last)?),
        _ => None,
    };
    Ok((ids(&rows), next))
}

/// Writes 10000 as 10,000.
fn thousands(n: i64) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() -> Result<()> {
    let mut db = Client::connect(&env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into()), NoTls)?;
    db.batch_execute("CREATE TABLE orders (id bigint PRIMARY KEY, placed timestamptz NOT NULL, cups int NOT NULL)")?;
    db.batch_execute(
        "INSERT INTO orders SELECT g, timestamptz '2026-01-01' + (g / 3) * interval '1 second', g % 9 + 1
         FROM generate_series(1, 200000) g",
    )?; // three orders share each second
    //@ The index has the same order as the list, including the number that breaks ties.
    db.batch_execute("CREATE INDEX newest ON orders (placed DESC, id DESC)")?;
    db.batch_execute("VACUUM ANALYZE orders")?;

    println!("blocks read for a page of 20 orders");
    for deep in [0, 1000, 10_000, 100_000_i64] {
        let row = &query(&mut db, OFFSET, &[&1_i64, &deep])?[0];
        let (placed, id) = (&row.placed, row.id);
        let offset = blocks(&mut db, &OFFSET.replace("$1", "20").replace("$2", &deep.to_string()))?;
        let after = AFTER.replace("$1", &format!("'{placed}'")).replace("$2", &id.to_string()).replace("$3", "20");
        let cursor = blocks(&mut db, &after)?;
        println!("  after {:>7} orders: offset {:>5}   cursor {cursor:3}", thousands(deep), thousands(offset));
    }

    println!("a reader turns the page while 2 new orders arrive");
    let first = ids(&query(&mut db, OFFSET, &[&4_i64, &0_i64])?);
    let (page_1, cursor) = page(&mut db, 4, None)?;
    let cursor = cursor.ok_or("there must be a second page")?;
    db.batch_execute("INSERT INTO orders VALUES (200001, '2026-02-01', 1), (200002, '2026-02-01', 1)")?;
    println!("  offset: page 1 {first:?}  page 2 {:?}", ids(&query(&mut db, OFFSET, &[&4_i64, &4_i64])?));
    println!("  cursor: page 1 {page_1:?}  page 2 {:?}", page(&mut db, 4, Some(&cursor))?.0);
    println!("  the cursor looks like {cursor}");
    println!("  and means             {}", decode(&cursor)?);

    let (mut seen, mut pages, mut orders, mut cursor) = (HashSet::new(), 0, 0, None);
    loop {
        let (ids, next) = page(&mut db, 5000, cursor.as_deref())?;
        orders += ids.len();
        seen.extend(ids);
        pages += 1;
        cursor = next;
        if cursor.is_none() {
            break;
        }
    }
    let once = orders == 200_002 && seen.len() == orders;
    println!("walked {pages} pages, {} orders, each once: {once}", thousands(orders as i64));
    Ok(())
}
