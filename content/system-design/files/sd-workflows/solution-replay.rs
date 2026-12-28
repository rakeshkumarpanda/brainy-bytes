// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: Replay a journal. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-replay.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

/// The journal goes from the number of a step to its name.
type Journal = BTreeMap<usize, &'static str>;

fn run(program: &[&'static str], mut journal: Journal, crash: Option<usize>) -> (Vec<&'static str>, Journal, &'static str) {
    let mut calls = vec![];
    for (nr, &name) in (1..).zip(program) {
        match journal.get(&nr) {
            Some(&old) if old == name => continue,
            Some(_) => return (calls, journal, "mismatch"),
            None => calls.push(name),
        }
        if crash == Some(nr) {
            return (calls, journal, "dead");
        }
        journal.insert(nr, name);
    }
    (calls, journal, "done")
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
    match std::panic::catch_unwind(|| format!("{:?}", run(&["a", "b"], Journal::new(), None))) {
        Ok(text) => report(r#"run(&["a", "b"], Journal::new(), None)"#, &text, r#"(["a", "b"], {1: "a", 2: "b"}, "done")"#),
        Err(_) => report(r#"run(&["a", "b"], Journal::new(), None)"#, "a panic", r#"(["a", "b"], {1: "a", 2: "b"}, "done")"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", run(&["a", "b", "c"], Journal::new(), Some(2)))) {
        Ok(text) => report(r#"run(&["a", "b", "c"], Journal::new(), Some(2))"#, &text, r#"(["a", "b"], {1: "a"}, "dead")"#),
        Err(_) => report(r#"run(&["a", "b", "c"], Journal::new(), Some(2))"#, "a panic", r#"(["a", "b"], {1: "a"}, "dead")"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", run(&["a", "b", "c"], Journal::from([(1, "a")]), None))) {
        Ok(text) => report(r#"run(&["a", "b", "c"], Journal::from([(1, "a")]), None)"#, &text, r#"(["b", "c"], {1: "a", 2: "b", 3: "c"}, "done")"#),
        Err(_) => report(r#"run(&["a", "b", "c"], Journal::from([(1, "a")]), None)"#, "a panic", r#"(["b", "c"], {1: "a", 2: "b", 3: "c"}, "done")"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", run(&["x", "a", "b"], Journal::from([(1, "a")]), None))) {
        Ok(text) => report(r#"run(&["x", "a", "b"], Journal::from([(1, "a")]), None)"#, &text, r#"([], {1: "a"}, "mismatch")"#),
        Err(_) => report(r#"run(&["x", "a", "b"], Journal::from([(1, "a")]), None)"#, "a panic", r#"([], {1: "a"}, "mismatch")"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", run(&["a", "b"], Journal::from([(1, "a"), (2, "b")]), Some(1)))) {
        Ok(text) => report(r#"run(&["a", "b"], Journal::from([(1, "a"), (2, "b")]), Some(1))"#, &text, r#"([], {1: "a", 2: "b"}, "done")"#),
        Err(_) => report(r#"run(&["a", "b"], Journal::from([(1, "a"), (2, "b")]), Some(1))"#, "a panic", r#"([], {1: "a", 2: "b"}, "done")"#),
    }
}
