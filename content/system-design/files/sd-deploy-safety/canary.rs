// 7.3 Changing code and settings safely
// Program "canary" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 canary.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How long must the canary sing before we may believe it?
const TRAFFIC: f64 = 100.0; // requests per second for the whole service
const USUAL: f64 = 0.005; // 0.5 percent fail also on good days

/// Writes 10000 as 10,000.
fn thousands(n: u32) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

/// Requests until the surplus of errors is three times as large as the usual scatter.
fn needed(bad: f64) -> f64 {
    (9.0 * USUAL * (1.0 - USUAL) / (bad - USUAL).powi(2)).ceil()
}

fn main() {
    println!("new version   needs      1 % canary   5 % canary  25 % canary   extra errors until then");
    for bad in [0.05, 0.02, 0.01, 0.007] {
        let n = needed(bad);
        print!("{:5.1}%   {:>8} req", 100.0 * bad, thousands(n as u32));
        for share in [0.01, 0.05, 0.25] {
            print!("{:9.1} min", n / (TRAFFIC * share) / 60.0);
        }
        println!("{:12.0}", n * (bad - USUAL));
    }

    let n = 200.0;
    let (errors, scatter) = (n * USUAL, (n * USUAL).sqrt());
    println!("\nin {n} requests of a healthy version we expect {errors:.0} error, give or take {scatter:.0}");
}
