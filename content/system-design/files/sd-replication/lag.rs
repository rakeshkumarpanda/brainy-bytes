// 3.5 Replication
// Program "lag" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// One primary and two standbys. One of them is held back, as if it were busy. We look at what a reader sees.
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
        let usual = ["listen_addresses = '127.0.0.1'", "unix_socket_directories = '/tmp'", "wal_log_hints = on"];
        self.start(name, &[&usual, settings].concat())
    }

    fn standby(&self, name: &str, source: &str) -> Res<()> {
        // copies all files of the running primary, and -R writes down where to stream from
        let from = format!("host=127.0.0.1 port={} user=postgres application_name={name}", self.port[source]);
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

fn page(server: &mut Client) -> Res<Vec<String>> {
    let rows = server.query("SELECT words FROM comments ORDER BY id", &[])?;
    Ok(rows.iter().map(|row| row.get(0)).collect())
}

/// Take the first copy that has reached this place in the log, else ask the primary.
fn read_after(lsn: PgLsn, copies: &mut [(&'static str, &mut Client)], primary: &mut Client) -> Res<(&'static str, Vec<String>)> {
    for (name, server) in copies {
        if one(server, "SELECT pg_last_wal_replay_lsn() >= $1", &[&lsn])? {
            return Ok((name, page(server)?));
        }
    }
    Ok(("primary", page(primary)?))
}

fn main() -> Res<()> {
    let c = Cluster::new(&["primary", "near", "far"])?;
    c.primary("primary", &[])?;
    c.standby("near", "primary")?;
    c.standby("far", "primary")?;
    let (mut primary, mut near, mut far) = (c.connect("primary")?, c.connect("near")?, c.connect("far")?);
    primary.batch_execute("CREATE TABLE comments (id int PRIMARY KEY, name text, words text)")?;
    let start = one(&mut primary, "SELECT pg_current_wal_lsn()", &[])?;
    wait_for(&mut near, start)?;
    wait_for(&mut far, start)?;
    far.batch_execute("SELECT pg_wal_replay_pause()")?; // still receives the log, does not carry it out

    primary.batch_execute("INSERT INTO comments VALUES (1, 'Asha', 'Who has the key?')")?;
    let mine: PgLsn = one(&mut primary, "SELECT pg_current_wal_lsn()", &[])?;
    wait_for(&mut near, mine)?;
    println!("1. Asha writes, then reloads on far:  {:?}", page(&mut far)?);
    println!("2. Bilal opens the page on near:      {:?}", page(&mut near)?);
    println!("   Bilal reloads, now from far:       {:?}", page(&mut far)?);

    let there: PgLsn = one(&mut far, "SELECT pg_last_wal_replay_lsn()", &[])?;
    let behind: i64 = one(&mut primary, "SELECT pg_wal_lsn_diff($1, $2)::bigint", &[&mine, &there])?;
    println!("3. far is behind by some bytes:       {}", behind > 0);

    println!("4. with a marker, only far to choose: {:?}", read_after(mine, &mut [("far", &mut far)], &mut primary)?);
    let both = &mut [("far", &mut far), ("near", &mut near)];
    println!("   with a marker, both to choose:     {:?}", read_after(mine, both, &mut primary)?);
    far.batch_execute("SELECT pg_wal_replay_resume()")?;
    wait_for(&mut far, mine)?;
    println!("5. far has caught up:                 {:?}", read_after(mine, &mut [("far", &mut far)], &mut primary)?);
    Ok(())
}
