// 2.5 Queues and async work
// Assignment: Play a queue with a visibility timeout. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-visible.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn deliveries(job: u32, timeout: u32, crashes: &[Option<u32>]) -> u32 {
    // your code here. None in crashes means that this worker never crashes
    0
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
