// 7.2 SLOs, incidents and postmortems
// Assignment: Refuse the old plan. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-plans.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeSet;

enum Action {
    Set,
    Clean,
}
use Action::{Clean, Set};

fn apply(writes: &[(u32, Action)]) -> (u32, Vec<u32>) {
    let mut active = 0;
    let mut known = BTreeSet::new(); // a BTreeSet keeps its numbers sorted
    let mut deleted = BTreeSet::new();
    for (plan, action) in writes {
        match action {
            Set => {
                known.insert(*plan);
                active = active.max(*plan);
            }
            Clean => {
                deleted.extend(known.iter().filter(|p| *p < plan && **p != active));
                known.retain(|p| p >= plan || *p == active);
            }
        }
    }
    (active, deleted.into_iter().collect())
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
    match std::panic::catch_unwind(|| format!("{:?}", apply(&[(1, Set), (4, Set), (2, Set), (4, Clean)]))) {
        Ok(text) => report(r#"apply(&[(1, Set), (4, Set), (2, Set), (4, Clean)])"#, &text, r#"(4, [1, 2])"#),
        Err(_) => report(r#"apply(&[(1, Set), (4, Set), (2, Set), (4, Clean)])"#, "a panic", r#"(4, [1, 2])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", apply(&[(1, Set), (3, Clean)]))) {
        Ok(text) => report(r#"apply(&[(1, Set), (3, Clean)])"#, &text, r#"(1, [])"#),
        Err(_) => report(r#"apply(&[(1, Set), (3, Clean)])"#, "a panic", r#"(1, [])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", apply(&[(2, Set), (1, Set)]))) {
        Ok(text) => report(r#"apply(&[(2, Set), (1, Set)])"#, &text, r#"(2, [])"#),
        Err(_) => report(r#"apply(&[(2, Set), (1, Set)])"#, "a panic", r#"(2, [])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", apply(&[]))) {
        Ok(text) => report(r#"apply(&[])"#, &text, r#"(0, [])"#),
        Err(_) => report(r#"apply(&[])"#, "a panic", r#"(0, [])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", apply(&[(1, Set), (2, Set), (3, Set), (3, Clean), (5, Set), (5, Clean)]))) {
        Ok(text) => report(r#"apply(&[(1, Set), (2, Set), (3, Set), (3, Clean), (5, Set), (5, Clean)])"#, &text, r#"(5, [1, 2, 3])"#),
        Err(_) => report(r#"apply(&[(1, Set), (2, Set), (3, Set), (3, Clean), (5, Set), (5, Clean)])"#, "a panic", r#"(5, [1, 2, 3])"#),
    }
}
