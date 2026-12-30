//@note COPY is the quickest way to load many rows. The method copy_in of the crate postgres gives a writer, and each line that is written becomes a row. The crate rand makes the texts with StdRng, a generator that starts from a seed.
//@varies The random texts of Rust are others than those of Python, so the table can be a few pages larger or smaller. The number of pages with the index stays near 62.
// 60,000 product texts in a real Postgres. How many pages of 8 KB must be read to find one word?
use postgres::{Client, NoTls, SimpleQueryMessage};
use rand::rngs::StdRng;
use rand::seq::IndexedRandom;
use rand::SeedableRng;
use serde_json::Value;
use std::env;
use std::error::Error;
use std::io::Write;

/// Runs a query and returns the columns of its first row as text.
fn first_row(db: &mut Client, query: &str) -> Result<Vec<String>, Box<dyn Error>> {
    for message in db.simple_query(query)? {
        if let SimpleQueryMessage::Row(row) = message {
            return Ok((0..row.len()).map(|i| row.get(i).unwrap_or("NULL").to_string()).collect());
        }
    }
    Err("no row".into())
}

fn explain(db: &mut Client, title: &str, query: &str) -> Result<(), Box<dyn Error>> {
    let text = first_row(db, &format!("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {query}"))?;
    let all: Value = serde_json::from_str(&text[0])?;
    let plan = &all[0]["Plan"];
    let mut deepest = plan; // the step that finds the rows
    while let Some(child) = deepest["Plans"].get(0) {
        deepest = child;
    }
    let number = |name: &str| plan[name].as_f64().unwrap_or(0.0);
    //@ Pages found in memory plus pages asked from the disk.
    let pages = number("Shared Hit Blocks") + number("Shared Read Blocks");
    let kind = deepest["Node Type"].as_str().unwrap_or("");
    println!("{title:28} rows {:3}   pages read {pages:5}   {kind}", number("Actual Rows"));
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    let mut random = StdRng::seed_from_u64(5);
    let vocabulary: Vec<String> = ["lum", "tor", "vek", "san", "mil", "dra", "pon", "kel", "bri", "zug"]
        .iter()
        .flat_map(|a| ["a", "io", "en", "ur", "ix", "ola", "eth", "und", "ist", "ay"].map(|b| format!("{a}{b}")))
        .collect();
    db.batch_execute("CREATE TABLE product (id int PRIMARY KEY, text text)")?;
    let mut copy = db.copy_in("COPY product FROM STDIN")?;
    for i in 0..60_000 {
        let mut words: Vec<&str> = (0..25).filter_map(|_| vocabulary.choose(&mut random)).map(String::as_str).collect();
        if i % 1000 == 7 {
            //@ Every thousandth product sells teapots, in the plural.
            words.push("teapots"); // 60 of them sell teapots
        }
        writeln!(copy, "{i}\t{}", words.join(" "))?;
    }
    copy.finish()?;
    //@ The words are computed by Postgres for each new or changed row. Nobody can forget it.
    db.batch_execute("ALTER TABLE product ADD COLUMN words tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED")?;
    db.batch_execute("VACUUM FULL ANALYZE product")?;

    db.batch_execute("SET max_parallel_workers_per_gather = 0")?;
    //@ A plain search inside the text.
    explain(&mut db, "LIKE '%teapot%'", "SELECT id FROM product WHERE text LIKE '%teapot%'")?;
    let matching = "SELECT id FROM product WHERE words @@ to_tsquery('english', 'teapot')";
    explain(&mut db, "word match, no index", matching)?;
    //@ The inverted index.
    db.batch_execute("CREATE INDEX product_words ON product USING gin (words)")?;
    db.batch_execute("ANALYZE product")?;
    explain(&mut db, "word match, inverted index", matching)?;

    //@ What the English analyzer makes of a sentence.
    println!("{}", first_row(&mut db, "SELECT to_tsvector('english', 'The runners were running past two Teapots')")?[0]);
    let fits = db.query_one(
        "SELECT to_tsvector('english', 'red red red scarf') @@ to_tsquery('english', 'red & teapot'),
                to_tsvector('english', 'a red teapot') @@ phraseto_tsquery('english', 'teapot red')",
        &[],
    )?;
    println!("{:?}", (fits.get::<_, bool>(0), fits.get::<_, bool>(1)));
    Ok(())
}
