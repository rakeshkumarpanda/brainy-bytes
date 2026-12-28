// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "board" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add rand redis in it.
// Save the file as src/main.rs and run it with cargo run.

// A leaderboard for 200,000 players on a real Redis: the top, my place, my neighbours, and what happens with equal points.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use redis::{Commands, RedisResult};
use std::env;

/// Writes 10000 as 10,000.
fn thousands(n: u64) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() -> RedisResult<()> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut r = redis::Client::open(url)?.get_connection()?;
    let mut random = StdRng::seed_from_u64(11);
    let players: Vec<(u64, String)> = (0..200_000).map(|n| (random.random_range(0..1_000_000), format!("p{n:06}"))).collect();
    for part in players.chunks(10_000) {
        let _: usize = r.zadd_multiple("board", part)?;
    }

    let top: Vec<(String, u64)> = r.zrevrange_withscores("board", 0, 2)?;
    println!("top three: {top:?}");
    let me = &players[123_456];
    let place: isize = r.zrevrank("board", &me.1)?;
    println!("{} has {} points and place {}", me.1, thousands(me.0), thousands(place as u64 + 1));
    println!("counted by hand: {}", 1 + players.iter().filter(|player| *player > me).count());
    let around: Vec<(String, u64)> = r.zrevrange_withscores("board", place - 1, place + 1)?;
    println!("around me: {around:?}");
    let _: f64 = r.zincr("board", &me.1, 5_000)?;
    let place: u64 = r.zrevrank("board", &me.1)?;
    println!("after 5,000 more points: place {}", thousands(place + 1));

    // Equal points: Redis orders by the name. Fair is who was there first, so we hide the time in the score.
    let end = 2_000_000_000; // some second far in the future
    let factor = 1_u64 << 31;
    for (name, points, second) in [("adam", 500, 1_800_000_000), ("zoe", 500, 1_800_000_060)] {
        let _: usize = r.zadd("plain", name, points)?;
        let _: usize = r.zadd("fair", name, points * factor + (end - second))?; // earlier means a larger rest
    }
    let plain: Vec<String> = r.zrevrange("plain", 0, -1)?;
    let fair: Vec<String> = r.zrevrange("fair", 0, -1)?;
    println!("equal points, plain: {plain:?}   with the time: {fair:?}");
    let score: f64 = r.zscore("fair", "adam")?;
    println!("points of adam: {}   exact up to {} points", score as u64 / factor, thousands((1 << 53) / factor));
    Ok(())
}
