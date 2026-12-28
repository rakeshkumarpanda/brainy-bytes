//@note Redis runs the script, not Rust, so the script is the same text in every language. The type redis::Script tries the short fingerprint first and sends the whole script only when Redis does not know it yet. Every request of the rush has its own connection. Rust has no default values for arguments, so the size of 20 stands at the calls of ask.
// A token bucket that all app servers share. The whole decision runs inside Redis.
use redis::{Client, Commands, Connection, RedisResult, Script};
use std::time::{Duration, Instant};
use std::{env, thread};

const TAKE: &str = "
//@ ARGV holds the values. They arrive as text, so they are turned into numbers.
local size, rate = tonumber(ARGV[1]), tonumber(ARGV[2])
//@ The time comes from Redis, so the clocks of the app servers do not matter.
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
//@ The two stored numbers: the tokens and the time of the last look.
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
//@ A new customer has no key yet and starts with a full bucket.
local tokens = tonumber(b[1]) or size
local at = tonumber(b[2]) or now
//@ The lazy refill from the last lesson.
tokens = math.min(size, tokens + (now - at) * rate / 1000)
local wait = 0
if tokens >= 1 then
  tokens = tokens - 1
else
  //@ How long until one whole token is there.
  wait = math.ceil((1 - tokens) * 1000 / rate)
end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'at', now)
//@ After this time the bucket would be full anyway, so the key may go.
redis.call('PEXPIRE', KEYS[1], math.ceil(size * 1000 / rate))
return {wait == 0 and 1 or 0, math.floor(tokens), wait}
";

struct AppServer {
    redis: Client,
    take: Script,
}

impl AppServer {
    fn new(url: &str) -> RedisResult<Self> {
        //@ The client sends the script once and then only its short fingerprint.
        Ok(AppServer { redis: Client::open(url)?, take: Script::new(TAKE) })
    }

    /// Returns (allowed, tokens left, milliseconds to wait).
    fn ask(&self, r: &mut Connection, customer: &str, size: u32, rate: u32) -> RedisResult<(bool, i64, i64)> {
        //@ The name of the customer in braces, for a Redis cluster.
        let key = format!("limit:{{{customer}}}");
        self.take.key(key).arg(size).arg(rate).invoke(r)
    }
}

/// Sends n requests of one customer, spread over the servers, all at once.
fn rush(servers: &[AppServer], n: usize) -> RedisResult<usize> {
    let mut team = Vec::new();
    for i in 0..n {
        let server = &servers[i % servers.len()];
        team.push((server, server.redis.get_connection()?));
    }
    let answers: Vec<bool> = thread::scope(|scope| {
        let threads: Vec<_> = team.into_iter().map(|(server, mut r)| scope.spawn(move || server.ask(&mut r, "asha", 20, 10))).collect();
        threads.into_iter().map(|t| Ok(t.join().expect("a thread stopped")?.0)).collect::<RedisResult<_>>()
    })?;
    Ok(answers.iter().filter(|&&ok| ok).count())
}

fn main() -> RedisResult<()> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let servers = [AppServer::new(&url)?, AppServer::new(&url)?, AppServer::new(&url)?];
    println!("a rush of 60 requests: allowed {}", rush(&servers, 60)?);
    let mut r = servers[0].redis.get_connection()?;
    let (ok, _, _) = servers[0].ask(&mut r, "asha", 20, 10)?;
    println!("one more: {}", if ok { "allowed" } else { "refused with a waiting time" });
    let (_, left, _) = servers[1].ask(&mut servers[1].redis.get_connection()?, "ben", 20, 10)?;
    println!("another customer: allowed, tokens left {left}");
    thread::sleep(Duration::from_millis(1020));
    println!("a second later, 60 again: allowed {}", rush(&servers, 60)?);
    let mut keys: Vec<String> = r.keys("*")?;
    keys.sort();
    println!("keys in Redis: {keys:?}  life of the key at most {} ms", 1000 * 20 / 10);
    let start = Instant::now();
    for i in 0..2000 {
        servers[0].ask(&mut r, &format!("user{}", i % 100), 1000, 1000)?;
    }
    println!("one decision takes less than a millisecond: {}", start.elapsed() / 2000 < Duration::from_millis(1));
    Ok(())
}
