//@note The full list lies in Redis only to compare the sizes. The exact number is counted in the program with a HashSet. The trait Commands has the usual commands of Redis, and MEMORY USAGE is sent with redis::cmd, which can send every command.
//@varies The random people of Rust are others than those of Python, so the numbers differ a little. The usual error of the sketch is below one percent, and in a single run it may be larger or smaller.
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
        //@ The same 150,000 people come again and again.
        let people: Vec<String> = (0..60_000).map(|_| format!("user{}", random.random_range(0..150_000))).collect(); // 60,000 views in each hour
        by_hour += people.iter().collect::<HashSet<_>>().len();
        for part in people.chunks(5_000) {
            //@ The sketch of this hour.
            let _: bool = r.pfadd(hour, part)?;
            //@ The full list, only to check.
            let _: usize = r.sadd("exact", part)?;
        }
        truth.extend(people);
    }

    println!("views:                     {}", 6 * 60_000);
    println!("different people, exact:   {}", truth.len());
    println!("the six hours added up:    {by_hour}");
    //@ Six sketches are joined, and people who came in several hours count once.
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
