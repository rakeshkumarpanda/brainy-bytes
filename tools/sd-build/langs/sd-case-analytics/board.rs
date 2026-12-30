//@note The crate redis takes the players as pairs of score and name, and zrevrange_withscores gives pairs of name and score. A score is an f64, exact up to 2 to the power of 53. A u64 holds the points with the time behind them.
//@varies The random points of Rust are others than those of Python, so the players, points and places differ. The place from Redis and the place counted by hand are equal here too.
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
        //@ Add players with their points, in parcels.
        let _: usize = r.zadd_multiple("board", part)?;
    }

    //@ The top three, from the highest down.
    let top: Vec<(String, u64)> = r.zrevrange_withscores("board", 0, 2)?;
    println!("top three: {top:?}");
    let me = &players[123_456];
    //@ The place, counted from 0.
    let place: isize = r.zrevrank("board", &me.1)?;
    println!("{} has {} points and place {}", me.1, thousands(me.0), thousands(place as u64 + 1));
    //@ The same place, found by looking at everybody. Pairs are compared by the points first and then by the name.
    println!("counted by hand: {}", 1 + players.iter().filter(|player| *player > me).count());
    //@ One before me and one after me.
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
        //@ The points in front, the time behind.
        let _: usize = r.zadd("fair", name, points * factor + (end - second))?; // earlier means a larger rest
    }
    let plain: Vec<String> = r.zrevrange("plain", 0, -1)?;
    let fair: Vec<String> = r.zrevrange("fair", 0, -1)?;
    println!("equal points, plain: {plain:?}   with the time: {fair:?}");
    let score: f64 = r.zscore("fair", "adam")?;
    println!("points of adam: {}   exact up to {} points", score as u64 / factor, thousands((1 << 53) / factor));
    Ok(())
}
