//@note The crate redis has a function that opens a connection with a time limit. The question mark hands every error on, so one place decides that an error lets the request pass.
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
            //@ Take a whole packet in one step.
            let taken: i64 = r.incr(format!("minute:{}:{customer}", self.packet), self.packet)?;
            //@ Near the limit only a part of the packet is really free.
            self.mine = (LIMIT - (taken - self.packet)).clamp(0, self.packet);
        }
        //@ The normal case: no network at all.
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
        //@ Any error of the limiter lets the request pass.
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

    //@ A Redis that does not exist, with a short timeout and no retries.
    let gone = Client::open("redis://127.0.0.1:1/")?;
    let start = Instant::now();
    let (ok, why) = guarded(&gone, "asha");
    println!("Redis is gone: {ok} {why}   in less than 60 ms: {}", start.elapsed() < Duration::from_millis(60));
    Ok(())
}
