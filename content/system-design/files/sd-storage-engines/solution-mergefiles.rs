// 3.3 Logs, LSM trees and B-trees
// Assignment: Merge sorted files. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-mergefiles.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Entry = (u32, Option<&'static str>); // key and value, None is a tombstone

/// Writes the entries as text for the tests, for example [(1, a), (2, None)].
fn show(entries: Vec<Entry>) -> String {
    let texts: Vec<String> = entries.iter().map(|(key, value)| format!("({key}, {})", value.unwrap_or("None"))).collect();
    format!("[{}]", texts.join(", "))
}

fn merge_files(files: &[Vec<Entry>], last: bool) -> Vec<Entry> {
    // a BTreeMap is sorted by the key, and a later entry overwrites an earlier one
    let newest: BTreeMap<_, _> = files.iter().rev().flatten().copied().collect();
    newest.into_iter().filter(|(_, value)| !last || value.is_some()).collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", show(merge_files(&[vec![(1, Some("new")), (3, Some("c"))], vec![(1, Some("old")), (2, Some("b"))]], true)))) {
        Ok(text) => report(r#"show(merge_files(&[vec![(1, Some("new")), (3, Some("c"))], vec![(1, Some("old")), (2, Some("b"))]], true))"#, &text, r#""[(1, new), (2, b), (3, c)]""#),
        Err(_) => report(r#"show(merge_files(&[vec![(1, Some("new")), (3, Some("c"))], vec![(1, Some("old")), (2, Some("b"))]], true))"#, "a panic", r#""[(1, new), (2, b), (3, c)]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(merge_files(&[vec![(2, None)], vec![(1, Some("a")), (2, Some("b"))]], true)))) {
        Ok(text) => report(r#"show(merge_files(&[vec![(2, None)], vec![(1, Some("a")), (2, Some("b"))]], true))"#, &text, r#""[(1, a)]""#),
        Err(_) => report(r#"show(merge_files(&[vec![(2, None)], vec![(1, Some("a")), (2, Some("b"))]], true))"#, "a panic", r#""[(1, a)]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(merge_files(&[vec![(2, None)], vec![(1, Some("a")), (2, Some("b"))]], false)))) {
        Ok(text) => report(r#"show(merge_files(&[vec![(2, None)], vec![(1, Some("a")), (2, Some("b"))]], false))"#, &text, r#""[(1, a), (2, None)]""#),
        Err(_) => report(r#"show(merge_files(&[vec![(2, None)], vec![(1, Some("a")), (2, Some("b"))]], false))"#, "a panic", r#""[(1, a), (2, None)]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(merge_files(&[vec![(5, Some("z"))], vec![(5, None)], vec![(5, Some("y"))]], true)))) {
        Ok(text) => report(r#"show(merge_files(&[vec![(5, Some("z"))], vec![(5, None)], vec![(5, Some("y"))]], true))"#, &text, r#""[(5, z)]""#),
        Err(_) => report(r#"show(merge_files(&[vec![(5, Some("z"))], vec![(5, None)], vec![(5, Some("y"))]], true))"#, "a panic", r#""[(5, z)]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(merge_files(&[], true)))) {
        Ok(text) => report(r#"show(merge_files(&[], true))"#, &text, r#""[]""#),
        Err(_) => report(r#"show(merge_files(&[], true))"#, "a panic", r#""[]""#),
    }
}
