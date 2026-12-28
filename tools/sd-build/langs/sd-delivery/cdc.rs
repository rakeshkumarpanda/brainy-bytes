//@note The programs initdb and pg_ctl are started with std::process::Command. The slot is read with ordinary SQL functions, so the crate postgres is enough. The method drop stops the server at the end, also after an error.
// Reading the changes of a real Postgres out of its log, with a logical replication slot.
use postgres::{Client, NoTls};
use std::os::unix::fs::PermissionsExt;
use std::process::{self, Command, Stdio};
use std::{env, error::Error, fs, io};

/// A Postgres server of our own, with its files in the folder home.
struct Server {
    home: String,
}

impl Server {
    fn tool(&self, name: &str, args: &[&str]) -> io::Result<()> {
        let program = env::var("SD_PG_BIN").unwrap_or("/usr/lib/postgresql/16/bin".into()) + "/" + name;
        let root = Command::new("id").arg("-u").output()?.stdout == b"0\n";
        let mut command = Command::new(if root { "runuser" } else { &program });
        if root {
            command.args(["-u", "postgres", "--", &program]);
        }
        command.args(["-D", &format!("{}/data", self.home)]).args(args);
        let status = command.current_dir("/tmp").stdout(Stdio::null()).status()?;
        if status.success() { Ok(()) } else { Err(io::Error::other(format!("{name} failed"))) }
    }
}

impl Drop for Server {
    fn drop(&mut self) {
        let _ = self.tool("pg_ctl", &["-m", "immediate", "stop"]); // an error means that it was not running
        let _ = fs::remove_dir_all(&self.home);
    }
}

/// peek only looks, get also moves the place of the slot
//@ peek leaves the bookmark where it is, get moves it.
fn changes(db: &mut Client, how: &str) -> Result<Vec<String>, postgres::Error> {
    let sql = format!("SELECT data FROM pg_logical_slot_{how}_changes('search', NULL, NULL, 'include-xids', '0')");
    let lines = db.query(&sql, &[])?.into_iter().map(|row| row.get::<_, String>(0).replace("table public.", ""));
    Ok(lines.filter(|line| line != "BEGIN" && line != "COMMIT").collect())
}

/// The megabytes of log that the slot holds back, and its state.
fn slot(db: &mut Client) -> Result<(String, String), postgres::Error> {
    //@ The distance between the end of the log and the oldest part that the slot still needs.
    let sql = "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)::bigint / 1000000, wal_status FROM pg_replication_slots";
    let row = db.query_one(sql, &[])?;
    let kept: Option<i64> = row.get(0);
    Ok((kept.map_or("None".into(), |megabytes| megabytes.to_string()), row.get(1)))
}

fn shop(link: &str) -> Result<(), postgres::Error> {
    let (mut db, mut other) = (Client::connect(link, NoTls)?, Client::connect(link, NoTls)?);
    db.batch_execute("CREATE TABLE product (id int PRIMARY KEY, name text, rupees int)")?;
    //@ From here on the server remembers where this reader is.
    db.batch_execute("SELECT pg_create_logical_replication_slot('search', 'test_decoding')")?;

    let mut tx = other.transaction()?;
    //@ The insert of tea is written into the log before the one of rice.
    tx.batch_execute("INSERT INTO product VALUES (1, 'tea', 40)")?; // begins first, commits last
    db.batch_execute("INSERT INTO product VALUES (2, 'rice', 90)")?;
    tx.commit()?;
    db.batch_execute("UPDATE product SET rupees = 42 WHERE id = 1")?;
    let mut tx = other.transaction()?;
    tx.batch_execute("INSERT INTO product VALUES (3, 'gold', 9999)")?;
    //@ Gold must never appear.
    tx.rollback()?; // never happened
    db.batch_execute("DELETE FROM product WHERE id = 2")?;
    println!("{}", changes(&mut db, "peek")?.join("\n"));

    println!("crash before the place was saved, so again: {} changes", changes(&mut db, "peek")?.len());
    println!("handled and saved: {} changes, then: {}", changes(&mut db, "get")?.len(), changes(&mut db, "get")?.len());

    println!("log kept for the reader: {} MB", slot(&mut db)?.0);
    for step in 0..3 {
        // the reader is away, the shop is busy
        db.execute(
            "INSERT INTO product SELECT n, repeat('x', 200), 1 FROM generate_series($1::int, $2::int) n",
            &[&(step * 100_000 + 10), &(step * 100_000 + 100_009)],
        )?;
        //@ At a checkpoint the server tidies up old log files.
        db.batch_execute("CHECKPOINT")?;
        let (kept, state) = slot(&mut db)?;
        println!("reader is away, kept: {kept} MB, state: {state}");
    }
    //@ Too late.
    changes(&mut db, "get")?; // the reader comes back
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let server = Server { home: format!("/tmp/pg-cdc-{}", process::id()) };
    fs::create_dir(&server.home)?;
    fs::set_permissions(&server.home, fs::Permissions::from_mode(0o777))?;
    let ports = env::var("SD_PG_PORTS").unwrap_or("5522".into());
    let port = ports.split(' ').next().unwrap_or("5522");
    server.tool("initdb", &["-U", "postgres", "-A", "trust"])?;
    //@ The limit of patience. Without it, the server keeps the log until the disk is full.
    let settings = format!("-p {port} -k /tmp -c wal_level=logical -c max_slot_wal_keep_size=64MB");
    server.tool("pg_ctl", &["-w", "-l", &format!("{}/log", server.home), "-o", &settings, "start"])?;
    if let Err(error) = shop(&format!("host=127.0.0.1 port={port} user=postgres")) {
        match error.as_db_error() {
            Some(said) => println!("Postgres says: {}\nDETAIL:  {}", said.message(), said.detail().unwrap_or_default()),
            None => return Err(error.into()),
        }
    }
    Ok(())
}
