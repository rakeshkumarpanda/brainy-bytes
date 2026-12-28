//@note The database does the work, and Rust compares two positions of the write ahead log. The type of a position is pg_lsn, which the program reads as text.
// The same 280,000 rows with keys that grow, and with random keys. We compare the size of the index and the log.
use postgres::{Client, Error, NoTls};

const FILL: [(&str, &str); 2] = [
    ("growing", "INSERT INTO growing SELECT n, 'x' FROM generate_series($1::bigint, $2::bigint) n"),
    // multiplying by a large odd number scatters the keys over the whole range and repeats none of them
    //@ Scattered keys without repetition. A real UUID would be twice as long and would make the difference larger.
    ("random", "INSERT INTO random SELECT (n * 2654435761) % 4294967296, 'x' FROM generate_series($1::bigint, $2::bigint) n"),
];

/// Writes 10000 as 10,000.
fn thousands(n: i64) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() -> Result<(), Error> {
    let dsn = std::env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    //@ A small addition that comes with Postgres and looks into the pages of an index.
    db.batch_execute("CREATE EXTENSION pgstattuple")?; // reports how full the pages of an index are
    db.batch_execute("CREATE TABLE growing (id bigint PRIMARY KEY, note text)")?;
    db.batch_execute("CREATE TABLE random  (id bigint PRIMARY KEY, note text)")?;
    for (table, sql) in FILL {
        let mut log = 0;
        //@ We play a server that runs for a long time and makes a checkpoint now and then.
        db.batch_execute("CHECKPOINT")?;
        // fourteen portions of 20,000 rows
        for part in 0..14_i64 {
            //@ The position in the write ahead log. The difference between two positions is the amount written.
            let before: String = db.query_one("SELECT pg_current_wal_insert_lsn()::text", &[])?.get(0);
            db.execute(sql, &[&(part * 20000 + 1), &(part * 20000 + 20000)])?;
            let written = "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), $1::text::pg_lsn)::bigint";
            log += db.query_one(written, &[&before])?.get::<_, i64>(0);
            db.batch_execute("CHECKPOINT")?;
        }
        let index = format!("SELECT leaf_pages, avg_leaf_density FROM pgstatindex('{table}_pkey')");
        //@ How many leaf pages there are and how full they are.
        let row = db.query_one(&index, &[])?;
        let (pages, density): (i64, f64) = (row.get(0), row.get(1));
        println!(
            "{table:8} keys: index has {:>5} leaf pages, {density:.0}% full, log written {:5.0} MB",
            thousands(pages),
            log as f64 / 1e6
        );
    }
    Ok(())
}
