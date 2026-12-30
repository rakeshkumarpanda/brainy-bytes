// 2.5 Queues and async work
// Assignment: When is the backlog gone. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-drain.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn drain(arrivals: &[u32], capacity: u32) -> (u32, u32) {
    // your code here
    (0, 0)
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
    match std::panic::catch_unwind(|| format!("{:?}", drain(&[40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100))) {
        Ok(text) => report(r#"drain(&[40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100)"#, &text, r#"(300, 7)"#),
        Err(_) => report(r#"drain(&[40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100)"#, "a panic", r#"(300, 7)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", drain(&[10, 10], 10))) {
        Ok(text) => report(r#"drain(&[10, 10], 10)"#, &text, r#"(0, 0)"#),
        Err(_) => report(r#"drain(&[10, 10], 10)"#, "a panic", r#"(0, 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", drain(&[5, 5, 5], 4))) {
        Ok(text) => report(r#"drain(&[5, 5, 5], 4)"#, &text, r#"(3, 3)"#),
        Err(_) => report(r#"drain(&[5, 5, 5], 4)"#, "a panic", r#"(3, 3)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", drain(&[], 5))) {
        Ok(text) => report(r#"drain(&[], 5)"#, &text, r#"(0, 0)"#),
        Err(_) => report(r#"drain(&[], 5)"#, "a panic", r#"(0, 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", drain(&[2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4))) {
        Ok(text) => report(r#"drain(&[2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4)"#, &text, r#"(15, 7)"#),
        Err(_) => report(r#"drain(&[2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4)"#, "a panic", r#"(15, 7)"#),
    }
}
