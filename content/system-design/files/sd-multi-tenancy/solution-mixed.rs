// 6.5 Multi-tenancy: many customers on one system
// Assignment: Which keys mix customers?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-mixed.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::{BTreeSet, HashMap};

/// An entry of the log is (tenant, action, key).
fn mixed(log: &[(&str, &str, &'static str)]) -> Vec<&'static str> {
    let mut last = HashMap::new();
    let mut bad = BTreeSet::new(); // sorted, and each key once
    for &(tenant, action, key) in log {
        if action == "set" {
            last.insert(key, tenant);
        } else if last.get(key).is_some_and(|owner| *owner != tenant) {
            bad.insert(key);
        }
    }
    bad.into_iter().collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", mixed(&[("north", "set", "total"), ("south", "get", "total")]))) {
        Ok(text) => report(r#"mixed(&[("north", "set", "total"), ("south", "get", "total")])"#, &text, r#"["total"]"#),
        Err(_) => report(r#"mixed(&[("north", "set", "total"), ("south", "get", "total")])"#, "a panic", r#"["total"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", mixed(&[("north", "set", "n:total"), ("south", "set", "s:total"), ("north", "get", "n:total"), ("south", "get", "s:total")]))) {
        Ok(text) => report(r#"mixed(&[("north", "set", "n:total"), ("south", "set", "s:total"), ("north", "get", "n:total"), ("south", "get", "s:total")])"#, &text, r#"[]"#),
        Err(_) => report(r#"mixed(&[("north", "set", "n:total"), ("south", "set", "s:total"), ("north", "get", "n:total"), ("south", "get", "s:total")])"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", mixed(&[("north", "set", "a"), ("south", "set", "a"), ("south", "get", "a")]))) {
        Ok(text) => report(r#"mixed(&[("north", "set", "a"), ("south", "set", "a"), ("south", "get", "a")])"#, &text, r#"[]"#),
        Err(_) => report(r#"mixed(&[("north", "set", "a"), ("south", "set", "a"), ("south", "get", "a")])"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", mixed(&[("north", "set", "b"), ("south", "set", "b"), ("north", "get", "b"), ("south", "get", "c"), ("x", "set", "a"), ("y", "get", "a"), ("y", "get", "a")]))) {
        Ok(text) => report(r#"mixed(&[("north", "set", "b"), ("south", "set", "b"), ("north", "get", "b"), ("south", "get", "c"), ("x", "set", "a"), ("y", "get", "a"), ("y", "get", "a")])"#, &text, r#"["a", "b"]"#),
        Err(_) => report(r#"mixed(&[("north", "set", "b"), ("south", "set", "b"), ("north", "get", "b"), ("south", "get", "c"), ("x", "set", "a"), ("y", "get", "a"), ("y", "get", "a")])"#, "a panic", r#"["a", "b"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", mixed(&[]))) {
        Ok(text) => report(r#"mixed(&[])"#, &text, r#"[]"#),
        Err(_) => report(r#"mixed(&[])"#, "a panic", r#"[]"#),
    }
}
