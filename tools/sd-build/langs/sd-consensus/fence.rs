//@note The program starts itself again as a second process with two arguments and reads what the worker prints. A thread would not do here, because the operating system freezes a whole process. The standard library can only kill a process, so the command kill sends the two signals.
// A lock with a time limit, a worker that is really frozen, and a storage that can or cannot count.
use redis::{Commands, Connection, Script};
use std::error::Error;
use std::io::{BufRead, BufReader, Lines};
use std::process::{Child, ChildStdout, Command, Stdio};
use std::time::Duration;
use std::{env, io, thread};

const GET_LOCK: &str = "
//@ Only if nobody has the lock, and with an end after so many milliseconds.
if redis.call('SET', KEYS[1], ARGV[1], 'NX', 'PX', ARGV[2]) then
  //@ The number goes up with every lock, in the same step as the lock itself.
  return redis.call('INCR', 'token')
end
return 0
";
const CHECKED_WRITE: &str = "
local newest = tonumber(redis.call('HGET', KEYS[1], 'token') or '0')
//@ The storage does the check and the write in one step, so nothing can come in between.
if tonumber(ARGV[1]) < newest then return 0 end
redis.call('HSET', KEYS[1], 'token', ARGV[1], 'text', ARGV[2])
return 1
";

/// Runs in a process of its own. Its parent reads what it prints.
fn work(db: &mut Connection, name: &str, checked: bool) -> Result<(), Box<dyn Error>> {
    let token: i64 = Script::new(GET_LOCK).key("lock").arg(name).arg(300).invoke(db)?; // the lock lives for 300 ms
    println!("{token}");
    if token == 0 {
        println!("no lock, no write");
        return Ok(());
    }
    thread::sleep(Duration::from_millis(50)); // prepare the new text
    let text = format!("written by {name}");
    let ok = if checked {
        Script::new(CHECKED_WRITE).key("file").arg(token).arg(text).invoke(db)?
    } else {
        let () = db.hset("file", "text", text)?;
        true
    };
    println!("{}", if ok { "saved" } else { "refused" });
    Ok(())
}

struct Worker {
    process: Child,
    says: Lines<BufReader<ChildStdout>>,
}

impl Worker {
    fn start(name: &str, checked: bool) -> io::Result<Worker> {
        let mut process =
            Command::new(env::current_exe()?).args([name, &checked.to_string()]).stdout(Stdio::piped()).spawn()?;
        let out = process.stdout.take().ok_or(io::ErrorKind::BrokenPipe)?;
        Ok(Worker { process, says: BufReader::new(out).lines() })
    }

    /// Waits for the next line that the worker prints.
    fn hear(&mut self) -> io::Result<String> {
        self.says.next().unwrap_or(Err(io::ErrorKind::UnexpectedEof.into()))
    }

    fn signal(&self, name: &str) -> io::Result<()> {
        Command::new("kill").args([name, &self.process.id().to_string()]).status().map(|_| ())
    }
}

fn story(db: &mut Connection, checked: bool) -> Result<(), Box<dyn Error>> {
    let () = db.flushdb()?;
    let mut asha = Worker::start("Asha", checked)?;
    println!("   Asha gets the lock, token {}", asha.hear()?);
    //@ The operating system freezes the process between two lines.
    asha.signal("-STOP")?; // frozen between two lines of her program
    thread::sleep(Duration::from_millis(500));
    let lock: Option<String> = db.get("lock")?;
    println!("   Asha is frozen, and her lock has run out: {}", lock.is_none());
    let mut bilal = Worker::start("Bilal", checked)?;
    println!("   Bilal gets the lock, token {}", bilal.hear()?);
    println!("   Bilal's write: {}", bilal.hear()?);
    asha.signal("-CONT")?;
    println!("   Asha wakes up, her write: {}", asha.hear()?);
    asha.process.wait()?;
    bilal.process.wait()?;
    let text: String = db.hget("file", "text")?;
    println!("   the file says: {text}");
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut db = redis::Client::open(url)?.get_connection()?;
    let args: Vec<String> = env::args().skip(1).collect();
    if let [name, checked] = &args[..] {
        return work(&mut db, name, checked == "true");
    }
    println!("storage that takes everything");
    story(&mut db, false)?;
    println!("storage that remembers the highest token");
    story(&mut db, true)
}
