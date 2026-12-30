// 1.1 What happens when you open a link
// Assignment: Add up the time of one request. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-reqtime.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn request_time(rtt: f64, dns_cached: bool, reuse: bool, cache_hit: bool) -> f64 {
    let mut total = 0.0;
    if !dns_cached {
        total += rtt + 20.0;
    }
    if !reuse {
        total += 2.0 * rtt;
    }
    total += rtt / 2.0 + 6.0 + 1.0;
    if !cache_hit {
        total += 10.0;
    }
    total += rtt / 2.0;
    total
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
    match std::panic::catch_unwind(|| format!("{:?}", request_time(40.0, false, false, false))) {
        Ok(text) => report(r#"request_time(40.0, false, false, false)"#, &text, r#"197.0"#),
        Err(_) => report(r#"request_time(40.0, false, false, false)"#, "a panic", r#"197.0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", request_time(40.0, true, true, true))) {
        Ok(text) => report(r#"request_time(40.0, true, true, true)"#, &text, r#"47.0"#),
        Err(_) => report(r#"request_time(40.0, true, true, true)"#, "a panic", r#"47.0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", request_time(100.0, true, false, true))) {
        Ok(text) => report(r#"request_time(100.0, true, false, true)"#, &text, r#"307.0"#),
        Err(_) => report(r#"request_time(100.0, true, false, true)"#, "a panic", r#"307.0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", request_time(10.0, false, true, false))) {
        Ok(text) => report(r#"request_time(10.0, false, true, false)"#, &text, r#"57.0"#),
        Err(_) => report(r#"request_time(10.0, false, true, false)"#, "a panic", r#"57.0"#),
    }
}
