// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: Who has a green dot?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-online.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Sign = (u32, &'static str, &'static str); // second, person, device

fn online(signs: &[Sign], now: u32, patience: u32) -> Vec<(&'static str, usize)> {
    let mut last = BTreeMap::new(); // (person, device) -> last sign
    for &(second, person, device) in signs.iter().filter(|sign| sign.0 <= now) {
        let known = last.entry((person, device)).or_insert(second);
        *known = second.max(*known);
    }
    let mut count = BTreeMap::new(); // sorted by the name
    for ((person, _), second) in last {
        if now - second < patience {
            *count.entry(person).or_insert(0) += 1;
        }
    }
    count.into_iter().collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", online(&[(0, "asha", "phone"), (5, "asha", "laptop"), (5, "ben", "phone")], 10, 25))) {
        Ok(text) => report(r#"online(&[(0, "asha", "phone"), (5, "asha", "laptop"), (5, "ben", "phone")], 10, 25)"#, &text, r#"[("asha", 2), ("ben", 1)]"#),
        Err(_) => report(r#"online(&[(0, "asha", "phone"), (5, "asha", "laptop"), (5, "ben", "phone")], 10, 25)"#, "a panic", r#"[("asha", 2), ("ben", 1)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", online(&[(0, "asha", "phone"), (20, "asha", "laptop"), (5, "ben", "phone")], 30, 25))) {
        Ok(text) => report(r#"online(&[(0, "asha", "phone"), (20, "asha", "laptop"), (5, "ben", "phone")], 30, 25)"#, &text, r#"[("asha", 1)]"#),
        Err(_) => report(r#"online(&[(0, "asha", "phone"), (20, "asha", "laptop"), (5, "ben", "phone")], 30, 25)"#, "a panic", r#"[("asha", 1)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", online(&[(20, "ben", "phone"), (0, "ben", "phone")], 30, 25))) {
        Ok(text) => report(r#"online(&[(20, "ben", "phone"), (0, "ben", "phone")], 30, 25)"#, &text, r#"[("ben", 1)]"#),
        Err(_) => report(r#"online(&[(20, "ben", "phone"), (0, "ben", "phone")], 30, 25)"#, "a panic", r#"[("ben", 1)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", online(&[(50, "ben", "phone")], 30, 25))) {
        Ok(text) => report(r#"online(&[(50, "ben", "phone")], 30, 25)"#, &text, r#"[]"#),
        Err(_) => report(r#"online(&[(50, "ben", "phone")], 30, 25)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", online(&[], 30, 25))) {
        Ok(text) => report(r#"online(&[], 30, 25)"#, &text, r#"[]"#),
        Err(_) => report(r#"online(&[], 30, 25)"#, "a panic", r#"[]"#),
    }
}
