// 1.4 Requirements, availability and scalability
// Program "nines" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 nines.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How much downtime does each availability target allow?
fn pretty(seconds: f64) -> String {
    if seconds >= 86_400.0 {
        format!("{:.1} days", seconds / 86_400.0)
    } else if seconds >= 3_600.0 {
        format!("{:.1} hours", seconds / 3_600.0)
    } else if seconds >= 60.0 {
        format!("{:.1} minutes", seconds / 60.0)
    } else {
        format!("{seconds:.1} seconds")
    }
}

/// Writes 25000 as 25,000.
fn thousands(n: u32) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() {
    const DAY: f64 = 86_400.0;
    let requests_a_day = 2_500_000.0;
    println!("target    per year      per 30 days    failed requests a day");
    for percent in [99.0, 99.9, 99.99, 99.999] {
        let bad = 1.0 - percent / 100.0; // the share that may fail
        let (year, month) = (pretty(bad * 365.0 * DAY), pretty(bad * 30.0 * DAY));
        let failed = (bad * requests_a_day).round() as u32;
        println!("{percent:<7}   {year:12}  {month:13}  {}", thousands(failed));
    }
}
