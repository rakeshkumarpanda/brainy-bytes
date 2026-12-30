// 4.2 Time, order and unique ids
// Assignment: Throw away only what is really old. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-siblings.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

type Clock = HashMap<&'static str, u32>;

/// No number of a is larger than the one of b. A name that is not in b counts as 0.
fn at_most(a: &Clock, b: &Clock) -> bool {
    a.iter().all(|(name, n)| n <= b.get(name).unwrap_or(&0))
}

fn relation(a: &Clock, b: &Clock) -> &'static str {
    match (at_most(a, b), at_most(b, a)) {
        (true, true) => "equal",
        (true, false) => "before",
        (false, true) => "after",
        (false, false) => "concurrent",
    }
}

fn keep(versions: &[(Clock, &'static str)]) -> Vec<&'static str> {
    let mut good = vec![];
    for (i, (clock, value)) in versions.iter().enumerate() {
        let older = versions.iter().any(|(other, _)| relation(clock, other) == "before");
        let twin = versions[..i].iter().any(|(other, _)| relation(clock, other) == "equal");
        if !older && !twin {
            good.push(*value);
        }
    }
    good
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
    match std::panic::catch_unwind(|| format!("{:?}", relation(&Clock::from([("p", 1)]), &Clock::from([("p", 2)])))) {
        Ok(text) => report(r#"relation(&Clock::from([("p", 1)]), &Clock::from([("p", 2)]))"#, &text, r#""before""#),
        Err(_) => report(r#"relation(&Clock::from([("p", 1)]), &Clock::from([("p", 2)]))"#, "a panic", r#""before""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", relation(&Clock::from([("p", 2)]), &Clock::from([("p", 1), ("l", 1)])))) {
        Ok(text) => report(r#"relation(&Clock::from([("p", 2)]), &Clock::from([("p", 1), ("l", 1)]))"#, &text, r#""concurrent""#),
        Err(_) => report(r#"relation(&Clock::from([("p", 2)]), &Clock::from([("p", 1), ("l", 1)]))"#, "a panic", r#""concurrent""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", relation(&Clock::from([("p", 1), ("l", 0)]), &Clock::from([("p", 1)])))) {
        Ok(text) => report(r#"relation(&Clock::from([("p", 1), ("l", 0)]), &Clock::from([("p", 1)]))"#, &text, r#""equal""#),
        Err(_) => report(r#"relation(&Clock::from([("p", 1), ("l", 0)]), &Clock::from([("p", 1)]))"#, "a panic", r#""equal""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", keep(&[(Clock::from([("p", 1)]), "milk"), (Clock::from([("p", 2)]), "tea"), (Clock::from([("p", 1), ("l", 1)]), "rice")]))) {
        Ok(text) => report(r#"keep(&[(Clock::from([("p", 1)]), "milk"), (Clock::from([("p", 2)]), "tea"), (Clock::from([("p", 1), ("l", 1)]), "rice")])"#, &text, r#"["tea", "rice"]"#),
        Err(_) => report(r#"keep(&[(Clock::from([("p", 1)]), "milk"), (Clock::from([("p", 2)]), "tea"), (Clock::from([("p", 1), ("l", 1)]), "rice")])"#, "a panic", r#"["tea", "rice"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", keep(&[(Clock::from([("p", 2), ("l", 1)]), "all"), (Clock::from([("p", 2)]), "tea"), (Clock::from([("p", 1), ("l", 1)]), "rice")]))) {
        Ok(text) => report(r#"keep(&[(Clock::from([("p", 2), ("l", 1)]), "all"), (Clock::from([("p", 2)]), "tea"), (Clock::from([("p", 1), ("l", 1)]), "rice")])"#, &text, r#"["all"]"#),
        Err(_) => report(r#"keep(&[(Clock::from([("p", 2), ("l", 1)]), "all"), (Clock::from([("p", 2)]), "tea"), (Clock::from([("p", 1), ("l", 1)]), "rice")])"#, "a panic", r#"["all"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", keep(&[(Clock::from([("p", 1)]), "a"), (Clock::from([("p", 1)]), "b")]))) {
        Ok(text) => report(r#"keep(&[(Clock::from([("p", 1)]), "a"), (Clock::from([("p", 1)]), "b")])"#, &text, r#"["a"]"#),
        Err(_) => report(r#"keep(&[(Clock::from([("p", 1)]), "a"), (Clock::from([("p", 1)]), "b")])"#, "a panic", r#"["a"]"#),
    }
}
