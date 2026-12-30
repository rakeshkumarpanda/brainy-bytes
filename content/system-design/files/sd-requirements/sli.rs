// 1.4 Requirements, availability and scalability
// Program "sli" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 sli.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One week of a checkout service. For each day: all requests, failed requests, and answers slower than 300 ms.

/// Writes 7000 as 7,000.
fn thousands(n: u32) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() {
    let week = [
        ("Mon", 1_000_000, 180, 120),
        ("Tue", 1_000_000, 150, 100),
        ("Wed", 1_000_000, 210, 190),
        ("Thu", 1_000_000, 2_600, 500),
        ("Fri", 1_000_000, 200, 150),
        ("Sat", 1_000_000, 110, 90),
        ("Sun", 1_000_000, 170, 130),
    ];
    let slo = 0.999; // 99.9 percent of requests must be good

    let total: u32 = week.iter().map(|day| day.1).sum();
    let budget = f64::from(total) * (1.0 - slo); // bad requests we may have in this week
    println!("budget for the week: {} bad requests out of {}", thousands(budget.round() as u32), thousands(total));
    let mut used = 0;
    for (name, requests, failed, slow) in week {
        let bad = failed + slow;
        used += bad;
        let sli = 1.0 - f64::from(bad) / f64::from(requests);
        let (today, so_far) = (f64::from(bad) / budget, f64::from(used) / budget);
        println!("{name}  SLI {:.3}%   used {:4.1}% today, {:5.1}% so far", sli * 100.0, today * 100.0, so_far * 100.0);
    }
    let sli = 1.0 - f64::from(used) / f64::from(total);
    let left = (budget - f64::from(used)).round() as u32;
    println!("SLI of the week {:.3}%, budget left {} requests", sli * 100.0, thousands(left));
}
