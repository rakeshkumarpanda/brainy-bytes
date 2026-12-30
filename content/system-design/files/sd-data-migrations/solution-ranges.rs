// 7.4 Changing data while the system runs
// Assignment: Find the rows that differ. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-ranges.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

type Table = HashMap<u32, String>;

/// The tests use this short way to write a table.
fn table(rows: &[(u32, &str)]) -> Table {
    rows.iter().map(|(n, value)| (*n, value.to_string())).collect()
}

/// The last test uses this: the rows from 0 up to end, without one of them.
fn numbered(end: u32, without: Option<u32>) -> Table {
    (0..end).filter(|n| Some(*n) != without).map(|n| (n, format!("row {n}"))).collect()
}

fn differing(old: &Table, new: &Table, low: u32, high: u32) -> (Vec<u32>, u32) {
    if (low..high).all(|n| old.get(&n) == new.get(&n)) {
        return (vec![], 1);
    }
    if high - low == 1 {
        return (vec![low], 1);
    }
    let middle = (low + high) / 2;
    let (mut ids, a) = differing(old, new, low, middle);
    let (right, b) = differing(old, new, middle, high);
    ids.extend(right);
    (ids, a + b + 1)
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
    match std::panic::catch_unwind(|| format!("{:?}", differing(&table(&[(1, "a")]), &table(&[(1, "a")]), 0, 8))) {
        Ok(text) => report(r#"differing(&table(&[(1, "a")]), &table(&[(1, "a")]), 0, 8)"#, &text, r#"([], 1)"#),
        Err(_) => report(r#"differing(&table(&[(1, "a")]), &table(&[(1, "a")]), 0, 8)"#, "a panic", r#"([], 1)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", differing(&table(&[(1, "a")]), &table(&[(1, "b")]), 0, 8))) {
        Ok(text) => report(r#"differing(&table(&[(1, "a")]), &table(&[(1, "b")]), 0, 8)"#, &text, r#"([1], 7)"#),
        Err(_) => report(r#"differing(&table(&[(1, "a")]), &table(&[(1, "b")]), 0, 8)"#, "a panic", r#"([1], 7)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", differing(&table(&[]), &table(&[(5, "x"), (6, "y")]), 0, 8))) {
        Ok(text) => report(r#"differing(&table(&[]), &table(&[(5, "x"), (6, "y")]), 0, 8)"#, &text, r#"([5, 6], 9)"#),
        Err(_) => report(r#"differing(&table(&[]), &table(&[(5, "x"), (6, "y")]), 0, 8)"#, "a panic", r#"([5, 6], 9)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", differing(&table(&[(3, "a")]), &table(&[]), 3, 4))) {
        Ok(text) => report(r#"differing(&table(&[(3, "a")]), &table(&[]), 3, 4)"#, &text, r#"([3], 1)"#),
        Err(_) => report(r#"differing(&table(&[(3, "a")]), &table(&[]), 3, 4)"#, "a panic", r#"([3], 1)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", differing(&numbered(1024, None), &numbered(1024, Some(700)), 0, 1024))) {
        Ok(text) => report(r#"differing(&numbered(1024, None), &numbered(1024, Some(700)), 0, 1024)"#, &text, r#"([700], 21)"#),
        Err(_) => report(r#"differing(&numbered(1024, None), &numbered(1024, Some(700)), 0, 1024)"#, "a panic", r#"([700], 21)"#),
    }
}
