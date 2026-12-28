// 6.7 Resilience: when the neighbours are in trouble
// Program "meta" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 meta.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The example of the HotOS paper: a database that can answer 300 requests per second, and an outage of 10 seconds.
const LIMIT: u32 = 300;

/// fresh: requests per second. budget: at most so many retries per second. push: second in which we let only 100 in.
fn day(fresh: u32, budget: Option<u32>, push: Option<u32>) -> String {
    let (mut failed, mut back_at) = (0, None);
    for second in 1..=60 {
        let gone = (11..=20).contains(&second); // the network is away
        let pushed = push.is_some_and(|push| (push..push + 3).contains(&second));
        let arriving = if pushed { 100 } else { fresh };
        let retries = budget.map_or(failed, |budget| failed.min(budget));
        let ok = !gone && arriving + retries <= LIMIT; // above the limit every answer is too late
        failed = if ok { 0 } else { arriving }; // each failed request is repeated once
        if second > 20 && ok && back_at.is_none() {
            back_at = Some(second);
        }
    }
    back_at.map_or("still down after 60 seconds".into(), |second| format!("works again in second {second}"))
}

fn main() {
    for fresh in [140, 150, 160, 280] {
        println!("{fresh} per second, every failure repeated once: {}", day(fresh, None, None));
    }
    println!("280 per second, at most 15 retries per second: {}", day(280, Some(15), None));
    println!("280 per second, only 100 let in from second 40 to 42: {}", day(280, None, Some(40)));
}
