// 3.5 Replication
// Program "multi" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// Two servers that both accept writes, each one a subscriber of the other. The line between them is cut for a while.
use postgres::types::{FromSqlOwned, ToSql};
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

/// The text of a note, and "none" if there is no such note.
fn words(db: &mut Client, n: i32) -> Res<String> {
    let row = db.query_opt("SELECT words FROM note WHERE id = $1", &[&n])?;
    Ok(row.map_or("none".into(), |row| row.get(0)))
}

fn until(mut test: impl FnMut() -> Res<bool>) -> Res<()> {
    for _ in 0..400 {
        if test()? {
            break;
        }
        thread::sleep(Duration::from_millis(50));
    }
    Ok(())
}

fn line(delhi: &mut Client, london: &mut Client, state: &str) -> Res<()> {
    delhi.batch_execute(&format!("ALTER SUBSCRIPTION from_london {state}"))?;
    london.batch_execute(&format!("ALTER SUBSCRIPTION from_delhi {state}"))?;
    let want: i64 = if state == "DISABLE" { 0 } else { 1 };
    for db in [delhi, london] {
        until(|| Ok(one::<i64>(db, "SELECT count(*) FROM pg_stat_subscription WHERE pid IS NOT NULL", &[])? == want))?;
    }
    Ok(())
}

fn failed(london: &mut Client) -> Res<bool> {
    one(london, "SELECT apply_error_count > 0 FROM pg_stat_subscription_stats", &[])
}

fn main() -> Res<()> {
    let c = Cluster::new(&["delhi", "london"])?;
    for name in ["delhi", "london"] {
        c.primary(name, &["wal_level = logical"])?;
    }
    let (mut delhi, mut london) = (c.connect("delhi")?, c.connect("london")?);
    for db in [&mut delhi, &mut london] {
        db.batch_execute("CREATE TABLE note (id int PRIMARY KEY, words text)")?;
        db.batch_execute("INSERT INTO note VALUES (1, 'draft')")?;
        db.batch_execute("CREATE PUBLICATION changes FOR TABLE note")?;
    }
    for (db, other) in [(&mut delhi, "london"), (&mut london, "delhi")] {
        db.batch_execute(&format!(
            "CREATE SUBSCRIPTION from_{other} CONNECTION 'host=127.0.0.1 port={} user=postgres dbname=postgres'
             PUBLICATION changes WITH (copy_data = false, origin = none)",
            c.port[other]
        ))?;
    }

    delhi.batch_execute("INSERT INTO note VALUES (2, 'from Delhi')")?;
    london.batch_execute("INSERT INTO note VALUES (3, 'from London')")?;
    until(|| Ok(words(&mut london, 2)? != "none" && words(&mut delhi, 3)? != "none"))?;
    println!("both write, no quarrel:  Delhi has {} / London has {}", words(&mut delhi, 3)?, words(&mut london, 2)?);

    line(&mut delhi, &mut london, "DISABLE")?;
    delhi.batch_execute("UPDATE note SET words = 'Delhi version' WHERE id = 1")?;
    london.batch_execute("UPDATE note SET words = 'London version' WHERE id = 1")?;
    line(&mut delhi, &mut london, "ENABLE")?;
    until(|| Ok(words(&mut delhi, 1)? == "London version" && words(&mut london, 1)? == "Delhi version"))?;
    thread::sleep(Duration::from_secs(1));
    println!("the same note, changed on both sides while the line was cut");
    println!("   Delhi now says:  {}", words(&mut delhi, 1)?);
    println!("   London now says: {}", words(&mut london, 1)?);

    line(&mut delhi, &mut london, "DISABLE")?;
    delhi.batch_execute("INSERT INTO note VALUES (4, 'four from Delhi')")?;
    london.batch_execute("INSERT INTO note VALUES (4, 'four from London')")?;
    delhi.batch_execute("INSERT INTO note VALUES (5, 'five from Delhi')")?;
    delhi.batch_execute("ALTER SUBSCRIPTION from_london ENABLE")?;
    london.batch_execute("ALTER SUBSCRIPTION from_delhi ENABLE")?;
    until(|| failed(&mut london))?;
    println!("the same new number on both sides");
    println!("   errors counted in London: {}", failed(&mut london)?);
    println!("   note 5 arrived in London: {}", words(&mut london, 5)?);
    Ok(())
}
