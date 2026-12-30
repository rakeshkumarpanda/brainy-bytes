// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: A memory that forgets in time. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-window.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// An event is a tuple of the minute, the id and the rupees.
fn total(events: &[(u32, &str, u32)], window: u32) -> u32 {
    // your code here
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
    match std::panic::catch_unwind(|| format!("{:?}", total(&[(0, "a", 10), (1, "a", 10)], 5))) {
        Ok(text) => report(r#"total(&[(0, "a", 10), (1, "a", 10)], 5)"#, &text, r#"10"#),
        Err(_) => report(r#"total(&[(0, "a", 10), (1, "a", 10)], 5)"#, "a panic", r#"10"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", total(&[(0, "a", 10), (5, "a", 10)], 5))) {
        Ok(text) => report(r#"total(&[(0, "a", 10), (5, "a", 10)], 5)"#, &text, r#"20"#),
        Err(_) => report(r#"total(&[(0, "a", 10), (5, "a", 10)], 5)"#, "a panic", r#"20"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", total(&[(0, "a", 10), (4, "a", 10), (6, "a", 10)], 5))) {
        Ok(text) => report(r#"total(&[(0, "a", 10), (4, "a", 10), (6, "a", 10)], 5)"#, &text, r#"20"#),
        Err(_) => report(r#"total(&[(0, "a", 10), (4, "a", 10), (6, "a", 10)], 5)"#, "a panic", r#"20"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", total(&[(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 10))) {
        Ok(text) => report(r#"total(&[(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 10)"#, &text, r#"45"#),
        Err(_) => report(r#"total(&[(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 10)"#, "a panic", r#"45"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", total(&[(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 20))) {
        Ok(text) => report(r#"total(&[(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 20)"#, &text, r#"35"#),
        Err(_) => report(r#"total(&[(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 20)"#, "a panic", r#"35"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", total(&[], 5))) {
        Ok(text) => report(r#"total(&[], 5)"#, &text, r#"0"#),
        Err(_) => report(r#"total(&[], 5)"#, "a panic", r#"0"#),
    }
}
