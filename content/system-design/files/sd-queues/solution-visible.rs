// 2.5 Queues and async work
// Assignment: Play a queue with a visibility timeout. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-visible.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn deliveries(job: u32, timeout: u32, crashes: &[Option<u32>]) -> u32 {
    let mut first_ack = u32::MAX; // no ack yet
    let mut count = 0;
    while count * timeout < first_ack {
        let start = count * timeout;
        let crash = crashes.get(count as usize).copied().flatten(); // None also after the end of the list
        count += 1;
        if crash.is_none_or(|second| second >= job) {
            first_ack = first_ack.min(start + job);
        }
    }
    count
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
    match std::panic::catch_unwind(|| format!("{:?}", deliveries(4, 6, &[]))) {
        Ok(text) => report(r#"deliveries(4, 6, &[])"#, &text, r#"1"#),
        Err(_) => report(r#"deliveries(4, 6, &[])"#, "a panic", r#"1"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliveries(4, 6, &[Some(2)]))) {
        Ok(text) => report(r#"deliveries(4, 6, &[Some(2)])"#, &text, r#"2"#),
        Err(_) => report(r#"deliveries(4, 6, &[Some(2)])"#, "a panic", r#"2"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliveries(9, 6, &[]))) {
        Ok(text) => report(r#"deliveries(9, 6, &[])"#, &text, r#"2"#),
        Err(_) => report(r#"deliveries(9, 6, &[])"#, "a panic", r#"2"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliveries(6, 6, &[None]))) {
        Ok(text) => report(r#"deliveries(6, 6, &[None])"#, &text, r#"1"#),
        Err(_) => report(r#"deliveries(6, 6, &[None])"#, "a panic", r#"1"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliveries(4, 6, &[Some(1), Some(3), Some(0)]))) {
        Ok(text) => report(r#"deliveries(4, 6, &[Some(1), Some(3), Some(0)])"#, &text, r#"4"#),
        Err(_) => report(r#"deliveries(4, 6, &[Some(1), Some(3), Some(0)])"#, "a panic", r#"4"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliveries(13, 6, &[]))) {
        Ok(text) => report(r#"deliveries(13, 6, &[])"#, &text, r#"3"#),
        Err(_) => report(r#"deliveries(13, 6, &[])"#, "a panic", r#"3"#),
    }
}
