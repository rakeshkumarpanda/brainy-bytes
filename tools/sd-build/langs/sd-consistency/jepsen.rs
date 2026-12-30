//@note A Redis connection belongs to one thread at a time in this crate, so every client opens its own. The struct Server stops its process in drop, so no Redis is left over, also after an error.
// A tiny test in the style of Jepsen: real Redis servers, a slow line between them, and a check of the recorded history.
use redis::{Commands, Connection, RedisResult};
use std::error::Error;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::process::{Child, Command, Stdio};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::SeqCst};
use std::time::{Duration, Instant};
use std::{env, io, thread};

static DELAY: AtomicU64 = AtomicU64::new(0); // ms on the line between the two servers
static CUT: AtomicBool = AtomicBool::new(false);

fn sleep(ms: u64) {
    thread::sleep(Duration::from_millis(ms));
}

struct Server {
    process: Child,
    port: u16,
}

impl Server {
    fn start(port: u16, more: &[&str]) -> io::Result<Server> {
        let process = Command::new("redis-server")
            .args(["--port", &port.to_string(), "--save", "", "--loglevel", "warning"])
            .args(more)
            .stdout(Stdio::null())
            .spawn()?;
        while TcpStream::connect(("127.0.0.1", port)).is_err() {
            sleep(20); // not up yet
        }
        Ok(Server { process, port })
    }

    fn connect(&self) -> RedisResult<Connection> {
        redis::Client::open(("127.0.0.1", self.port))?.get_connection()
    }
}

impl Drop for Server {
    fn drop(&mut self) {
        let _ = self.process.kill();
        let _ = self.process.wait();
    }
}

/// Pass bytes on, late or not at all. This is our network.
//@ The network that we control. A delay, or a cut that keeps the bytes back.
fn carry(mut from: TcpStream, mut to: TcpStream) -> io::Result<()> {
    let mut data = vec![0; 65536];
    loop {
        let n = from.read(&mut data)?;
        if n == 0 {
            return Ok(()); // the connection is closed
        }
        sleep(DELAY.load(SeqCst));
        while CUT.load(SeqCst) {
            sleep(10);
        }
        to.write_all(&data[..n])?;
    }
}

fn proxy(door: TcpListener, target: u16) -> io::Result<()> {
    for a in door.incoming() {
        let a = a?;
        let b = TcpStream::connect(("127.0.0.1", target))?;
        let (a2, b2) = (a.try_clone()?, b.try_clone()?);
        thread::spawn(|| carry(a, b));
        thread::spawn(|| carry(b2, a2));
    }
    Ok(())
}

#[derive(Clone)]
struct Op {
    who: &'static str,
    kind: &'static str,
    value: String,
    start: u128,
    end: u128,
}

//@ The search from the lesson on linearizability, a little shorter.
fn linearizable(todo: &[Op], value: &str) -> bool {
    let Some(first_end) = todo.iter().map(|op| op.end).min() else {
        return true;
    };
    todo.iter().enumerate().any(|(i, op)| {
        op.start <= first_end
            && (op.kind == "write" || op.value == value)
            && linearizable(&[&todo[..i], &todo[i + 1..]].concat(), &op.value)
    })
}

type Step<'a> = (u64, &'a Server, Option<&'static str>); // wait, then write this value, or read if there is none

fn client(who: &'static str, steps: &[Step], begin: Instant) -> RedisResult<Vec<Op>> {
    let mut history = vec![];
    for &(wait, server, write) in steps {
        let mut redis = server.connect()?;
        sleep(wait);
        //@ The bar of an operation: from here until the answer is there.
        let start = begin.elapsed().as_millis();
        let (kind, value) = match write {
            Some(value) => {
                let () = redis.set("x", value)?;
                ("write", value.to_string())
            }
            None => ("read", redis.get("x")?),
        };
        history.push(Op { who, kind, value, start, end: begin.elapsed().as_millis() });
    }
    Ok(history)
}

fn test(name: &str, first: &Server, read_from: [&Server; 2], pause: u64) -> RedisResult<()> {
    let mut redis = first.connect()?;
    let () = redis.set("x", 0)?;
    //@ Both servers begin with the same value.
    let () = redis::cmd("WAIT").arg(1).arg(3000).query(&mut redis)?;
    let begin = Instant::now();
    let writes = [(50, first, Some("1")), (300, first, Some("2"))];
    let reads = [(100, read_from[0], None), (pause, read_from[1], None), (500, read_from[1], None)];
    let (written, read) = thread::scope(|s| {
        let writer = s.spawn(|| client("writer", &writes, begin));
        let reader = s.spawn(|| client("reader", &reads, begin));
        (writer.join().expect("the writer stopped"), reader.join().expect("the reader stopped"))
    });
    let mut history = [written?, read?].concat();
    history.sort_by_key(|op| op.start);
    let told: Vec<String> = history.iter().map(|op| format!("{} {}s {}", op.who, op.kind, op.value)).collect();
    println!("{name}: {}", told.join(", "));
    println!("   linearizable: {}", linearizable(&history, "0"));
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let base: u16 = env::var("SD_HTTP_PORT").unwrap_or("8500".into()).parse()?;
    let (first_port, second_port, line_port) = (base + 1, base + 2, base + 3);
    let door = TcpListener::bind(("127.0.0.1", line_port))?;
    let first = Server::start(first_port, &[])?;
    thread::spawn(move || proxy(door, first_port));
    let line = line_port.to_string();
    let second = Server::start(second_port, &["--replicaof", "127.0.0.1", &line, "--repl-diskless-sync-delay", "0"])?;
    let (mut r1, mut r2) = (first.connect()?, second.connect()?);
    loop {
        let info: String = redis::cmd("INFO").arg("replication").query(&mut r2)?;
        if info.contains("master_link_status:up") {
            break;
        }
        sleep(50);
    }

    DELAY.store(150, SeqCst);
    test("all reads from the primary ", &first, [&first, &first], 50)?;
    test("reads from both servers    ", &first, [&first, &second], 50)?;

    let () = r1.set("n", 0)?;
    let () = redis::cmd("WAIT").arg(1).arg(3000).query(&mut r1)?;
    CUT.store(true, SeqCst); // the line breaks, and the primary goes on confirming
    let confirmed = (1..=10).filter(|n| r1.rpush::<_, _, i64>("orders", n).is_ok()).count();
    //@ The failover. The old primary is not asked, because nobody can reach it.
    let () = redis::cmd("REPLICAOF").arg("NO").arg("ONE").query(&mut r2)?; // an operator, or a watchman, makes the replica the new primary
    let kept: Vec<String> = r2.lrange("orders", 0, -1)?;
    println!("failover during a cut: {confirmed} orders confirmed, {} on the new primary", kept.len());
    Ok(())
}
