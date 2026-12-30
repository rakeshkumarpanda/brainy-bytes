//@note The client is the crate redis. Every command of Redis is a method with nearly the same name, for example HINCRBY is hincr. A key that is gone is an Option that is None.
// Three jobs for a key value store: a session that expires, a basket, and a list of best sellers. On a real Redis.
use redis::{Commands, Connection, RedisResult};
use serde_json::json;
use std::{collections::BTreeMap, env, thread, time::Duration};

fn session(r: &mut Connection) -> RedisResult<String> {
    let text: Option<String> = r.get("session:ab12")?;
    Ok(text.unwrap_or("None".into()))
}

fn main() -> RedisResult<()> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut r = redis::Client::open(url)?.get_connection()?;

    // 1. A session: one key, one value, and a time to live
    //@ The last value is the time to live in milliseconds. After that Redis removes the key by itself.
    let () = r.pset_ex("session:ab12", json!({"user": 7, "name": "Asha"}).to_string(), 300)?;
    println!("session now:        {}", session(&mut r)?);
    //@ Wait until the time is over, then ask again.
    thread::sleep(Duration::from_millis(400));
    println!("after 0.4 seconds:  {}", session(&mut r)?);

    // 2. A basket: a hash, so that one item can change without rewriting the others
    //@ A hash holds several fields under one key.
    let () = r.hset_multiple("basket:7", &[("book:10", 1), ("book:11", 2)])?;
    //@ Only this field changes, and Redis does it in one step, so two clicks cannot get in each other's way.
    let () = r.hincr("basket:7", "book:10", 1)?;
    let basket: BTreeMap<String, u32> = r.hgetall("basket:7")?;
    println!("basket of user 7:   {basket:?}");

    // 3. Best sellers: a sorted set keeps its members in order of their score
    for (book, sold) in [("Dune", 41), ("Emma", 17), ("The Hobbit", 63), ("Dune", 5)] {
        //@ Add to the score of a member. The set stays sorted all the time.
        let () = r.zincr("sold:2026-12", book, sold)?;
    }
    let top: Vec<(String, f64)> = r.zrevrange_withscores("sold:2026-12", 0, 1)?;
    println!("top two:            {top:?}");

    // 4. The question that this model cannot answer directly
    for u in 100..1100 {
        let () = r.hset(format!("basket:{u}"), format!("book:{}", u % 40), 1)?;
    }
    //@ Walk through all keys that begin with basket, in portions.
    let baskets: Vec<String> = r.scan_match("basket:*")?.collect::<RedisResult<_>>()?;
    let mut found = 0;
    for key in &baskets {
        if r.hexists(key, "book:10")? {
            found += 1;
        }
    }
    println!("who has book 10 in the basket? looked into {} baskets to find {found}", baskets.len());
    Ok(())
}
