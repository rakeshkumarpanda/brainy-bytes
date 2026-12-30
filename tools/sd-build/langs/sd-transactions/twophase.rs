//@note The crate postgres reaches the two databases, and the tools of Postgres are started with Command. A bank stops its server and removes its files in drop, which Rust calls at the end, also after an error.
// A transfer between two real Postgres servers, and a coordinator that dies at the worst moment.
use postgres::error::SqlState;
use postgres::{Client, Config, NoTls};
use std::io::Write;
use std::os::unix::fs::PermissionsExt;
use std::process::{self, Command, Stdio};
use std::{env, error::Error, fs};

type Res<T> = Result<T, Box<dyn Error>>;

struct Bank {
    dir: String,
    port: u16,
    root: bool,
}

impl Bank {
    fn open(home: &str, name: &str, port: &str) -> Res<Bank> {
        let root = Command::new("id").arg("-u").output()?.stdout == b"0\n";
        let bank = Bank { dir: format!("{home}/{name}"), port: port.parse()?, root };
        bank.tool("initdb", &["-U", "postgres", "-A", "trust"])?;
        let mut settings = fs::OpenOptions::new().append(true).open(format!("{}/postgresql.auto.conf", bank.dir))?;
        writeln!(settings, "port = {port}\nunix_socket_directories = '/tmp'")?;
        //@ The normal value is 0, which means that this feature is off.
        writeln!(settings, "max_prepared_transactions = 10")?;
        bank.tool("pg_ctl", &["-w", "-l", &format!("{}.log", bank.dir), "start"])?;
        bank.run(&["CREATE TABLE account (money int CHECK (money >= 0))", "INSERT INTO account VALUES (100)"])?;
        Ok(bank)
    }

    fn tool(&self, name: &str, args: &[&str]) -> Res<()> {
        let program = format!("{}/{name}", env::var("SD_PG_BIN").unwrap_or("/usr/lib/postgresql/16/bin".into()));
        let mut command = Command::new(if self.root { "runuser" } else { &program });
        if self.root {
            command.args(["-u", "postgres", "--", &program]); // Postgres refuses to run as root
        }
        command.args(["-D", &self.dir]).args(args).current_dir("/tmp");
        let status = command.stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null()).status()?;
        if status.success() { Ok(()) } else { Err(format!("{name} failed, {status}").into()) }
    }

    fn connect(&self) -> Result<Client, postgres::Error> {
        Config::new().host("127.0.0.1").port(self.port).user("postgres").dbname("postgres").connect(NoTls)
    }

    /// Sends the commands over one connection and stops at the first error.
    fn run(&self, commands: &[&str]) -> Result<(), postgres::Error> {
        let mut c = self.connect()?;
        commands.iter().try_for_each(|sql| c.batch_execute(sql))
    }

    fn money(&self) -> Res<i32> {
        Ok(self.connect()?.query_one("SELECT money FROM account", &[])?.get(0))
    }

    fn prepared(&self) -> Res<Vec<String>> {
        //@ All transactions that have said yes and wait for the decision.
        let rows = self.connect()?.query("SELECT gid FROM pg_prepared_xacts", &[])?;
        Ok(rows.iter().map(|r| r.get(0)).collect())
    }

    /// Phase 1. Do the work and promise. After this, the bank can no longer say no.
    fn vote(&self, change: i32, name: &str) -> Result<(), postgres::Error> {
        let work = format!("UPDATE account SET money = money + {change}");
        //@ The last command is the yes. It is on the disk now, and the session is free.
        self.run(&["BEGIN", &work, &format!("PREPARE TRANSACTION '{name}'")])
    }
}

impl Drop for Bank {
    fn drop(&mut self) {
        let _ = self.tool("pg_ctl", &["-m", "immediate", "stop"]);
        let _ = fs::remove_dir_all(&self.dir);
        let _ = fs::remove_file(format!("{}.log", self.dir));
    }
}

fn show(text: &str, delhi: &Bank, london: &Bank) -> Res<()> {
    let (d, l) = (delhi.money()?, london.money()?);
    println!("{text}");
    println!(
        "   money {{delhi: {d}, london: {l}}}, sum {}, prepared {{delhi: {:?}, london: {:?}}}",
        d + l,
        delhi.prepared()?,
        london.prepared()?
    );
    Ok(())
}

fn play(home: &str) -> Res<()> {
    let ports = env::var("SD_PG_PORTS").unwrap_or("5522 5523".into());
    let mut ports = ports.split(' ');
    let delhi = &Bank::open(home, "delhi", ports.next().unwrap_or_default())?;
    let london = &Bank::open(home, "london", ports.next().unwrap_or_default())?;
    show("at the beginning", delhi, london)?;

    delhi.vote(-30, "t1")?;
    london.vote(30, "t1")?;
    show("both have promised, nothing is visible yet", delhi, london)?;
    for bank in [delhi, london] {
        bank.run(&["COMMIT PREPARED 't1'"])?;
    }
    show("both have carried it out", delhi, london)?;

    london.vote(500, "t2")?;
    match delhi.vote(-500, "t2") {
        Err(e) if e.code() == Some(&SqlState::CHECK_VIOLATION) => {
            println!("Delhi votes no, there is not enough money");
            london.run(&["ROLLBACK PREPARED 't2'"])?;
        }
        other => other?,
    }
    show("so London takes it back", delhi, london)?;

    let mut decided = vec![]; // the log of the coordinator, on a disk in real life
    delhi.vote(-20, "t3")?;
    london.vote(20, "t3")?;
    //@ The one line that counts. Whatever is not in the log was never decided.
    decided.push("t3".to_string()); // the moment of the decision
    delhi.run(&["COMMIT PREPARED 't3'"])?;
    show("the coordinator dies after telling only Delhi", delhi, london)?;

    //@ Do not wait for the lock for ever, only for 300 ms.
    match london.run(&["SET lock_timeout = 300", "UPDATE account SET money = money + 1"]) {
        Err(e) if e.code() == Some(&SqlState::LOCK_NOT_AVAILABLE) => {
            println!("another customer in London: {}", e.as_db_error().map_or("", |d| d.message()));
        }
        other => other?,
    }
    london.tool("pg_ctl", &["-w", "-m", "immediate", "-l", &format!("{}.log", london.dir), "restart"])?;
    show("London crashes and starts again, and its promise is still there", delhi, london)?;

    for bank in [delhi, london] {
        // a new coordinator reads the log
        for name in bank.prepared()? {
            //@ Found in the log: commit. Not found: take it back.
            let end = if decided.contains(&name) { "COMMIT" } else { "ROLLBACK" };
            bank.run(&[&format!("{end} PREPARED '{name}'")])?;
        }
    }
    show("a new coordinator reads the log and finishes", delhi, london)
}

fn main() -> Res<()> {
    let home = format!("/tmp/pg-two-{}", process::id());
    fs::create_dir(&home)?;
    fs::set_permissions(&home, fs::Permissions::from_mode(0o777))?;
    let result = play(&home);
    let _ = fs::remove_dir_all(&home);
    result
}
