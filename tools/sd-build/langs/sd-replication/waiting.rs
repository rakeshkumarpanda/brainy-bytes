//@note The first part, up to the function wait_for, is the helper of the first program of this chapter. A second thread with a connection of its own looks after the hanging order. The standard library of Rust cannot send signals, so the command kill does it. The warning of the server arrives in notice_callback.
// What a commit waits for. A standby that is slow at carrying out, and one that has stopped answering.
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
        config.notice_callback(|notice| println!("   warning: {}", notice.detail().unwrap_or("")));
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

struct Shop {
    db: Client,
    watcher: Client,
    standby: Client,
}

impl Shop {
    fn order(&mut self, n: i32, level: &str) -> Res<()> {
        self.db.batch_execute(&format!("SET synchronous_commit = '{level}'"))?;
        self.db.execute("INSERT INTO orders VALUES ($1)", &[&n])?;
        let here: PgLsn = one(&mut self.watcher, "SELECT pg_current_wal_flush_lsn()", &[])?;
        //@ How far the standby has written the log to its disk.
        let has_log: bool = one(&mut self.standby, "SELECT pg_last_wal_receive_lsn() >= $1", &[&here])?;
        let visible: bool = one(&mut self.standby, "SELECT count(*) = 1 FROM orders WHERE id = $1", &[&n])?;
        println!("   order {n}, {level:12} confirmed. In the log of the standby: {has_log}, visible there: {visible}");
        Ok(())
    }
}

fn signal(name: &str, pid: i32) -> Res<()> {
    Command::new("kill").args([format!("-{name}"), pid.to_string()]).status()?;
    Ok(())
}

fn main() -> Res<()> {
    let c = Cluster::new(&["primary", "standby"])?;
    c.primary("primary", &[])?;
    c.standby("standby", "primary")?;
    let mut shop = Shop { db: c.connect("primary")?, watcher: c.connect("primary")?, standby: c.connect("standby")? };
    shop.db.batch_execute("CREATE TABLE orders (id int PRIMARY KEY)")?;
    //@ Without this name, no commit ever waits for a standby.
    shop.db.batch_execute("ALTER SYSTEM SET synchronous_standby_names = 'standby'")?; // from now on, commits wait for it
    shop.db.batch_execute("SELECT pg_reload_conf()")?;
    while one::<String>(&mut shop.watcher, "SELECT sync_state FROM pg_stat_replication", &[])? != "sync" {
        thread::sleep(Duration::from_millis(50));
    }

    println!("the standby receives, but is held back in carrying out");
    let here = one(&mut shop.db, "SELECT pg_current_wal_lsn()", &[])?;
    wait_for(&mut shop.standby, here)?;
    //@ Receiving goes on, carrying out stops.
    shop.standby.batch_execute("SELECT pg_wal_replay_pause()")?;
    shop.order(1, "on")?;
    shop.standby.batch_execute("SELECT pg_wal_replay_resume()")?;
    println!("the standby is healthy again");
    shop.order(2, "remote_apply")?;

    println!("the standby is frozen, and the connection still looks open");
    let receiver: i32 = one(&mut shop.standby, "SELECT pid FROM pg_stat_wal_receiver", &[])?;
    //@ Freezes the process. It neither answers nor closes the connection.
    signal("STOP", receiver)?;
    shop.order(3, "local")?;

    let session: i32 = one(&mut shop.db, "SELECT pg_backend_pid()", &[])?;
    let mut admin = c.connect("primary")?;
    let patience = thread::spawn(move || -> Res<()> {
        thread::sleep(Duration::from_secs(2));
        let what: String = one(&mut admin, "SELECT wait_event FROM pg_stat_activity WHERE pid = $1", &[&session])?;
        println!("   order 4 is still waiting after 2 seconds, for {what}");
        //@ What an administrator does when a session hangs.
        admin.execute("SELECT pg_cancel_backend($1)", &[&session])?;
        Ok(())
    });
    shop.order(4, "on")?;
    patience.join().map_err(|_| "the second thread has failed")??;
    signal("CONT", receiver)
}
