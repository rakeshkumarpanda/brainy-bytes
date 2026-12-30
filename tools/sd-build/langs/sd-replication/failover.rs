//@note The first part, up to the function wait_for, is the helper of the first program of this chapter. The standard library of Rust has no regular expressions, so the words after "timeline" are found by splitting the text.
// A failover that loses orders, two primaries at the same time, and the repair with pg_rewind.
use postgres::types::{FromSqlOwned, PgLsn, ToSql};
use postgres::{Client, Config, NoTls};
use std::collections::{BTreeMap, HashMap};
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

    fn promote(&self, name: &str) -> Res<()> {
        self.run("pg_ctl", &["-D", &self.dir(name), "-w", "promote"])?;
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

type Orders = BTreeMap<i32, String>;

/// The orders of one server, from the number to the thing.
fn orders(db: &mut Client) -> Res<Orders> {
    let rows = db.query("SELECT id, what FROM orders", &[])?;
    Ok(rows.iter().map(|row| (row.get(0), row.get(1))).collect())
}

fn text(orders: &Orders) -> String {
    orders.iter().map(|(id, what)| format!("{id}:{what}")).collect::<Vec<_>>().join(" ")
}

fn standby(db: &mut Client) -> Res<bool> {
    //@ The question that a driver or a proxy asks: false means that I accept writes.
    one(db, "SELECT pg_is_in_recovery()", &[])
}

fn main() -> Res<()> {
    let c = Cluster::new(&["east", "west"])?;
    //@ Keep enough old log, so that the repair can find the place where the two went apart.
    c.primary("east", &["wal_keep_size = '256MB'"])?;
    c.standby("west", "east")?;
    let (mut east, mut west) = (c.connect("east")?, c.connect("west")?);
    east.batch_execute("CREATE TABLE orders (id int PRIMARY KEY, what text)")?;
    east.batch_execute("INSERT INTO orders VALUES (1, 'tea'), (2, 'rice'), (3, 'salt')")?;
    wait_for(&mut west, one(&mut east, "SELECT pg_current_wal_lsn()", &[])?)?;

    // the line between the two is cut. West stops receiving, and both keep running.
    //@ The standby no longer knows where to listen. For it, the line is cut.
    west.batch_execute("ALTER SYSTEM SET primary_conninfo = ''")?;
    west.batch_execute("SELECT pg_reload_conf()")?;
    while one::<i64>(&mut west, "SELECT count(*) FROM pg_stat_wal_receiver", &[])? > 0 {
        thread::sleep(Duration::from_millis(10));
    }
    east.batch_execute("INSERT INTO orders VALUES (4, 'lamp')")?;
    east.batch_execute("INSERT INTO orders VALUES (5, 'pen')")?;
    println!("east has confirmed:    {}", text(&orders(&mut east)?));

    //@ The standby stops following and begins a history of its own, a new timeline.
    c.promote("west")?; // the watchman cannot reach east, so west takes over
    west.batch_execute("INSERT INTO orders VALUES (4, 'soap')")?;
    west.batch_execute("INSERT INTO orders VALUES (5, 'milk')")?;
    east.batch_execute("INSERT INTO orders VALUES (6, 'cup')")?; // some customers still reach east
    let (a, b) = (orders(&mut east)?, orders(&mut west)?);
    println!("two primaries:   east  {}", text(&a));
    println!("                 west  {}", text(&b));
    println!("still a standby? east  {}  west {}", standby(&mut east)?, standby(&mut west)?);

    let different: Vec<_> = a.iter().filter(|(id, what)| b.get(id).is_some_and(|other| other != *what)).map(|(id, _)| id).collect();
    let only_east: Vec<_> = a.keys().filter(|id| !b.contains_key(id)).collect();
    println!("one number, two orders: {different:?}  only in east: {only_east:?}");

    // the repair: east has to follow west. The orders that only east knows were saved in a above.
    c.stop("east", "fast")?;
    let source = format!("host=127.0.0.1 port={} user=postgres dbname=postgres", c.port["west"]);
    //@ Sets the pages of East back to the state of West. The changes that only East had are gone.
    let said = c.run("pg_rewind", &["-D", &c.dir("east"), "-R", "--source-server", &source])?;
    let timeline = said.split("timeline ").nth(1).and_then(|rest| rest.split_whitespace().next()).unwrap_or("?");
    let last = said.trim().rsplit(": ").next().unwrap_or("");
    println!("pg_rewind:             they diverged on timeline {timeline} / {last}");
    c.start("east", &[])?;
    let mut east = c.connect("east")?;
    wait_for(&mut east, one(&mut west, "SELECT pg_current_wal_lsn()", &[])?)?;
    println!("after it:        east  {}", text(&orders(&mut east)?));
    println!("still a standby? east  {}", standby(&mut east)?);
    Ok(())
}
