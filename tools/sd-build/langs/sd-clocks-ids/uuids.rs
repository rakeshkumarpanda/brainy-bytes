//@note The crate uuid holds the 16 bytes and prints them, and the crate rand gives the random bits. The method copy_in of the crate postgres gives a writer, and each line that is written becomes a row.
//@varies The random numbers are others in each run, so the examples and the counts for v4 differ a little.
// The same 200,000 rows with a random key and with a key that begins with the time.
use postgres::{Client, NoTls, types::FromSqlOwned};
use std::{env, error::Error, io::Write};
use uuid::{Builder, Uuid};

const ROWS: u64 = 200_000;

fn v4() -> Uuid {
    Builder::from_random_bytes(rand::random()).into_uuid()
}

/// RFC 9562: 48 bits of time, 4 bits version, 12 random bits, 2 bits variant, 62 random bits.
fn v7(ms: u64) -> Uuid {
    let (few, many) = (rand::random::<u16>() >> 4, rand::random::<u64>() >> 2);
    //@ The layout from the standard: time, version, 12 random bits, variant, 62 random bits.
    Uuid::from_u128(u128::from(ms) << 80 | 7 << 76 | u128::from(few) << 64 | 2 << 62 | u128::from(many))
}

fn one<T: FromSqlOwned>(db: &mut Client, sql: &str) -> Result<T, postgres::Error> {
    db.query_one(sql, &[])?.try_get(0)
}

fn main() -> Result<(), Box<dyn Error>> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    let mut db = Client::connect(&dsn, NoTls)?;

    println!("example v4: {}", v4());
    let later = v7(1_765_000_001_000).to_string();
    println!("example v7: {} and one second later {}...", v7(1_765_000_000_000), &later[..13]);
    println!();
    println!("key    index   rows per page   pages touched by the last 1,000 rows   log written");
    for name in ["v4", "v7"] {
        db.batch_execute(&format!("CREATE TABLE {name} (id uuid PRIMARY KEY, n int)"))?;
        let start: String = one(&mut db, "SELECT pg_current_wal_lsn()::text")?;
        for part in (0..ROWS).step_by(1000) {
            //@ COPY is the quickest way to bring rows into Postgres.
            let mut copy = db.copy_in(&format!("COPY {name} FROM STDIN"))?;
            for n in part..part + 1000 {
                let id = if name == "v4" { v4() } else { v7(1_765_000_000_000 + n) };
                writeln!(copy, "{id}\t{n}")?;
            }
            copy.finish()?;
        }
        let log: f64 = one(&mut db, &format!("SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), '{start}')::float8"))?;
        let size: i64 = one(&mut db, &format!("SELECT pg_relation_size('{name}_pkey')"))?;
        //@ An official extension that lets us look into the pages of an index.
        db.batch_execute("CREATE EXTENSION IF NOT EXISTS pageinspect")?;
        let pages = size / 8192;
        //@ All entries of one page. We count the pages in which one of the last 1,000 rows is found.
        let touched: i64 = one(
            &mut db,
            &format!(
                "WITH leaf AS (SELECT p, (bt_page_stats('{name}_pkey', p)).type AS t FROM generate_series(1, {}) p)
                 SELECT count(DISTINCT p) FROM leaf, LATERAL bt_page_items('{name}_pkey', p) i
                 WHERE t = 'l' AND i.htid IN (SELECT ctid FROM {name} WHERE n >= {})",
                pages - 1,
                ROWS - 1000
            ),
        )?;
        let (megabytes, per_page) = (size as f64 / 1e6, ROWS as f64 / pages as f64);
        println!("{name}   {megabytes:5.1} MB  {per_page:10.0}   {touched:17} of {pages:4}   {:18.0} MB", log / 1e6);
    }
    Ok(())
}
