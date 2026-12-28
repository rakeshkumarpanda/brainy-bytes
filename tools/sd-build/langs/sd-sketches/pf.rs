//@note The client is the crate redis. The type on the left says what the answer of Redis should become, for example a number or a bool.
use redis::Commands;
use std::{collections::HashSet, env, error::Error};

/// 40,000 visitors each day, and half of them come back the next day.
fn visitors(day: usize) -> Vec<String> {
    (day * 20_000..day * 20_000 + 40_000).map(|i| format!("user:{i}")).collect()
}

fn main() -> Result<(), Box<dyn Error>> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut r = redis::Client::open(url)?.get_connection()?;

    for day in 0..7 {
        for some in visitors(day).chunks(1000) {
            //@ PFADD adds names to the sketch. It returns 1 if a register has changed.
            let _: bool = r.pfadd(format!("day:{day}"), some)?;
            //@ For comparison an exact set.
            let _: u32 = r.sadd(format!("exact:{day}"), some)?;
        }
    }

    let week: Vec<String> = (0..7).map(|d| format!("day:{d}")).collect();
    let sets: Vec<String> = (0..7).map(|d| format!("exact:{d}")).collect();
    let (exact, sketch): (u32, u32) = (r.scard("exact:0")?, r.pfcount("day:0")?);
    println!("monday exactly {exact}  by the sketch {sketch}");
    let bytes: u32 = redis::cmd("MEMORY").arg("USAGE").arg("exact:0").arg("SAMPLES").arg(0).query(&mut r)?;
    let small: u32 = r.strlen("day:0")?;
    println!("bytes of the set above 1 million: {}  bytes of the sketch {small}", bytes > 1_000_000);

    let truth: HashSet<String> = r.sunion(&sets)?;
    let mut sum = 0;
    for day in &week {
        //@ The wrong way: people who come on two days are counted twice.
        sum += r.pfcount::<_, u32>(day)?;
    }
    println!("sum of the seven days {sum}  which counts people twice");
    //@ With several keys Redis merges them for the answer.
    let merged: u32 = r.pfcount(&week)?;
    println!("the week exactly {}  by the sketches {merged}", truth.len());
    //@ And this keeps the merged sketch.
    let _: () = r.pfmerge("week", &week)?;
    let (kept, size): (u32, u32) = (r.pfcount("week")?, r.strlen("week")?);
    println!("one merged sketch for the week: {kept} in {size} bytes");
    let changed: bool = r.pfadd("day:0", "user:1")?;
    println!("does adding an old visitor change anything: {changed}");
    Ok(())
}
