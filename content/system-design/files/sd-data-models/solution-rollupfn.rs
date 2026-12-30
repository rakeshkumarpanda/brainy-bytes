// 3.2 Choosing a data model
// Assignment: A rollup that can be summed again. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-rollupfn.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Window = (i64, i64, i64, i64); // count, low, high, total

/// Every point is a pair of time and value.
fn rollup(points: &[(i64, i64)], seconds: i64) -> BTreeMap<i64, Window> {
    let mut windows = BTreeMap::new();
    for &(time, value) in points {
        let window = windows.entry(time / seconds * seconds).or_insert((0, value, value, 0));
        let (count, low, high, total) = *window;
        *window = (count + 1, value.min(low), value.max(high), total + value);
    }
    windows
}

fn average(windows: &BTreeMap<i64, Window>) -> Option<f64> {
    if windows.is_empty() {
        return None;
    }
    let count: i64 = windows.values().map(|w| w.0).sum();
    let total: i64 = windows.values().map(|w| w.3).sum();
    Some((total as f64 / count as f64 * 100.0).round() / 100.0)
}

/// Writes the average as text for the tests.
fn show(value: Option<f64>) -> String {
    value.map_or("None".to_string(), |v| v.to_string())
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
    match std::panic::catch_unwind(|| format!("{:?}", rollup(&[(0, 10), (30, 20), (75, 60)], 60))) {
        Ok(text) => report(r#"rollup(&[(0, 10), (30, 20), (75, 60)], 60)"#, &text, r#"{0: (2, 10, 20, 30), 60: (1, 60, 60, 60)}"#),
        Err(_) => report(r#"rollup(&[(0, 10), (30, 20), (75, 60)], 60)"#, "a panic", r#"{0: (2, 10, 20, 30), 60: (1, 60, 60, 60)}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(average(&rollup(&[(0, 10), (30, 20), (75, 60)], 60))))) {
        Ok(text) => report(r#"show(average(&rollup(&[(0, 10), (30, 20), (75, 60)], 60)))"#, &text, r#""30""#),
        Err(_) => report(r#"show(average(&rollup(&[(0, 10), (30, 20), (75, 60)], 60)))"#, "a panic", r#""30""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(average(&rollup(&[(5, 1), (6, 2), (7, 3), (100, 10)], 10))))) {
        Ok(text) => report(r#"show(average(&rollup(&[(5, 1), (6, 2), (7, 3), (100, 10)], 10)))"#, &text, r#""4""#),
        Err(_) => report(r#"show(average(&rollup(&[(5, 1), (6, 2), (7, 3), (100, 10)], 10)))"#, "a panic", r#""4""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(average(&BTreeMap::new())))) {
        Ok(text) => report(r#"show(average(&BTreeMap::new()))"#, &text, r#""None""#),
        Err(_) => report(r#"show(average(&BTreeMap::new()))"#, "a panic", r#""None""#),
    }
}
