// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Size a Bloom filter. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-bloomplan.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::f64::consts::LN_2;

fn plan(keys: u32, error: f64) -> (u32, u32) {
    let m = (-f64::from(keys) * error.ln() / (LN_2 * LN_2)).ceil();
    (m as u32, ((m / f64::from(keys) * LN_2).round() as u32).max(1))
}

fn alarms(m: u32, k: u32, keys: u32) -> f64 {
    let share = (1.0 - (-f64::from(k * keys) / f64::from(m)).exp()).powf(f64::from(k));
    (share * 10_000.0).round() / 10_000.0
}

fn too_full(m: u32, k: u32, keys: u32, limit: f64) -> u32 {
    let mut n = keys;
    while alarms(m, k, n) <= limit {
        n += keys;
    }
    n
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
    match std::panic::catch_unwind(|| format!("{:?}", plan(1000, 0.01))) {
        Ok(text) => report(r#"plan(1000, 0.01)"#, &text, r#"(9586, 7)"#),
        Err(_) => report(r#"plan(1000, 0.01)"#, "a panic", r#"(9586, 7)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(1000, 0.9).1)) {
        Ok(text) => report(r#"plan(1000, 0.9).1"#, &text, r#"1"#),
        Err(_) => report(r#"plan(1000, 0.9).1"#, "a panic", r#"1"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", alarms(10000, 7, 1000))) {
        Ok(text) => report(r#"alarms(10000, 7, 1000)"#, &text, r#"0.0082"#),
        Err(_) => report(r#"alarms(10000, 7, 1000)"#, "a panic", r#"0.0082"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", alarms(16, 2, 3))) {
        Ok(text) => report(r#"alarms(16, 2, 3)"#, &text, r#"0.0978"#),
        Err(_) => report(r#"alarms(16, 2, 3)"#, "a panic", r#"0.0978"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", too_full(9586, 7, 1000, 0.1))) {
        Ok(text) => report(r#"too_full(9586, 7, 1000, 0.1)"#, &text, r#"2000"#),
        Err(_) => report(r#"too_full(9586, 7, 1000, 0.1)"#, "a panic", r#"2000"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", too_full(9586, 7, 1000, 0.5))) {
        Ok(text) => report(r#"too_full(9586, 7, 1000, 0.5)"#, &text, r#"4000"#),
        Err(_) => report(r#"too_full(9586, 7, 1000, 0.5)"#, "a panic", r#"4000"#),
    }
}
