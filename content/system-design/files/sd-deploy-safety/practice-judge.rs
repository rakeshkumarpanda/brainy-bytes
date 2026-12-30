// 7.3 Changing code and settings safely
// Assignment: Judge the canary. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-judge.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
struct Counts {
    requests: f64,
    errors: f64,
}

/// The tests use this short way to write Counts.
fn counts(requests: u32, errors: u32) -> Counts {
    Counts { requests: requests.into(), errors: errors.into() }
}

fn judge(canary: Counts, control: Counts, enough: f64) -> &'static str {
    // your code here
    ""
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
    match std::panic::catch_unwind(|| format!("{:?}", judge(counts(100, 9), counts(2000, 10), 500.0))) {
        Ok(text) => report(r#"judge(counts(100, 9), counts(2000, 10), 500.0)"#, &text, r#""wait""#),
        Err(_) => report(r#"judge(counts(100, 9), counts(2000, 10), 500.0)"#, "a panic", r#""wait""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", judge(counts(1800, 20), counts(34200, 171), 500.0))) {
        Ok(text) => report(r#"judge(counts(1800, 20), counts(34200, 171), 500.0)"#, &text, r#""back""#),
        Err(_) => report(r#"judge(counts(1800, 20), counts(34200, 171), 500.0)"#, "a panic", r#""back""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", judge(counts(1800, 15), counts(34200, 171), 500.0))) {
        Ok(text) => report(r#"judge(counts(1800, 15), counts(34200, 171), 500.0)"#, &text, r#""go on""#),
        Err(_) => report(r#"judge(counts(1800, 15), counts(34200, 171), 500.0)"#, "a panic", r#""go on""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", judge(counts(1000, 2), counts(20000, 0), 500.0))) {
        Ok(text) => report(r#"judge(counts(1000, 2), counts(20000, 0), 500.0)"#, &text, r#""go on""#),
        Err(_) => report(r#"judge(counts(1000, 2), counts(20000, 0), 500.0)"#, "a panic", r#""go on""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", judge(counts(1000, 3), counts(20000, 0), 500.0))) {
        Ok(text) => report(r#"judge(counts(1000, 3), counts(20000, 0), 500.0)"#, &text, r#""back""#),
        Err(_) => report(r#"judge(counts(1000, 3), counts(20000, 0), 500.0)"#, "a panic", r#""back""#),
    }
}
