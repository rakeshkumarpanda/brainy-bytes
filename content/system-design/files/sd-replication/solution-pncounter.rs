// 3.5 Replication
// Assignment: A counter that can be merged. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-pncounter.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Counts = BTreeMap<&'static str, i32>;
type State = (Counts, Counts); // plus and minus

fn change(state: &State, me: &'static str, n: i32) -> State {
    let (mut plus, mut minus) = state.clone();
    let side = if n >= 0 { &mut plus } else { &mut minus };
    if n != 0 {
        *side.entry(me).or_insert(0) += n.abs();
    }
    (plus, minus)
}

fn larger(x: &Counts, y: &Counts) -> Counts {
    let mut all = x.clone();
    for (&device, &n) in y {
        let mine = all.entry(device).or_insert(0);
        *mine = n.max(*mine);
    }
    all
}

fn merge(a: &State, b: &State) -> State {
    (larger(&a.0, &b.0), larger(&a.1, &b.1))
}

fn value(state: &State) -> i32 {
    state.0.values().sum::<i32>() - state.1.values().sum::<i32>()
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
