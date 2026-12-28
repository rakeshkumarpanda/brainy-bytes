//@note A pipe with atomic() makes both writes of a report one step in Redis. Without atomic() it only sends many commands together. The crate redis has no function for GEOSEARCH, so the program builds this command word by word.
//@varies The random places of Rust are others than those of Python, so the other drivers have other names and distances. The Rust client is faster than the one of Python, so it writes more than 100,000 positions per second. The plan with several servers stays, because the searches need time too and no server should run at its limit.
// Moving drivers in a real Redis: write a position, find the nearest, and get rid of ghosts.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use redis::{Commands, Connection, RedisResult, geo::Coord};
use std::{env, time::Instant};

const NOW: i64 = 1_800_000_000; // we play with our own clock, in seconds

fn report(r: &mut Connection, driver: &str, lon: f64, lat: f64, at: i64) -> RedisResult<()> {
    redis::pipe()
        .atomic()
        //@ A new position replaces the old one. The set does not grow.
        .geo_add("pos:blr", (Coord::lon_lat(lon, lat), driver)) // where the driver is, the old place is overwritten
        //@ The time of the last report, in its own sorted set.
        .zadd("seen:blr", driver, at) // when we heard of the driver last
        .exec(r)
}

fn nearest(r: &mut Connection, n: u32) -> RedisResult<Vec<String>> {
    //@ The boxes around the point are searched, then the distances are measured.
    let found: Vec<(String, f64)> = redis::cmd("GEOSEARCH")
        .arg("pos:blr")
        .arg(("FROMLONLAT", 77.6050, 12.9712))
        .arg(("BYRADIUS", 2, "km", "ASC"))
        .arg(("COUNT", n, "WITHDIST"))
        .query(r)?;
    Ok(found.iter().map(|(driver, km)| format!("{driver} {:.0} m", km * 1000.0)).collect())
}

fn sweep(r: &mut Connection, now: i64, silence: i64) -> RedisResult<usize> {
    //@ All drivers whose last report is older than the limit.
    let quiet: Vec<String> = r.zrangebyscore("seen:blr", "-inf", now - silence)?;
    if !quiet.is_empty() {
        let () = r.zrem("pos:blr", &quiet)?;
        let () = r.zrem("seen:blr", &quiet)?;
    }
    Ok(quiet.len())
}

fn main() -> RedisResult<()> {
    let mut r = redis::Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?.get_connection()?;
    let mut random = StdRng::seed_from_u64(3);
    for i in 0..5000 {
        let (lon, lat) = (random.random_range(77.45..77.75), random.random_range(12.85..13.10));
        report(&mut r, &format!("d{i}"), lon, lat, NOW - random.random_range(0..5))?;
    }
    //@ The phone with the empty battery.
    report(&mut r, "ghost", 77.6051, 12.9712, NOW - 600)?; // this phone fell silent ten minutes ago

    println!("drivers known: {}", r.zcard::<_, u32>("pos:blr")?);
    let (score, text): (f64, Vec<String>) = (r.zscore("pos:blr", "ghost")?, r.geo_hash("pos:blr", "ghost")?);
    println!("one position is one number: {score} and as text {}", text[0]);
    println!("before the sweep: {:?}", nearest(&mut r, 3)?);
    println!("swept away: {}", sweep(&mut r, NOW, 30)?);
    println!("after the sweep:  {:?}", nearest(&mut r, 3)?);

    report(&mut r, "d42", 77.6052, 12.9713, NOW + 4)?; // driver 42 moves next to us
    println!("d42 has moved:    {:?} known: {}", nearest(&mut r, 1)?, r.zcard::<_, u32>("pos:blr")?);

    let start = Instant::now();
    for group in 0..200 {
        let mut pipe = redis::pipe();
        for i in 0..500 {
            pipe.geo_add("pos:blr", (Coord::lon_lat(random.random_range(77.45..77.75), 12.97), format!("d{}", (group * 500 + i) % 5000)));
        }
        //@ Many small commands in one packet, so that the network is not the limit.
        pipe.exec(&mut r)?;
    }
    let per_second = 100_000.0 / start.elapsed().as_secs_f64();
    println!("positions written per second by one client, in groups of 500: about {:.0}0,000", per_second / 10_000.0);
    Ok(())
}
