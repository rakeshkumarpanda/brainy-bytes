// 1.5 The design interview method
// Assignment: How long until the queue is empty. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-drain.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn drain(burst_rate: i32, burst_seconds: i32, normal_rate: i32, worker_rate: i32) -> Option<f64> {
    let backlog = ((burst_rate - worker_rate) * burst_seconds).max(0);
    if backlog == 0 {
        return Some(0.0);
    }
    let spare = worker_rate - normal_rate; // what is left to empty the queue
    if spare <= 0 {
        return None;
    }
    Some((10.0 * f64::from(backlog) / f64::from(spare)).round() / 10.0)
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
    match std::panic::catch_unwind(|| format!("{:?}", drain(20000, 60, 4000, 6000).map_or("None".to_string(), |s| s.to_string()))) {
        Ok(text) => report(r#"drain(20000, 60, 4000, 6000).map_or("None".to_string(), |s| s.to_string())"#, &text, r#""420""#),
        Err(_) => report(r#"drain(20000, 60, 4000, 6000).map_or("None".to_string(), |s| s.to_string())"#, "a panic", r#""420""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", drain(20000, 60, 4000, 4000).map_or("None".to_string(), |s| s.to_string()))) {
        Ok(text) => report(r#"drain(20000, 60, 4000, 4000).map_or("None".to_string(), |s| s.to_string())"#, &text, r#""None""#),
        Err(_) => report(r#"drain(20000, 60, 4000, 4000).map_or("None".to_string(), |s| s.to_string())"#, "a panic", r#""None""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", drain(3000, 60, 1000, 5000).map_or("None".to_string(), |s| s.to_string()))) {
        Ok(text) => report(r#"drain(3000, 60, 1000, 5000).map_or("None".to_string(), |s| s.to_string())"#, &text, r#""0""#),
        Err(_) => report(r#"drain(3000, 60, 1000, 5000).map_or("None".to_string(), |s| s.to_string())"#, "a panic", r#""0""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", drain(20000, 60, 4000, 10000).map_or("None".to_string(), |s| s.to_string()))) {
        Ok(text) => report(r#"drain(20000, 60, 4000, 10000).map_or("None".to_string(), |s| s.to_string())"#, &text, r#""100""#),
        Err(_) => report(r#"drain(20000, 60, 4000, 10000).map_or("None".to_string(), |s| s.to_string())"#, "a panic", r#""100""#),
    }
}
