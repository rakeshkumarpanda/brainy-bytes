// 8.11 Design a distributed key value store
// Assignment: Which versions survive. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-siblings.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeSet;

/// versions: the names behind a version, its value
fn survivors(versions: &[(&[&str], &'static str)]) -> Vec<&'static str> {
    // sets instead of lists, and the outer set throws away a version that came twice
    let sets: BTreeSet<(BTreeSet<&str>, &'static str)> =
        versions.iter().map(|(seen, value)| (seen.iter().copied().collect(), *value)).collect();
    let is_old = |seen: &BTreeSet<&str>| sets.iter().any(|(other, _)| seen.is_subset(other) && seen != other);
    let mut values: Vec<_> = sets.iter().filter(|(seen, _)| !is_old(seen)).map(|(_, value)| *value).collect();
    values.sort();
    values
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
    match std::panic::catch_unwind(|| format!("{:?}", survivors(&[(&["C1"], "tea"), (&["C1", "C2"], "tea milk"), (&["C1", "C3"], "tea salt")]))) {
        Ok(text) => report(r#"survivors(&[(&["C1"], "tea"), (&["C1", "C2"], "tea milk"), (&["C1", "C3"], "tea salt")])"#, &text, r#"["tea milk", "tea salt"]"#),
        Err(_) => report(r#"survivors(&[(&["C1"], "tea"), (&["C1", "C2"], "tea milk"), (&["C1", "C3"], "tea salt")])"#, "a panic", r#"["tea milk", "tea salt"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", survivors(&[(&["C1", "C2"], "tea milk"), (&["C1", "C2", "C3", "C4"], "all"), (&["C3", "C1"], "tea salt")]))) {
        Ok(text) => report(r#"survivors(&[(&["C1", "C2"], "tea milk"), (&["C1", "C2", "C3", "C4"], "all"), (&["C3", "C1"], "tea salt")])"#, &text, r#"["all"]"#),
        Err(_) => report(r#"survivors(&[(&["C1", "C2"], "tea milk"), (&["C1", "C2", "C3", "C4"], "all"), (&["C3", "C1"], "tea salt")])"#, "a panic", r#"["all"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", survivors(&[(&["A1"], "x"), (&["A1"], "x")]))) {
        Ok(text) => report(r#"survivors(&[(&["A1"], "x"), (&["A1"], "x")])"#, &text, r#"["x"]"#),
        Err(_) => report(r#"survivors(&[(&["A1"], "x"), (&["A1"], "x")])"#, "a panic", r#"["x"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", survivors(&[(&["A1"], "x"), (&["B1"], "a")]))) {
        Ok(text) => report(r#"survivors(&[(&["A1"], "x"), (&["B1"], "a")])"#, &text, r#"["a", "x"]"#),
        Err(_) => report(r#"survivors(&[(&["A1"], "x"), (&["B1"], "a")])"#, "a panic", r#"["a", "x"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", survivors(&[]))) {
        Ok(text) => report(r#"survivors(&[])"#, &text, r#"[]"#),
        Err(_) => report(r#"survivors(&[])"#, "a panic", r#"[]"#),
    }
}
