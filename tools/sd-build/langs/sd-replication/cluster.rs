//@note The other programs of this chapter carry the same helper with them, so that each file runs on its own. The database is reached with the crate postgres and the tools of Postgres are started with Command. The servers are stopped in drop, which Rust calls when the cluster goes out of scope, also after an error.
// Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys.
use postgres::types::{FromSqlOwned, PgLsn, ToSql};
use postgres::{Client, Config, NoTls};
use std::collections::HashMap;
use std::io::Write;
use std::os::unix::fs::PermissionsExt;
use std::process::{self, Command, Stdio};
use std::time::Duration;
use std::{env, error::Error, fs, thread};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;

/// Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys.
struct Cluster {
    home: String,
    root: bool,
    port: HashMap<&'static str, String>,
}

impl Cluster {
    fn new(names: &[&'static str]) -> Res<Cluster> {
        let home = format!("/tmp/pg-family-{}", process::id());
        fs::create_dir(&home)?;
        fs::set_permissions(&home, fs::Permissions::from_mode(0o777))?;
        let ports = env::var("SD_PG_PORTS").unwrap_or("5522 5523 5524".into());
        let port = names.iter().copied().zip(ports.split(' ').map(String::from)).collect();
        let root = Command::new("id").arg("-u").output()?.stdout == b"0\n";
        Ok(Cluster { home, root, port })
    }

    fn run(&self, tool: &str, args: &[&str]) -> Res<String> {
        let bin = env::var("SD_PG_BIN").unwrap_or("/usr/lib/postgresql/16/bin".into());
        let program = format!("{bin}/{tool}");
        let mut command = Command::new(if self.root { "runuser" } else { &program });
        //@ Postgres refuses to run as root. If you are root, its commands are handed to the user postgres.
        if self.root {
            command.args(["-u", "postgres", "--", &program]);
        }
        let out = command.args(args).current_dir("/tmp").stdin(Stdio::null()).output()?;
        let said = String::from_utf8([out.stdout, out.stderr].concat())?;
        if out.status.success() { Ok(said) } else { Err(said.into()) }
    }

    fn dir(&self, name: &str) -> String {
        format!("{}/{name}", self.home)
    }

    fn start(&self, name: &str, settings: &[&str]) -> Res<()> {
        let dir = self.dir(name);
        let mut file = fs::OpenOptions::new().append(true).open(format!("{dir}/postgresql.auto.conf"))?;
        writeln!(file, "port = {}\n{}", self.port[name], settings.join("\n"))?;
        self.run("pg_ctl", &["-D", &dir, "-w", "-l", &format!("{dir}.log"), "start"])?;
        Ok(())
    }

    fn primary(&self, name: &str, settings: &[&str]) -> Res<()> {
        self.run("initdb", &["-D", &self.dir(name), "-U", "postgres", "-A", "trust"])?;
        //@ The last one, wal_log_hints, is needed later, for the repair with pg_rewind.
        let usual = ["listen_addresses = '127.0.0.1'", "unix_socket_directories = '/tmp'", "wal_log_hints = on"];
        self.start(name, &[&usual, settings].concat())
    }

    fn standby(&self, name: &str, source: &str) -> Res<()> {
        // copies all files of the running primary, and -R writes down where to stream from
        let from = format!("host=127.0.0.1 port={} user=postgres application_name={name}", self.port[source]);
        //@ The copy is taken while the primary goes on working.
        self.run("pg_basebackup", &["-D", &self.dir(name), "-R", "-X", "stream", "-c", "fast", "-d", &from])?;
        self.start(name, &[])
    }

    fn stop(&self, name: &str, how: &str) -> Res<()> {
        self.run("pg_ctl", &["-D", &self.dir(name), "-m", how, "stop"])?;
        Ok(())
    }

    fn connect(&self, name: &str) -> Res<Client> {
        let mut config = Config::new();
        config.host("127.0.0.1").port(self.port[name].parse()?).user("postgres").dbname("postgres");
        Ok(config.connect(NoTls)?)
    }
}

/// Runs when the cluster goes out of scope, also after an error.
impl Drop for Cluster {
    fn drop(&mut self) {
        for name in self.port.keys() {
            let _ = self.stop(name, "immediate"); // an error means that it was not running
        }
        let _ = fs::remove_dir_all(&self.home);
    }
}

/// The first value of the first row.
fn one<T: FromSqlOwned>(db: &mut Client, sql: &str, args: &[&(dyn ToSql + Sync)]) -> Res<T> {
    Ok(db.query_one(sql, args)?.try_get(0)?)
}

/// Waits until a standby has carried out the log up to this place.
fn wait_for(db: &mut Client, lsn: PgLsn) -> Res<()> {
    while !one::<bool>(db, "SELECT pg_last_wal_replay_lsn() >= $1", &[&lsn])? {
        thread::sleep(Duration::from_millis(10));
    }
    Ok(())
}

fn stock(db: &mut Client) -> Res<Vec<(String, i32)>> {
    let rows = db.query("SELECT item, pieces FROM stock ORDER BY item", &[])?;
    Ok(rows.iter().map(|row| (row.get(0), row.get(1))).collect())
}

fn main() -> Res<()> {
    let c = Cluster::new(&["delhi", "mumbai"])?;
    c.primary("delhi", &[])?;
    let mut delhi = c.connect("delhi")?;
    delhi.batch_execute("CREATE TABLE stock (item text PRIMARY KEY, pieces int)")?;
    delhi.batch_execute("INSERT INTO stock VALUES ('rice', 40)")?;
    //@ From here on, two servers run on your computer.
    c.standby("mumbai", "delhi")?;
    let mut mumbai = c.connect("mumbai")?;
    println!("in Mumbai: {:?}  came with the copy", stock(&mut mumbai)?);

    delhi.batch_execute("INSERT INTO stock VALUES ('salt', 15)")?;
    delhi.batch_execute("UPDATE stock SET pieces = 39 WHERE item = 'rice'")?;
    let lsn: PgLsn = one(&mut delhi, "SELECT pg_current_wal_lsn()", &[])?;
    wait_for(&mut mumbai, lsn)?;
    println!("in Mumbai: {:?}  came with the log", stock(&mut mumbai)?);

    let same = one::<PgLsn>(&mut mumbai, "SELECT pg_last_wal_replay_lsn()", &[])? == lsn;
    println!("both have reached the same place in the log: {same}");
    if let Err(e) = mumbai.batch_execute("UPDATE stock SET pieces = 38 WHERE item = 'rice'") {
        println!("a write in Mumbai: {}", e.as_db_error().map_or(e.to_string(), |refusal| refusal.message().into()));
    }
    //@ A view on the primary with one line for each copy.
    let row = delhi.query_one("SELECT application_name, state, sync_state FROM pg_stat_replication", &[])?;
    let (name, state, sync): (String, String, String) = (row.get(0), row.get(1), row.get(2));
    println!("Delhi knows its copies: {name}, {state}, {sync}");
    Ok(())
}
