// 7.7 Compute, autoscaling and cost
// Assignment: Find the crossing point. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-cross.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// Rust has no default values, so the tests always pass minimum.
fn crossing(cost_per_million: f64, container_month: f64, at_once: f64, seconds: f64, minimum: u32) -> Option<u32> {
    (1..=10_000).find(|&rate| {
        let rate = f64::from(rate);
        let function = rate * 3600.0 * 730.0 / 1e6 * cost_per_million;
        let count = minimum.max((rate * seconds / at_once).ceil() as u32);
        f64::from(count) * container_month < function
    })
}

/// show writes the result as the tests expect it.
fn show(rate: Option<u32>) -> String {
    rate.map_or("None".to_string(), |r| r.to_string())
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", show(crossing(1.87, 36.04, 20.0, 0.1, 2)))) {
        Ok(text) => report(r#"show(crossing(1.87, 36.04, 20.0, 0.1, 2))"#, &text, r#""15""#),
        Err(_) => report(r#"show(crossing(1.87, 36.04, 20.0, 0.1, 2))"#, "a panic", r#""15""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(crossing(16.87, 36.04, 20.0, 1.0, 2)))) {
        Ok(text) => report(r#"show(crossing(16.87, 36.04, 20.0, 1.0, 2))"#, &text, r#""2""#),
        Err(_) => report(r#"show(crossing(16.87, 36.04, 20.0, 1.0, 2))"#, "a panic", r#""2""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(crossing(1.87, 36.04, 20.0, 0.1, 6)))) {
        Ok(text) => report(r#"show(crossing(1.87, 36.04, 20.0, 0.1, 6))"#, &text, r#""45""#),
        Err(_) => report(r#"show(crossing(1.87, 36.04, 20.0, 0.1, 6))"#, "a panic", r#""45""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(crossing(0.10, 36.04, 1.0, 0.1, 2)))) {
        Ok(text) => report(r#"show(crossing(0.10, 36.04, 1.0, 0.1, 2))"#, &text, r#""None""#),
        Err(_) => report(r#"show(crossing(0.10, 36.04, 1.0, 0.1, 2))"#, "a panic", r#""None""#),
    }
}
