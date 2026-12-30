// 1.5 The design interview method
// Program "burst" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 burst.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A burst of 20,000 scans a second for one minute meets workers that store fewer. The queue holds the rest.

/// Writes 960000 as 960,000.
fn thousands(n: i32) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() {
    let (normal, burst_rate, burst_seconds) = (4_000, 20_000, 60);

    for workers in [4_000, 6_000, 10_000] {
        let longest = (burst_rate - workers) * burst_seconds; // what flows in and does not flow out
        let spare = workers - normal; // what is left to empty the queue afterwards
        let end = if spare > 0 {
            format!("empty after {:.0} s", f64::from(burst_seconds) + f64::from(longest) / f64::from(spare))
        } else {
            "never empty again".to_string()
        };
        let wait = f64::from(longest) / f64::from(workers);
        println!("workers store {:>6}/s: up to {:>7} waiting, the last one waits {wait:3.0} s, {end}", thousands(workers), thousands(longest));
    }
}
