// 2.7 Search and typeahead
// Program "suggest" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis in it.
// Save the file as src/main.rs and run it with cargo run.

// Suggestions from a real Redis, in two ways: one sorted list of all words, and a small ranking for each prefix.
use redis::{Commands, Connection, RedisResult};
use std::env;

const TOP: isize = 5;

/// The keys of all beginnings of a word.
fn beginnings(word: &str) -> impl Iterator<Item = String> {
    (1..=word.len()).map(move |end| format!("top:{}", &word[..end]))
}

fn searched(r: &mut Connection, word: &str, times: i32) -> RedisResult<()> {
    for key in beginnings(word) {
        let () = r.zincr(&key, word, times)?;
        let () = r.zremrangebyrank(&key, 0, -TOP - 1)?;
    }
    Ok(())
}

fn main() -> RedisResult<()> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut r = redis::Client::open(url)?.get_connection()?;
    let searches = [("team", 95), ("tea", 90), ("teacher", 80), ("toy", 70), ("teapot", 60), ("ten", 40), ("table", 85), ("teal", 5)];

    let () = r.zadd_multiple("words", &searches.map(|(word, _)| (0, word)))?; // equal scores, so sorted by name
    let by_name: Vec<String> = r.zrangebylex("words", b"[tea", b"[tea\xff")?;
    println!("by name  tea: {by_name:?}");

    for (word, count) in searches {
        for key in beginnings(word) {
            let () = r.zadd(&key, word, count)?;
            let () = r.zremrangebyrank(&key, 0, -TOP - 1)?; // keep only the best five
        }
    }
    let te: Vec<String> = r.zrevrange("top:te", 0, 2)?;
    let tea: Vec<String> = r.zrevrange("top:tea", 0, 2)?;
    println!("by count te : {te:?}");
    println!("by count tea: {tea:?}");

    searched(&mut r, "teapot", 100)?; // a teapot is in the news today
    let later: Vec<(String, f64)> = r.zrevrange_withscores("top:te", 0, 2)?;
    println!("a day later : {later:?}");
    let count: f64 = r.zscore("top:t", "teapot")?;
    println!("in top:t     : {count}");
    let keys: Vec<String> = r.keys("top:*")?;
    println!("keys for prefixes: {}", keys.len());
    Ok(())
}
