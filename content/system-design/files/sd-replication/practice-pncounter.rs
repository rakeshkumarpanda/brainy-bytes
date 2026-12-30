// 3.5 Replication
// Assignment: A counter that can be merged. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-pncounter.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Counts = BTreeMap<&'static str, i32>;
type State = (Counts, Counts); // plus and minus

fn change(state: &State, me: &'static str, n: i32) -> State {
    // your code here
    state.clone()
}

fn merge(a: &State, b: &State) -> State {
    // your code here
    a.clone()
}

fn value(state: &State) -> i32 {
    // your code here
    0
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
    match std::panic::catch_unwind(|| format!("{:?}", value(&change(&State::default(), "a", 5)))) {
        Ok(text) => report(r#"value(&change(&State::default(), "a", 5))"#, &text, r#"5"#),
        Err(_) => report(r#"value(&change(&State::default(), "a", 5))"#, "a panic", r#"5"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", value(&change(&change(&State::default(), "a", 5), "a", -7)))) {
        Ok(text) => report(r#"value(&change(&change(&State::default(), "a", 5), "a", -7))"#, &text, r#"-2"#),
        Err(_) => report(r#"value(&change(&change(&State::default(), "a", 5), "a", -7))"#, "a panic", r#"-2"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", merge(&([("a", 5)].into(), [].into()), &([("a", 3), ("b", 2)].into(), [("a", 1)].into())))) {
        Ok(text) => report(r#"merge(&([("a", 5)].into(), [].into()), &([("a", 3), ("b", 2)].into(), [("a", 1)].into()))"#, &text, r#"({"a": 5, "b": 2}, {"a": 1})"#),
        Err(_) => report(r#"merge(&([("a", 5)].into(), [].into()), &([("a", 3), ("b", 2)].into(), [("a", 1)].into()))"#, "a panic", r#"({"a": 5, "b": 2}, {"a": 1})"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", value(&merge(&merge(&([("a", 5)].into(), [].into()), &([("b", 2)].into(), [("b", 1)].into())), &([("b", 2)].into(), [("b", 1)].into()))))) {
        Ok(text) => report(r#"value(&merge(&merge(&([("a", 5)].into(), [].into()), &([("b", 2)].into(), [("b", 1)].into())), &([("b", 2)].into(), [("b", 1)].into())))"#, &text, r#"6"#),
        Err(_) => report(r#"value(&merge(&merge(&([("a", 5)].into(), [].into()), &([("b", 2)].into(), [("b", 1)].into())), &([("b", 2)].into(), [("b", 1)].into())))"#, "a panic", r#"6"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", { let s: State = ([("a", 1)].into(), [].into()); change(&s, "a", 1); s })) {
        Ok(text) => report(r#"{ let s: State = ([("a", 1)].into(), [].into()); change(&s, "a", 1); s }"#, &text, r#"({"a": 1}, {})"#),
        Err(_) => report(r#"{ let s: State = ([("a", 1)].into(), [].into()); change(&s, "a", 1); s }"#, "a panic", r#"({"a": 1}, {})"#),
    }
}
