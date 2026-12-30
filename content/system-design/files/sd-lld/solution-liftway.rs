// 8.14 The low level design round
// Assignment: Which floors does the lift visit?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-liftway.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeSet;

fn visits(floor: i32, calls: &[i32]) -> (Vec<i32>, i32) {
    let waiting: BTreeSet<i32> = calls.iter().copied().collect(); // sorted, and each floor once
    let below: Vec<i32> = waiting.range(..floor).rev().copied().collect();
    let above: Vec<i32> = waiting.range(floor + 1..).copied().collect();
    let down_first = match (below.first(), above.first()) {
        (Some(low), Some(high)) => floor - low <= high - floor,
        (low, _) => low.is_some(),
    };
    let here = waiting.contains(&floor).then_some(floor).into_iter();
    let (first, second) = if down_first { (below, above) } else { (above, below) };
    let order: Vec<i32> = here.chain(first).chain(second).collect();
    let (mut way, mut at) = (0, floor);
    for f in &order {
        way += (f - at).abs();
        at = *f;
    }
    (order, way)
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
    match std::panic::catch_unwind(|| format!("{:?}", visits(3, &[5, 2, 8, 1]))) {
        Ok(text) => report(r#"visits(3, &[5, 2, 8, 1])"#, &text, r#"([2, 1, 5, 8], 9)"#),
        Err(_) => report(r#"visits(3, &[5, 2, 8, 1])"#, "a panic", r#"([2, 1, 5, 8], 9)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", visits(4, &[7, 1, 5]))) {
        Ok(text) => report(r#"visits(4, &[7, 1, 5])"#, &text, r#"([5, 7, 1], 9)"#),
        Err(_) => report(r#"visits(4, &[7, 1, 5])"#, "a panic", r#"([5, 7, 1], 9)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", visits(5, &[6, 4, 5, 6]))) {
        Ok(text) => report(r#"visits(5, &[6, 4, 5, 6])"#, &text, r#"([5, 4, 6], 3)"#),
        Err(_) => report(r#"visits(5, &[6, 4, 5, 6])"#, "a panic", r#"([5, 4, 6], 3)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", visits(2, &[]))) {
        Ok(text) => report(r#"visits(2, &[])"#, &text, r#"([], 0)"#),
        Err(_) => report(r#"visits(2, &[])"#, "a panic", r#"([], 0)"#),
    }
}
