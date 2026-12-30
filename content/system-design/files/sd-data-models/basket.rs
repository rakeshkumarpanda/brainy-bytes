// 3.2 Choosing a data model
// Program "basket" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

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
    let () = r.pset_ex("session:ab12", json!({"user": 7, "name": "Asha"}).to_string(), 300)?;
    println!("session now:        {}", session(&mut r)?);
    thread::sleep(Duration::from_millis(400));
    println!("after 0.4 seconds:  {}", session(&mut r)?);

    // 2. A basket: a hash, so that one item can change without rewriting the others
    let () = r.hset_multiple("basket:7", &[("book:10", 1), ("book:11", 2)])?;
    let () = r.hincr("basket:7", "book:10", 1)?;
    let basket: BTreeMap<String, u32> = r.hgetall("basket:7")?;
    println!("basket of user 7:   {basket:?}");

    // 3. Best sellers: a sorted set keeps its members in order of their score
    for (book, sold) in [("Dune", 41), ("Emma", 17), ("The Hobbit", 63), ("Dune", 5)] {
        let () = r.zincr("sold:2026-12", book, sold)?;
    }
    let top: Vec<(String, f64)> = r.zrevrange_withscores("sold:2026-12", 0, 1)?;
    println!("top two:            {top:?}");

    // 4. The question that this model cannot answer directly
    for u in 100..1100 {
        let () = r.hset(format!("basket:{u}"), format!("book:{}", u % 40), 1)?;
    }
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
