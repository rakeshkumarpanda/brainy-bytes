//@note A connection of the redis crate belongs to one thread at a time, so every reader opens its own. The threads run in a scope, which ends only when all of them have finished, and an AtomicU32 counts the builds.
// One popular page expires, and 50 readers want it in the same moment. Building the page takes 0.2 s.
use redis::{Client, Commands, Connection, ExistenceCheck, RedisResult, Script, SetExpiry, SetOptions};
use std::collections::HashMap;
use std::sync::atomic::{AtomicU32, Ordering::SeqCst};
use std::thread;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

static BUILT: AtomicU32 = AtomicU32::new(0);
//@ Delete the lock only if it still holds my own token.
const UNLOCK: &str = "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0";

fn build_page() -> String {
    BUILT.fetch_add(1, SeqCst);
    //@ Stands for the slow query.
    thread::sleep(Duration::from_millis(200));
    "front page".to_string()
}

/// Creates the key only if nobody has it, and lets it die after 5 seconds.
fn lock(r: &mut Connection, key: &str, token: &str) -> RedisResult<bool> {
    //@ The lock. NX lets only one succeed, EX removes it if the builder dies.
    let only_one = SetOptions::default().conditional_set(ExistenceCheck::NX).with_expiration(SetExpiry::EX(5));
    r.set_options(key, token, only_one)
}

fn naive(r: &mut Connection) -> RedisResult<String> {
    if let Some(page) = r.get("page")? {
        return Ok(page);
    }
    //@ Without protection every reader who misses comes here.
    let page = build_page();
    let () = r.set_ex("page", &page, 60)?;
    Ok(page)
}

fn one_builder(r: &mut Connection) -> RedisResult<String> {
    for _ in 0..100 {
        if let Some(page) = r.get("page")? {
            return Ok(page);
        }
        let token = format!("{:032x}", rand::random::<u128>());
        if lock(r, "page:lock", &token)? {
            let page = build_page();
            let () = r.set_ex("page", &page, 60)?;
            let () = Script::new(UNLOCK).key("page:lock").arg(token).invoke(r)?; // give back only our own lock
            return Ok(page);
        }
        //@ Everybody else sleeps for 20 ms and looks again.
        thread::sleep(Duration::from_millis(20));
    }
    Ok("no page after 100 tries".to_string())
}

fn stale_is_fine(r: &mut Connection) -> RedisResult<String> {
    let page: HashMap<String, String> = r.hgetall("page2")?;
    let fresh_until: f64 = page["fresh_until"].parse().unwrap_or(0.0);
    //@ The soft limit is stored next to the text.
    if fresh_until <= now() && lock(r, "page2:lock", "1")? {
        store_page2(r, &build_page(), now() + 60.0)?; // one reader renews it
    }
    //@ No waiting: the old page is good enough for these readers.
    Ok(page["text"].clone())
}

fn store_page2(r: &mut Connection, text: &str, fresh_until: f64) -> RedisResult<()> {
    r.hset_multiple("page2", &[("text", text), ("fresh_until", &fresh_until.to_string())])
}

fn now() -> f64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |t| t.as_secs_f64())
}

fn crowd(client: &Client, name: &str, reader: fn(&mut Connection) -> RedisResult<String>) -> RedisResult<()> {
    BUILT.store(0, SeqCst);
    let visit = || -> RedisResult<Duration> {
        let start = Instant::now();
        assert_eq!(reader(&mut client.get_connection()?)?, "front page");
        Ok(start.elapsed())
    };
    let times: RedisResult<Vec<Duration>> = thread::scope(|s| {
        let people: Vec<_> = (0..50).map(|_| s.spawn(visit)).collect();
        people.into_iter().map(|p| p.join().expect("a reader stopped with an error")).collect()
    });
    let quick = times?.iter().filter(|t| t.as_millis() < 150).count();
    println!("{name:14} page built {:2} times, readers served at once: {quick}", BUILT.load(SeqCst));
    Ok(())
}

fn main() -> RedisResult<()> {
    let client = Client::open(std::env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?;
    let mut r = client.get_connection()?;
    crowd(&client, "naive", naive)?;
    let () = r.del("page")?;
    crowd(&client, "one_builder", one_builder)?;
    store_page2(&mut r, "front page", now() - 1.0)?; // it has just expired
    crowd(&client, "stale_is_fine", stale_is_fine)
}
