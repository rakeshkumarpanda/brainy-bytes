// 8.8 Design video streaming and file sync
// Assignment: The decision of a sync program. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-decide.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Folder = BTreeMap<&'static str, &'static str>; // path -> content

fn decide(laptop: Folder, base: Folder, server: Folder) -> BTreeMap<&'static str, &'static str> {
    // your code here. get gives None for a path that is not there
    BTreeMap::new()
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
    match std::panic::catch_unwind(|| format!("{:?}", decide([("a", "1")].into(), [("a", "1")].into(), [].into()))) {
        Ok(text) => report(r#"decide([("a", "1")].into(), [("a", "1")].into(), [].into())"#, &text, r#"{"a": "delete on laptop"}"#),
        Err(_) => report(r#"decide([("a", "1")].into(), [("a", "1")].into(), [].into())"#, "a panic", r#"{"a": "delete on laptop"}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide([("a", "1")].into(), [].into(), [].into()))) {
        Ok(text) => report(r#"decide([("a", "1")].into(), [].into(), [].into())"#, &text, r#"{"a": "up"}"#),
        Err(_) => report(r#"decide([("a", "1")].into(), [].into(), [].into())"#, "a panic", r#"{"a": "up"}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide([("a", "2"), ("b", "x")].into(), [("a", "1"), ("b", "x")].into(), [("a", "3"), ("b", "y")].into()))) {
        Ok(text) => report(r#"decide([("a", "2"), ("b", "x")].into(), [("a", "1"), ("b", "x")].into(), [("a", "3"), ("b", "y")].into())"#, &text, r#"{"a": "conflict", "b": "down"}"#),
        Err(_) => report(r#"decide([("a", "2"), ("b", "x")].into(), [("a", "1"), ("b", "x")].into(), [("a", "3"), ("b", "y")].into())"#, "a panic", r#"{"a": "conflict", "b": "down"}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide([].into(), [("a", "1"), ("c", "1")].into(), [("a", "2"), ("c", "1")].into()))) {
        Ok(text) => report(r#"decide([].into(), [("a", "1"), ("c", "1")].into(), [("a", "2"), ("c", "1")].into())"#, &text, r#"{"a": "down", "c": "delete on server"}"#),
        Err(_) => report(r#"decide([].into(), [("a", "1"), ("c", "1")].into(), [("a", "2"), ("c", "1")].into())"#, "a panic", r#"{"a": "down", "c": "delete on server"}"#),
    }
}
