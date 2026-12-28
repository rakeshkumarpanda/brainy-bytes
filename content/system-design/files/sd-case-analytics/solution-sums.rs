// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Assignment: Sums with late and repeated clicks. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-sums.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::{BTreeMap, HashSet};

type Counts = BTreeMap<u32, u32>; // minute -> clicks

/// clicks: id, happened, arrived
fn sums(clicks: &[(&str, u32, u32)], wait: u32) -> (Counts, Counts) {
    let (mut live, mut late) = (Counts::new(), Counts::new());
    let mut seen = HashSet::new();
    for &(id, happened, arrived) in clicks {
        if !seen.insert(id) {
            continue; // insert says false if the id was there already
        }
        let minute = happened / 60;
        let counts = if arrived <= (minute + 1) * 60 + wait { &mut live } else { &mut late };
        *counts.entry(minute).or_insert(0) += 1;
    }
    (live, late)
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
    match std::panic::catch_unwind(|| format!("{:?}", sums(&[("a", 5, 7), ("b", 50, 66), ("b", 50, 68), ("c", 62, 63), ("d", 58, 95)], 10))) {
        Ok(text) => report(r#"sums(&[("a", 5, 7), ("b", 50, 66), ("b", 50, 68), ("c", 62, 63), ("d", 58, 95)], 10)"#, &text, r#"({0: 2, 1: 1}, {0: 1})"#),
        Err(_) => report(r#"sums(&[("a", 5, 7), ("b", 50, 66), ("b", 50, 68), ("c", 62, 63), ("d", 58, 95)], 10)"#, "a panic", r#"({0: 2, 1: 1}, {0: 1})"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", sums(&[("a", 59, 70), ("b", 59, 71)], 10))) {
        Ok(text) => report(r#"sums(&[("a", 59, 70), ("b", 59, 71)], 10)"#, &text, r#"({0: 1}, {0: 1})"#),
        Err(_) => report(r#"sums(&[("a", 59, 70), ("b", 59, 71)], 10)"#, "a panic", r#"({0: 1}, {0: 1})"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", sums(&[("a", 1, 200), ("a", 1, 201)], 0))) {
        Ok(text) => report(r#"sums(&[("a", 1, 200), ("a", 1, 201)], 0)"#, &text, r#"({}, {0: 1})"#),
        Err(_) => report(r#"sums(&[("a", 1, 200), ("a", 1, 201)], 0)"#, "a panic", r#"({}, {0: 1})"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", sums(&[], 10))) {
        Ok(text) => report(r#"sums(&[], 10)"#, &text, r#"({}, {})"#),
        Err(_) => report(r#"sums(&[], 10)"#, "a panic", r#"({}, {})"#),
    }
}
