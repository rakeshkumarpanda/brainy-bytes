// 3.3 Logs, LSM trees and B-trees
// Assignment: Recovery from the log. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-recoverlog.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::{BTreeMap, HashSet};

type Pages = BTreeMap<&'static str, i32>;

#[derive(PartialEq)]
enum Entry {
    Set { tx: u32, page: &'static str, value: i32 },
    Commit(u32),
    Damaged,
}
use Entry::{Commit, Damaged};

fn set(tx: u32, page: &'static str, value: i32) -> Entry {
    Entry::Set { tx, page, value }
}

fn recover(disk: &Pages, log: &[Entry]) -> Pages {
    // nothing after a damaged entry can be trusted
    let whole = || log.iter().take_while(|entry| **entry != Damaged);
    let done: HashSet<u32> = whole().filter_map(|entry| if let Commit(tx) = entry { Some(*tx) } else { None }).collect();
    let mut pages = disk.clone();
    for entry in whole() {
        if let Entry::Set { tx, page, value } = entry
            && done.contains(tx)
        {
            pages.insert(*page, *value);
        }
    }
    pages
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
    match std::panic::catch_unwind(|| format!("{:?}", recover(&Pages::from([("a", 5), ("b", 3)]), &[set(1, "a", 4), set(1, "b", 4), Commit(1)]))) {
        Ok(text) => report(r#"recover(&Pages::from([("a", 5), ("b", 3)]), &[set(1, "a", 4), set(1, "b", 4), Commit(1)])"#, &text, r#"{"a": 4, "b": 4}"#),
        Err(_) => report(r#"recover(&Pages::from([("a", 5), ("b", 3)]), &[set(1, "a", 4), set(1, "b", 4), Commit(1)])"#, "a panic", r#"{"a": 4, "b": 4}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", recover(&Pages::from([("a", 4), ("b", 3)]), &[set(1, "a", 4), set(1, "b", 4), Commit(1), set(2, "a", 1)]))) {
        Ok(text) => report(r#"recover(&Pages::from([("a", 4), ("b", 3)]), &[set(1, "a", 4), set(1, "b", 4), Commit(1), set(2, "a", 1)])"#, &text, r#"{"a": 4, "b": 4}"#),
        Err(_) => report(r#"recover(&Pages::from([("a", 4), ("b", 3)]), &[set(1, "a", 4), set(1, "b", 4), Commit(1), set(2, "a", 1)])"#, "a panic", r#"{"a": 4, "b": 4}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", recover(&Pages::from([("a", 5)]), &[set(1, "a", 4), Damaged]))) {
        Ok(text) => report(r#"recover(&Pages::from([("a", 5)]), &[set(1, "a", 4), Damaged])"#, &text, r#"{"a": 5}"#),
        Err(_) => report(r#"recover(&Pages::from([("a", 5)]), &[set(1, "a", 4), Damaged])"#, "a panic", r#"{"a": 5}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", recover(&Pages::from([("a", 0)]), &[set(1, "a", 7), set(2, "a", 9), Commit(2), Commit(1)]))) {
        Ok(text) => report(r#"recover(&Pages::from([("a", 0)]), &[set(1, "a", 7), set(2, "a", 9), Commit(2), Commit(1)])"#, &text, r#"{"a": 9}"#),
        Err(_) => report(r#"recover(&Pages::from([("a", 0)]), &[set(1, "a", 7), set(2, "a", 9), Commit(2), Commit(1)])"#, "a panic", r#"{"a": 9}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", recover(&Pages::from([("a", 5)]), &[set(1, "a", 4), Damaged, Commit(1)]))) {
        Ok(text) => report(r#"recover(&Pages::from([("a", 5)]), &[set(1, "a", 4), Damaged, Commit(1)])"#, &text, r#"{"a": 5}"#),
        Err(_) => report(r#"recover(&Pages::from([("a", 5)]), &[set(1, "a", 4), Damaged, Commit(1)])"#, "a panic", r#"{"a": 5}"#),
    }
}
