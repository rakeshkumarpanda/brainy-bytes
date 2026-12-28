// 8.16 Mock interviews and the final exam
// Assignment: Close the month. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-month.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::{BTreeMap, HashSet};

/// Id, customer, month of use, calls, days late.
type Report = (&'static str, &'static str, u32, u32, u32);

/// Returns rows of customer, month of the bill and sum of calls.
fn bills(reports: &[Report], wait: u32) -> Vec<(&'static str, u32, u32)> {
    let mut seen = HashSet::new();
    let mut sums = BTreeMap::new(); // a BTreeMap is always sorted by its key
    for &(id, customer, month, calls, late) in reports {
        if !seen.insert(id) {
            continue;
        }
        let month = if late <= wait { month } else { month + 1 };
        *sums.entry((customer, month)).or_insert(0) += calls;
    }
    sums.into_iter().map(|((customer, month), calls)| (customer, month, calls)).collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", bills(&[("a", "Kaya", 3, 500, 0), ("a", "Kaya", 3, 500, 1), ("b", "Kaya", 3, 200, 9)], 3))) {
        Ok(text) => report(r#"bills(&[("a", "Kaya", 3, 500, 0), ("a", "Kaya", 3, 500, 1), ("b", "Kaya", 3, 200, 9)], 3)"#, &text, r#"[("Kaya", 3, 500), ("Kaya", 4, 200)]"#),
        Err(_) => report(r#"bills(&[("a", "Kaya", 3, 500, 0), ("a", "Kaya", 3, 500, 1), ("b", "Kaya", 3, 200, 9)], 3)"#, "a panic", r#"[("Kaya", 3, 500), ("Kaya", 4, 200)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", bills(&[("a", "Kaya", 3, 500, 2), ("b", "Ortiz", 3, 100, 0), ("c", "Kaya", 4, 50, 0)], 3))) {
        Ok(text) => report(r#"bills(&[("a", "Kaya", 3, 500, 2), ("b", "Ortiz", 3, 100, 0), ("c", "Kaya", 4, 50, 0)], 3)"#, &text, r#"[("Kaya", 3, 500), ("Kaya", 4, 50), ("Ortiz", 3, 100)]"#),
        Err(_) => report(r#"bills(&[("a", "Kaya", 3, 500, 2), ("b", "Ortiz", 3, 100, 0), ("c", "Kaya", 4, 50, 0)], 3)"#, "a panic", r#"[("Kaya", 3, 500), ("Kaya", 4, 50), ("Ortiz", 3, 100)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", bills(&[("a", "Kaya", 3, 500, 5), ("b", "Kaya", 4, 70, 0)], 0))) {
        Ok(text) => report(r#"bills(&[("a", "Kaya", 3, 500, 5), ("b", "Kaya", 4, 70, 0)], 0)"#, &text, r#"[("Kaya", 4, 570)]"#),
        Err(_) => report(r#"bills(&[("a", "Kaya", 3, 500, 5), ("b", "Kaya", 4, 70, 0)], 0)"#, "a panic", r#"[("Kaya", 4, 570)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", bills(&[], 3))) {
        Ok(text) => report(r#"bills(&[], 3)"#, &text, r#"[]"#),
        Err(_) => report(r#"bills(&[], 3)"#, "a panic", r#"[]"#),
    }
}
