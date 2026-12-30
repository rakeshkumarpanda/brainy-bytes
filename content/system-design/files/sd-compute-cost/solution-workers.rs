// 7.7 Compute, autoscaling and cost
// Assignment: How many workers does the queue need. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-workers.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn workers(waiting: u32, job_seconds: f64, max_wait: f64, now: u32, lowest: u32, highest: u32) -> u32 {
    let mut wanted = (f64::from(waiting) * job_seconds / max_wait).ceil() as u32;
    if wanted < now {
        wanted = now - 1;
    }
    wanted.clamp(lowest, highest)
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
    match std::panic::catch_unwind(|| format!("{:?}", workers(1500, 0.1, 10.0, 10, 2, 50))) {
        Ok(text) => report(r#"workers(1500, 0.1, 10.0, 10, 2, 50)"#, &text, r#"15"#),
        Err(_) => report(r#"workers(1500, 0.1, 10.0, 10, 2, 50)"#, "a panic", r#"15"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", workers(0, 0.1, 10.0, 10, 2, 50))) {
        Ok(text) => report(r#"workers(0, 0.1, 10.0, 10, 2, 50)"#, &text, r#"9"#),
        Err(_) => report(r#"workers(0, 0.1, 10.0, 10, 2, 50)"#, "a panic", r#"9"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", workers(90000, 0.1, 10.0, 10, 2, 50))) {
        Ok(text) => report(r#"workers(90000, 0.1, 10.0, 10, 2, 50)"#, &text, r#"50"#),
        Err(_) => report(r#"workers(90000, 0.1, 10.0, 10, 2, 50)"#, "a panic", r#"50"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", workers(0, 0.1, 10.0, 2, 2, 50))) {
        Ok(text) => report(r#"workers(0, 0.1, 10.0, 2, 2, 50)"#, &text, r#"2"#),
        Err(_) => report(r#"workers(0, 0.1, 10.0, 2, 2, 50)"#, "a panic", r#"2"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", workers(101, 1.0, 10.0, 3, 2, 50))) {
        Ok(text) => report(r#"workers(101, 1.0, 10.0, 3, 2, 50)"#, &text, r#"11"#),
        Err(_) => report(r#"workers(101, 1.0, 10.0, 3, 2, 50)"#, "a panic", r#"11"#),
    }
}
