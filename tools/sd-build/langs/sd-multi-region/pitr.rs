//@note The programs of Postgres are started with std::process::Command. The method drop stops the servers and removes the files at the end, also after an error.
// A wrong DELETE, an obedient replica, and a journey back in time. Three real Postgres 16 servers.
use postgres::{Client, NoTls};
use std::io::{self, Write};
use std::os::unix::fs::PermissionsExt;
use std::path::Path;
use std::process::{self, Command};
use std::{env, error::Error, fs, thread, time::Duration};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

/// Our servers, with their files in the folder home.
struct Family {
    home: String,
}

impl Family {
    fn tool(&self, name: &str, args: &[&str]) -> io::Result<()> {
        let program = env::var("SD_PG_BIN").unwrap_or("/usr/lib/postgresql/16/bin".into()) + "/" + name;
        let root = Command::new("id").arg("-u").output()?.stdout == b"0\n";
        let mut command = Command::new(if root { "runuser" } else { &program });
        if root {
            command.args(["-u", "postgres", "--", &program]);
        }
        let log = fs::File::create(format!("{}/said.txt", self.home))?;
        let status = command.args(args).current_dir("/tmp").stdout(log.try_clone()?).stderr(log).status()?;
        if status.success() { Ok(()) } else { Err(io::Error::other(format!("{name} failed"))) }
    }

    fn start(&self, name: &str, port: &str, settings: &[String]) -> Result<Client> {
        let folder = format!("{}/{name}", self.home);
        let mut file = fs::OpenOptions::new().append(true).open(format!("{folder}/postgresql.auto.conf"))?;
        writeln!(file, "port = {port}\nlisten_addresses = '127.0.0.1'\nunix_socket_directories = '/tmp'")?;
        writeln!(file, "{}", settings.join("\n"))?;
        self.tool("pg_ctl", &["-D", &folder, "-w", "-l", &format!("{folder}.log"), "start"])?;
        Ok(Client::connect(&format!("host=127.0.0.1 port={port} user=postgres"), NoTls)?)
    }
}

impl Drop for Family {
    fn drop(&mut self) {
        for name in ["shop", "replica", "nightly"] {
            let folder = format!("{}/{name}", self.home);
            let _ = self.tool("pg_ctl", &["-D", &folder, "-m", "immediate", "stop"]); // an error means that it was not running
        }
        let _ = fs::remove_dir_all(&self.home);
    }
}

fn orders(db: &mut Client) -> Result<i64> {
    Ok(db.query_one("SELECT count(*) FROM orders", &[])?.get(0))
}

fn add(db: &mut Client, n: i32) -> Result<u64> {
    Ok(db.execute("INSERT INTO orders (item) SELECT 'tea' FROM generate_series(1, $1::int)", &[&n])?)
}

fn main() -> Result<()> {
    let ports = env::var("SD_PG_PORTS").unwrap_or("5522 5523 5524".into());
    let ports: Vec<&str> = ports.split(' ').collect();
    let family = Family { home: format!("/tmp/pitr-{}", process::id()) };
    let home = &family.home;
    let archive = format!("{home}/archive");
    for folder in [home, &archive] {
        fs::create_dir(folder)?;
        fs::set_permissions(folder, fs::Permissions::from_mode(0o777))?;
    }
    let link = format!("host=127.0.0.1 port={} user=postgres", ports[0]);

    family.tool("initdb", &["-D", &format!("{home}/shop"), "-U", "postgres", "-A", "trust"])?;
    let settings = [
        "archive_mode = on".to_string(),
        //@ Every finished file of the log is copied into the archive. The command refuses to overwrite a file, as the Postgres manual advises.
        format!("archive_command = 'test ! -f {archive}/%f && cp %p {archive}/%f'"),
    ];
    let mut shop = family.start("shop", ports[0], &settings)?;
    shop.batch_execute("CREATE TABLE orders (id serial PRIMARY KEY, item text)")?;
    add(&mut shop, 1000)?;
    //@ The base backup, a copy of all files of the running server.
    family.tool("pg_basebackup", &["-D", &format!("{home}/nightly"), "-c", "fast", "-d", &link])?;
    println!("night:     base backup taken with {} orders", orders(&mut shop)?);
    //@ The option -R makes the copy a replica that follows the shop.
    family.tool("pg_basebackup", &["-D", &format!("{home}/replica"), "-R", "-c", "fast", "-d", &link])?;
    let mut replica = family.start("replica", ports[1], &["archive_mode = off".to_string()])?;

    add(&mut shop, 250)?;
    // we note the time, as a log of the app would
    //@ A moment at which all was well. In real life you find it in the log of the app.
    let good: String = shop.query_one("SELECT clock_timestamp()::text", &[])?.get(0);
    thread::sleep(Duration::from_millis(200));
    println!("day:       the shop has {} orders", orders(&mut shop)?);
    //@ The mistake. It is a perfectly valid command.
    shop.batch_execute("DELETE FROM orders")?; // somebody forgot the WHERE
    thread::sleep(Duration::from_millis(500));
    println!("accident:  the shop has {} orders, the replica has {}", orders(&mut shop)?, orders(&mut replica)?);

    //@ The current piece of the log is closed early, so that the archive has it.
    let wal: String = shop.query_one("SELECT pg_walfile_name(pg_switch_wal())", &[])?.get(0);
    while !Path::new(&archive).join(&wal).exists() {
        thread::sleep(Duration::from_millis(100));
    }
    //@ With this empty file in its folder a server begins with recovery.
    fs::write(format!("{home}/nightly/recovery.signal"), "")?; // this empty file means: recover first
    let settings = [
        "archive_mode = off".to_string(),
        //@ How to fetch a piece of the log, at which time to stop, and to open for writing afterwards.
        format!("restore_command = 'cp {archive}/%f %p'"),
        format!("recovery_target_time = '{good}'"),
        "recovery_target_action = 'promote'".to_string(),
    ];
    let mut back = family.start("nightly", ports[2], &settings)?;
    while back.query_one("SELECT pg_is_in_recovery()", &[])?.get(0) {
        thread::sleep(Duration::from_millis(100));
    }
    println!("restored:  the new server has {} orders", orders(&mut back)?);
    add(&mut back, 1)?;
    println!("and it takes new orders again: {}", orders(&mut back)?);
    Ok(())
}
