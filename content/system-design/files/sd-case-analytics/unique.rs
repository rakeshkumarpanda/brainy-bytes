// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "unique" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add rand redis in it.
// Save the file as src/main.rs and run it with cargo run.

// How many different people saw the ad. The same people come back in other hours, so hours cannot simply be added.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use redis::{Commands, RedisResult};
use std::collections::HashSet;
use std::env;

fn main() -> RedisResult<()> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut r = redis::Client::open(url)?.get_connection()?;
    let mut random = StdRng::seed_from_u64(3);
    let mut truth: HashSet<String> = HashSet::new();
    let mut by_hour = 0;
    let hours: Vec<String> = (0..6).map(|hour| format!("seen:{hour}")).collect();
    for hour in &hours {
        let people: Vec<String> = (0..60_000).map(|_| format!("user{}", random.random_range(0..150_000))).collect(); // 60,000 views in each hour
        by_hour += people.iter().collect::<HashSet<_>>().len();
        for part in people.chunks(5_000) {
            let _: bool = r.pfadd(hour, part)?;
            let _: usize = r.sadd("exact", part)?;
        }
        truth.extend(people);
    }

    println!("views:                     {}", 6 * 60_000);
    println!("different people, exact:   {}", truth.len());
    println!("the six hours added up:    {by_hour}");
    let guess: usize = r.pfcount(&hours)?;
    let error = guess.abs_diff(truth.len()) as f64 / truth.len() as f64 * 100.0;
    println!("six sketches put together: {guess}   error {error:.1}%");
    let mut kilobytes = |key: &str| -> RedisResult<usize> {
        let bytes: usize = redis::cmd("MEMORY").arg("USAGE").arg(key).arg("SAMPLES").arg(0).query(&mut r)?;
        Ok(bytes / 1000)
    };
    println!("one sketch needs {} KB, the full list {} KB", kilobytes("seen:0")?, kilobytes("exact")?);
    Ok(())
}
