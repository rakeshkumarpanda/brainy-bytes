//@note The range(300) of the lesson text is random_range(0..300) here, from the crate rand. CONFIG SET and INFO have no ready function in the redis crate, so redis::cmd builds these two commands word by word.
//@varies The random numbers of Rust are others than those of Python, so a hit rate can differ by a few percent and the conclusion is the same.
// The same day of traffic against a real Redis with a memory limit, once for each eviction policy.
// 300 popular products are read all day. In between, a robot reads 6,000 other products once each.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use redis::{Commands, Connection, InfoDict, RedisResult, cmd};

fn config_set(r: &mut Connection, name: &str, value: &str) -> RedisResult<()> {
    cmd("CONFIG").arg("SET").arg(name).arg(value).query(r)
}

fn info(r: &mut Connection, field: &str) -> RedisResult<u64> {
    let all: InfoDict = cmd("INFO").query(r)?;
    Ok(all.get(field).unwrap_or(0))
}

fn read(r: &mut Connection, key: &str) -> RedisResult<bool> {
    let page: Option<String> = r.get(key)?;
    if page.is_some() {
        return Ok(true);
    }
    //@ A miss stores the page. If memory is full, Redis evicts something by itself.
    let () = r.set_ex(key, "x".repeat(1000), 3600)?; // each product page is 1,000 bytes
    Ok(false)
}

fn one_day(r: &mut Connection, policy: &str) -> RedisResult<(f64, u64, u64)> {
    let mut random = StdRng::seed_from_u64(1);
    let () = r.flushall()?;
    config_set(r, "maxmemory", "0")?;
    config_set(r, "maxmemory-policy", policy)?;
    //@ The limit: what Redis uses now plus 700,000 bytes. This is room for a few hundred pages.
    let limit = info(r, "used_memory")? + 700_000;
    config_set(r, "maxmemory", &limit.to_string())?;
    //@ The morning: only people. The popular pages fill the cache and collect reads.
    for _ in 0..6000 {
        read(r, &format!("popular:{}", random.random_range(0..300)))?;
    }
    let before = info(r, "evicted_keys")?;
    let mut hits = 0;
    for i in 0..6000 {
        //@ The robot arrives and people go on. Between two people there is always one page of the robot.
        read(r, &format!("robot:{i}"))?;
        if read(r, &format!("popular:{}", random.random_range(0..300)))? {
            hits += 1;
        }
    }
    let evicted = info(r, "evicted_keys")? - before;
    Ok((hits as f64 / 6000.0, cmd("DBSIZE").query(r)?, evicted))
}

fn round_to(n: u64, step: u64) -> u64 {
    (n + step / 2) / step * step
}

fn main() -> RedisResult<()> {
    let url = std::env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut r = redis::Client::open(url)?.get_connection()?;

    for policy in ["allkeys-lru", "allkeys-lfu", "allkeys-random"] {
        let (rate, keys, evicted) = one_day(&mut r, policy)?;
        let (keys, evicted) = (round_to(keys, 100), round_to(evicted, 1000));
        println!("{policy:15} hit rate of people {:3.0}%   keys in memory about {keys}, evicted about {evicted}", rate * 100.0);
    }

    config_set(&mut r, "maxmemory-policy", "allkeys-lfu")?;
    config_set(&mut r, "maxmemory", "0")?;
    let () = r.flushall()?;
    let () = r.set("quiet", "some text")?;
    let () = r.set("busy", "some text")?;
    for _ in 0..1000 {
        let _: String = r.get("busy")?;
    }
    //@ Redis shows the small counter of a key when an LFU policy is active.
    let (quiet, busy): (u64, u64) = (r.object_freq("quiet")?, r.object_freq("busy")?);
    println!("LFU counter after 0 reads: {quiet} and after 1,000 reads: about {}", round_to(busy, 10));

    config_set(&mut r, "maxmemory-policy", "noeviction")?;
    let limit = info(&mut r, "used_memory")? + 50_000;
    config_set(&mut r, "maxmemory", &limit.to_string())?;
    //@ With noeviction a full Redis refuses writes.
    let filled: RedisResult<()> = (0..1000).try_for_each(|i| r.set(format!("fill:{i}"), "x".repeat(1000)));
    match filled {
        Err(e) if e.code() == Some("OOM") => println!("noeviction: {}", e.detail().unwrap_or("no text")),
        other => other?,
    }
    //@ Always reset such settings, other programs use the same server.
    config_set(&mut r, "maxmemory", "0")?;
    r.flushall()
}
