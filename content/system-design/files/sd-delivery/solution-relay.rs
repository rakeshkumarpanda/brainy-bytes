// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: The relay and its crashes. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-relay.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashSet;

/// Returns two lists: what is in the log, and what a reader with an inbox has handled.
fn carry(notes: &[u32], batch: usize, crashes: &[u32]) -> (Vec<u32>, Vec<u32>) {
    let (mut outbox, mut log, mut round) = (notes, vec![], 0);
    while !outbox.is_empty() {
        round += 1;
        let (some, rest) = outbox.split_at(batch.min(outbox.len()));
        log.extend_from_slice(some);
        if !crashes.contains(&round) {
            outbox = rest;
        }
    }
    let mut inbox = HashSet::new();
    let handled = log.iter().copied().filter(|event| inbox.insert(*event)).collect();
    (log, handled)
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
    match std::panic::catch_unwind(|| format!("{:?}", carry(&[1, 2, 3], 2, &[]))) {
        Ok(text) => report(r#"carry(&[1, 2, 3], 2, &[])"#, &text, r#"([1, 2, 3], [1, 2, 3])"#),
        Err(_) => report(r#"carry(&[1, 2, 3], 2, &[])"#, "a panic", r#"([1, 2, 3], [1, 2, 3])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", carry(&[1, 2, 3], 2, &[1]))) {
        Ok(text) => report(r#"carry(&[1, 2, 3], 2, &[1])"#, &text, r#"([1, 2, 1, 2, 3], [1, 2, 3])"#),
        Err(_) => report(r#"carry(&[1, 2, 3], 2, &[1])"#, "a panic", r#"([1, 2, 1, 2, 3], [1, 2, 3])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", carry(&[1, 2, 3], 3, &[1, 2]))) {
        Ok(text) => report(r#"carry(&[1, 2, 3], 3, &[1, 2])"#, &text, r#"([1, 2, 3, 1, 2, 3, 1, 2, 3], [1, 2, 3])"#),
        Err(_) => report(r#"carry(&[1, 2, 3], 3, &[1, 2])"#, "a panic", r#"([1, 2, 3, 1, 2, 3, 1, 2, 3], [1, 2, 3])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", carry(&[5, 6], 1, &[2]))) {
        Ok(text) => report(r#"carry(&[5, 6], 1, &[2])"#, &text, r#"([5, 6, 6], [5, 6])"#),
        Err(_) => report(r#"carry(&[5, 6], 1, &[2])"#, "a panic", r#"([5, 6, 6], [5, 6])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", carry(&[], 2, &[1]))) {
        Ok(text) => report(r#"carry(&[], 2, &[1])"#, &text, r#"([], [])"#),
        Err(_) => report(r#"carry(&[], 2, &[1])"#, "a panic", r#"([], [])"#),
    }
}
