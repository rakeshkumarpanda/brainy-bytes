//@note The struct Server stops its process in drop, so no Redis is left over, also after an error. Every question opens its own connection, and ok() turns an error into None, which counts as no answer.
// The lock on five independent Redis servers, step by step, and two bad days.
use redis::{Commands, Connection, ExistenceCheck, RedisResult, SetExpiry, SetOptions};
use std::error::Error;
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};
use std::{env, io, thread};

struct Server {
    port: u16,
    process: Child,
}

impl Server {
    fn start(port: u16) -> io::Result<Server> {
        let process = Command::new("redis-server")
            .args(["--port", &port.to_string(), "--save", "", "--loglevel", "warning"])
            .stdout(Stdio::null())
            .spawn()?;
        let server = Server { port, process };
        while server.connect().is_err() {
            thread::sleep(Duration::from_millis(20));
        }
        Ok(server)
    }

    fn connect(&self) -> RedisResult<Connection> {
        let limit = Duration::from_millis(50); // a server that needs longer counts as dead
        let connection = redis::Client::open(("127.0.0.1", self.port))?.get_connection_with_timeout(limit)?;
        connection.set_read_timeout(Some(limit))?;
        Ok(connection)
    }

    fn stop(&mut self) {
        let _ = self.process.kill();
        let _ = self.process.wait();
    }

    /// Is the key free? Then it is ours for so many milliseconds.
    fn take(&self, secret: &str, ttl: u64) -> RedisResult<bool> {
        let only_one = SetOptions::default().conditional_set(ExistenceCheck::NX).with_expiration(SetExpiry::PX(ttl));
        self.connect()?.set_options("room", secret, only_one)
    }

    fn give_back(&self, secret: &str) -> RedisResult<()> {
        let mut r = self.connect()?;
        let value: Option<String> = r.get("room")?;
        //@ Give back only what is ours. In production this check and the delete must be one step.
        if value.as_deref() == Some(secret) { r.del("room") } else { Ok(()) }
    }
}

impl Drop for Server {
    fn drop(&mut self) {
        self.stop();
    }
}

/// Steps 1 to 5: note the time, ask all, count, subtract the time that is gone, give back on failure.
//@ The five steps from the documentation, one server after the other to keep it readable.
fn lock(servers: &[Server], name: &str, ttl: u64, unreachable: &[usize]) -> bool {
    let (secret, begin) = (format!("{name}-{:032x}", rand::random::<u128>()), Instant::now());
    let mut got = vec![];
    for (i, server) in servers.iter().enumerate() {
        let n = i + 1;
        if !unreachable.contains(&n) && server.take(&secret, ttl).unwrap_or(false) {
            got.push(n);
        }
    }
    //@ What is left of the life of the lock, minus one percent and 2 ms for the drift of the clocks.
    let left = ttl as f64 - begin.elapsed().as_secs_f64() * 1000.0 - (ttl as f64 * 0.01 + 2.0);
    if got.len() >= 3 && left > 0.0 {
        println!("   {name} holds the lock with servers {got:?}");
        return true;
    }
    for server in servers {
        let _ = server.give_back(&secret); // if this fails, the key still ends by itself
    }
    println!("   {name} gets only servers {got:?} and gives them back");
    false
}

fn fresh(servers: &[Server]) -> RedisResult<()> {
    servers.iter().try_for_each(|s| s.connect()?.flushall())
}

fn main() -> Result<(), Box<dyn Error>> {
    let base: u16 = env::var("SD_HTTP_PORT").unwrap_or("8500".into()).parse()?;
    let mut servers = (1..=5).map(|n| Server::start(base + n)).collect::<io::Result<Vec<Server>>>()?;

    println!("a good day");
    lock(&servers, "Asha", 10_000, &[]);
    lock(&servers, "Bilal", 10_000, &[]);

    println!("two servers are dead");
    fresh(&servers)?;
    servers[3].stop();
    servers[4].stop();
    lock(&servers, "Asha", 10_000, &[]);
    servers[3] = Server::start(base + 4)?;
    servers[4] = Server::start(base + 5)?;

    println!("Asha cannot reach 4 and 5, and server 3 restarts without a disk");
    fresh(&servers)?;
    lock(&servers, "Asha", 10_000, &[4, 5]);
    servers[2].stop();
    servers[2] = Server::start(base + 3)?;
    lock(&servers, "Bilal", 10_000, &[]);

    println!("the same, but server 3 stays away until every old lock is over");
    fresh(&servers)?;
    //@ A short life, so that we can wait for its end.
    lock(&servers, "Asha", 1_000, &[4, 5]);
    servers[2].stop();
    lock(&servers, "Bilal", 1_000, &[]);
    thread::sleep(Duration::from_secs(1));
    servers[2] = Server::start(base + 3)?;
    lock(&servers, "Bilal", 1_000, &[]);
    Ok(())
}
