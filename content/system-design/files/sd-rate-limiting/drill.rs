// 2.6 Rate limiting and load shedding
// Program "drill" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis in it.
// Save the file as src/main.rs and run it with cargo run.

// Two parts of the drill: fewer trips to Redis with small loans of tokens, and what happens when Redis is gone.
use redis::{Client, Commands, Connection, RedisResult};
use std::env;
use std::time::{Duration, Instant};

const LIMIT: i64 = 1000; // requests per minute for one customer

/// An app server that borrows tokens in packets and spends them from its own memory.
struct Server {
    packet: i64,
    mine: i64,
    trips: u32,
}

impl Server {
    fn allow(&mut self, r: &mut Connection, customer: &str) -> RedisResult<bool> {
        if self.mine == 0 {
            self.trips += 1;
            let taken: i64 = r.incr(format!("minute:{}:{customer}", self.packet), self.packet)?;
            self.mine = (LIMIT - (taken - self.packet)).clamp(0, self.packet);
        }
        if self.mine > 0 {
            self.mine -= 1;
            return Ok(true);
        }
        Ok(false)
    }
}

fn ask_redis(client: &Client, customer: &str) -> RedisResult<bool> {
    let mut r = client.get_connection_with_timeout(Duration::from_millis(50))?;
    r.set_read_timeout(Some(Duration::from_millis(50)))?;
    let count: i64 = r.incr(format!("minute:{customer}"), 1)?;
    Ok(count <= LIMIT)
}

fn guarded(client: &Client, customer: &str) -> (bool, String) {
    match ask_redis(client, customer) {
        Ok(allowed) => (allowed, "decided by Redis".to_string()),
        Err(error) => (true, format!("let through, {error}")), // fail open, and count it for the alarm
    }
}

fn main() -> RedisResult<()> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut r = Client::open(url)?.get_connection()?;
    println!("packet   allowed of 990   trips to Redis   tokens left unused in servers");
    for packet in [1, 10, 100] {
        let mut fleet: Vec<Server> = (0..8).map(|_| Server { packet, mine: 0, trips: 0 }).collect();
        let mut allowed = 0;
        for i in 0..990 {
            allowed += u32::from(fleet[i % 8].allow(&mut r, "asha")?);
        }
        let trips: u32 = fleet.iter().map(|s| s.trips).sum();
        let left: i64 = fleet.iter().map(|s| s.mine).sum();
        println!("{packet:6} {allowed:16} {trips:16} {left:16}");
    }

    let gone = Client::open("redis://127.0.0.1:1/")?;
    let start = Instant::now();
    let (ok, why) = guarded(&gone, "asha");
    println!("Redis is gone: {ok} {why}   in less than 60 ms: {}", start.elapsed() < Duration::from_millis(60));
    Ok(())
}
