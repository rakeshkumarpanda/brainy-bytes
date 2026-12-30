// 2.4 Object and blob storage
// Assignment: Find orphans and broken rows. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-cleaner.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

// A BTreeMap keeps its keys sorted. A row is (state, time). Return (remove, report).
fn audit(rows: &BTreeMap<&str, (&str, i32)>, objects: &BTreeMap<&str, i32>, now: i32) -> (Vec<String>, Vec<String>) {
    let mut remove = Vec::new();
    for (&key, &written) in objects {
        let useless = match rows.get(key) {
            Some((state, _)) => *state == "deleted",
            None => now - written > 24,
        };
        if useless {
            remove.push(key.to_string());
        }
    }
    let mut report = Vec::new();
    for (&key, &(state, _)) in rows {
        if state == "ready" && !objects.contains_key(key) {
            report.push(key.to_string());
        }
    }
    (remove, report)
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
    match std::panic::catch_unwind(|| format!("{:?}", audit(&BTreeMap::from([("a", ("ready", 0)), ("b", ("ready", 0))]), &BTreeMap::from([("a", 1)]), 50))) {
        Ok(text) => report(r#"audit(&BTreeMap::from([("a", ("ready", 0)), ("b", ("ready", 0))]), &BTreeMap::from([("a", 1)]), 50)"#, &text, r#"([], ["b"])"#),
        Err(_) => report(r#"audit(&BTreeMap::from([("a", ("ready", 0)), ("b", ("ready", 0))]), &BTreeMap::from([("a", 1)]), 50)"#, "a panic", r#"([], ["b"])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", audit(&BTreeMap::new(), &BTreeMap::from([("x", 10), ("y", 40)]), 50))) {
        Ok(text) => report(r#"audit(&BTreeMap::new(), &BTreeMap::from([("x", 10), ("y", 40)]), 50)"#, &text, r#"(["x"], [])"#),
        Err(_) => report(r#"audit(&BTreeMap::new(), &BTreeMap::from([("x", 10), ("y", 40)]), 50)"#, "a panic", r#"(["x"], [])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", audit(&BTreeMap::from([("d", ("deleted", 45))]), &BTreeMap::from([("d", 1)]), 50))) {
        Ok(text) => report(r#"audit(&BTreeMap::from([("d", ("deleted", 45))]), &BTreeMap::from([("d", 1)]), 50)"#, &text, r#"(["d"], [])"#),
        Err(_) => report(r#"audit(&BTreeMap::from([("d", ("deleted", 45))]), &BTreeMap::from([("d", 1)]), 50)"#, "a panic", r#"(["d"], [])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", audit(&BTreeMap::from([("w", ("waiting", 49))]), &BTreeMap::new(), 50))) {
        Ok(text) => report(r#"audit(&BTreeMap::from([("w", ("waiting", 49))]), &BTreeMap::new(), 50)"#, &text, r#"([], [])"#),
        Err(_) => report(r#"audit(&BTreeMap::from([("w", ("waiting", 49))]), &BTreeMap::new(), 50)"#, "a panic", r#"([], [])"#),
    }
}
