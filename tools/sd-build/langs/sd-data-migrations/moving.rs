//@note The door is an RwLock that holds the port of the server that counts. Every sale reads it, and many may read at the same time. The move takes it for writing, which it gets only when the last sale has ended, and until it gives the lock back every new sale waits.
// Moving a table to another Postgres server while the shop goes on selling. Logical replication carries the changes.
use postgres::{Client, NoTls};
use std::error::Error;
use std::os::unix::fs::PermissionsExt;
use std::process::{self, Command, Stdio};
use std::sync::atomic::{AtomicBool, AtomicI64, Ordering::SeqCst};
use std::sync::{PoisonError, RwLock};
use std::time::{Duration, Instant};
use std::{env, fs, io, thread};

type Result<T, E = Box<dyn Error + Send + Sync>> = std::result::Result<T, E>;

//@ A fingerprint over all rows, in the order of the key.
const SUM: &str = "SELECT count(*) || ' rows, ' || left(md5(string_agg(id || ':' || rupees, ',' ORDER BY id)), 8) FROM sale";

/// Two servers of our own, with their files in the folder home. They are stopped when the value goes out of scope.
struct Servers {
    home: String,
}

impl Servers {
    fn tool(&self, name: &str, place: &str, args: &[&str]) -> io::Result<()> {
        let program = env::var("SD_PG_BIN").unwrap_or("/usr/lib/postgresql/16/bin".into()) + "/" + name;
        let root = Command::new("id").arg("-u").output()?.stdout == b"0\n";
        let mut command = Command::new(if root { "runuser" } else { &program });
        if root {
            command.args(["-u", "postgres", "--", &program]);
        }
        command.args(["-D", &format!("{}/{place}", self.home)]).args(args);
        let status = command.current_dir("/tmp").stdout(Stdio::null()).status()?;
        if status.success() { Ok(()) } else { Err(io::Error::other(format!("{name} failed"))) }
    }
}

impl Drop for Servers {
    fn drop(&mut self) {
        for place in ["old", "new"] {
            let _ = self.tool("pg_ctl", place, &["-m", "immediate", "stop"]); // an error means that it was not running
        }
        let _ = fs::remove_dir_all(&self.home);
    }
}

fn link(port: u16) -> String {
    format!("host=127.0.0.1 port={port} user=postgres")
}

fn one<T: for<'a> postgres::types::FromSql<'a>>(db: &mut Client, sql: &str) -> Result<T> {
    Ok(db.query_one(sql, &[])?.try_get(0)?)
}

struct Shop {
    door: RwLock<u16>, // the port of the server that counts now
    sold: AtomicI64,
    over: AtomicBool,
}

impl Shop {
    /// Sells all the time, and returns the longest time that a customer had to wait.
    fn sell(&self) -> Result<Duration> {
        let mut longest = Duration::ZERO;
        while !self.over.load(SeqCst) {
            let start = Instant::now();
            //@ Customers do not get an error during the switch. They wait a moment.
            let target = self.door.read().unwrap_or_else(PoisonError::into_inner); // shut only during the switch
            let mut db = Client::connect(&link(*target), NoTls)?;
            db.batch_execute("INSERT INTO sale (rupees) VALUES (50)")?;
            if self.sold.load(SeqCst) % 5 == 0 {
                db.batch_execute("UPDATE sale SET rupees = rupees + 1 WHERE id = 7")?;
            }
            drop(target);
            self.sold.fetch_add(1, SeqCst);
            longest = longest.max(start.elapsed());
        }
        Ok(longest)
    }

    fn move_to(&self, ports: [u16; 2], old: &mut Client, new: &mut Client) -> Result<i64> {
        //@ The old server is ready to tell others about this table.
        old.batch_execute("CREATE PUBLICATION move FOR TABLE sale")?;
        //@ The new server copies the rows and then follows the changes.
        new.batch_execute(&format!("CREATE SUBSCRIPTION move CONNECTION '{}' PUBLICATION move", link(ports[0])))?;
        //@ r stands for ready: the copy is finished and has caught up with the diary.
        while one::<String>(new, "SELECT srsubstate::text FROM pg_subscription_rel")? != "r" {
            thread::sleep(Duration::from_millis(50));
        }
        println!("first copy finished, the shop is selling: {}", self.sold.load(SeqCst) > 0);
        thread::sleep(Duration::from_secs(1));

        // 1. shut the door, the last sale has ended
        //@ From here on nobody may write to the old server.
        let mut target = self.door.write().unwrap_or_else(PoisonError::into_inner);
        let end: String = one(old, "SELECT pg_current_wal_lsn()::text")?;
        // 2. the rest arrives
        //@ We compare places in the log and do not trust a pause of some seconds.
        while !one::<bool>(old, &format!("SELECT confirmed_flush_lsn >= '{end}' FROM pg_replication_slots"))? {
            thread::sleep(Duration::from_millis(10));
        }
        // 3. compare
        //@ Equal number and equal fingerprint. If not, we open the door again at the old server.
        println!("old server: {}", one::<String>(old, SUM)?);
        println!("new server: {}", one::<String>(new, SUM)?);
        println!("next number on the new server: {}", one::<i64>(new, "SELECT last_value FROM sale_id_seq")?);
        if let Err(error) = new.batch_execute("INSERT INTO sale (rupees) VALUES (50)") {
            println!("a sale on the new server: {}", error.as_db_error().ok_or("no answer")?.message());
        }
        // 4. the counter, with some room
        //@ The counter that gives out new numbers was never copied.
        let gap = one(new, "SELECT setval('sale_id_seq', max(id) + 1000) FROM sale")?;
        new.batch_execute("DROP SUBSCRIPTION move")?;
        //@ One value in a setting. All customers go to the new server from now on.
        *target = ports[1]; // 5. the switch
        Ok(gap)
    }
}

fn main() -> Result<()> {
    let ports: Vec<u16> = env::var("SD_PG_PORTS").unwrap_or("5522 5523".into()).split(' ').flat_map(str::parse).collect();
    let ports = [ports[0], ports[1]];
    let servers = Servers { home: format!("/tmp/pg-move-{}", process::id()) };
    fs::create_dir(&servers.home)?;
    fs::set_permissions(&servers.home, fs::Permissions::from_mode(0o777))?;
    for (place, port) in ["old", "new"].into_iter().zip(ports) {
        servers.tool("initdb", place, &["-U", "postgres", "-A", "trust"])?;
        let (log, settings) = (format!("{}/{place}.log", servers.home), format!("-p {port} -k /tmp -c wal_level=logical"));
        servers.tool("pg_ctl", place, &["-w", "-l", &log, "-o", &settings, "start"])?;
    }
    let (mut old, mut new) = (Client::connect(&link(ports[0]), NoTls)?, Client::connect(&link(ports[1]), NoTls)?);
    for db in [&mut old, &mut new] {
        db.batch_execute("CREATE TABLE sale (id bigserial PRIMARY KEY, rupees int)")?;
    }
    old.batch_execute("INSERT INTO sale (rupees) SELECT 40 FROM generate_series(1, 200000)")?;

    let shop = Shop { door: RwLock::new(ports[0]), sold: AtomicI64::new(0), over: AtomicBool::new(false) };
    let (gap, longest) = thread::scope(|threads| {
        let seller = threads.spawn(|| shop.sell());
        let gap = shop.move_to(ports, &mut old, &mut new);
        thread::sleep(Duration::from_millis(300));
        shop.over.store(true, SeqCst);
        (gap, seller.join().expect("the seller panicked"))
    });
    let (gap, longest) = (gap?, longest?.as_secs_f64());
    println!("the new server sells: {}", one::<bool>(&mut new, &format!("SELECT count(*) > 0 FROM sale WHERE id > {gap}"))?);
    let all = one::<i64>(&mut new, "SELECT count(*) FROM sale")? == 200_000 + shop.sold.load(SeqCst);
    println!("every sale is somewhere: {all}, longest wait {longest:.1} s");
    Ok(())
}
