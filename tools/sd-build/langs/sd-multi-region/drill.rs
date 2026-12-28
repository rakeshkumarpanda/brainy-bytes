//@note The programs pg_dump and pg_restore are started with std::process::Command. In the address of a database a later entry wins, so dbname=drill_room at the end leads to the empty database.
// Three backups lie in the cupboard, and all three files exist. Only one of them can save the shop.
use postgres::{Client, NoTls};
use std::path::{Path, PathBuf};
use std::process::{self, Command};
use std::{env, error::Error, fs};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

fn dump(dsn: &str, folder: &Path, name: &str, options: &[&str]) -> Result<PathBuf> {
    let path = folder.join(format!("{name}.dump"));
    let status = Command::new("pg_dump").args(["-Fc", "-d", dsn, "-f"]).arg(&path).args(options).status()?;
    if status.success() { Ok(path) } else { Err("pg_dump failed".into()) }
}

fn count(db: &mut Client, table: &str) -> Result<i64> {
    Ok(db.query_one(&format!("SELECT count(*) FROM {table}"), &[])?.get(0))
}

/// Restore into an empty database, then ask it questions.
fn restore_and_ask(db: &mut Client, room_dsn: &str, path: &Path) -> Result<String> {
    //@ The real test: pg_restore reads the file as it would on the bad day.
    let done = Command::new("pg_restore").args(["--exit-on-error", "-d", room_dsn]).arg(path).output()?;
    if !done.status.success() {
        let said = String::from_utf8_lossy(&done.stderr);
        return Ok(format!("FAIL  pg_restore: {}", said.trim().rsplit("error: ").next().unwrap_or_default()));
    }
    let mut room = Client::connect(room_dsn, NoTls)?;
    //@ Then we ask questions: are the tables there, and are nearly all rows in them.
    for table in ["customer", "orders"] {
        let there: bool = room.query_one("SELECT to_regclass($1::text) IS NOT NULL", &[&table])?.get(0);
        if !there {
            return Ok(format!("FAIL  the table {table} is missing"));
        }
        let (want, have) = (count(db, table)?, count(&mut room, table)?);
        if (have as f64) < want as f64 * 0.95 {
            return Ok(format!("FAIL  {table}: {have} of {want} rows"));
        }
    }
    let row = room.query_one("SELECT count(*), sum(cents) FROM orders", &[])?;
    Ok(format!("PASS  {} orders worth {} cents", row.get::<_, i64>(0), row.get::<_, i64>(1)))
}

fn drill(db: &mut Client, dsn: &str, path: &Path) -> Result<String> {
    //@ Each drill gets an empty database of its own.
    db.batch_execute("CREATE DATABASE drill_room")?;
    let verdict = restore_and_ask(db, &format!("{dsn} dbname=drill_room"), path);
    //@ The room is cleaned up again, whatever happened.
    db.batch_execute("DROP DATABASE drill_room WITH (FORCE)")?;
    verdict
}

fn main() -> Result<()> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let folder = env::temp_dir().join(format!("drill-{}", process::id()));
    fs::create_dir(&folder)?;
    let mut db = Client::connect(&dsn, NoTls)?;
    db.batch_execute("CREATE TABLE customer (id int PRIMARY KEY, name text)")?;
    db.batch_execute("CREATE TABLE orders (id int PRIMARY KEY, customer int REFERENCES customer, cents int)")?;
    db.batch_execute("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 500) n")?;
    //@ A shop with 500 customers and 20,000 orders.
    db.batch_execute("INSERT INTO orders SELECT n, 1 + n % 500, n % 900 FROM generate_series(1, 20000) n")?;

    let files = [
        //@ Two complete dumps and one that forgets the orders.
        dump(&dsn, &folder, "good", &[])?,
        dump(&dsn, &folder, "broken", &[])?,
        dump(&dsn, &folder, "partial", &["--table=customer"])?, // this one forgets a table
    ];
    let broken = fs::OpenOptions::new().write(true).open(&files[1])?;
    //@ We cut the second file. It still exists, and it is still large.
    broken.set_len(broken.metadata()?.len() * 6 / 10)?; // the disk was full, or the network broke off
    for path in &files {
        let size = if fs::metadata(path)?.len() > 0 { "yes" } else { "no" };
        let name = path.file_name().unwrap_or_default().display().to_string();
        println!("{name:13} exists: yes   not empty: {size}   drill: {}", drill(&mut db, &dsn, path)?);
    }
    fs::remove_dir_all(&folder)?;
    Ok(())
}
