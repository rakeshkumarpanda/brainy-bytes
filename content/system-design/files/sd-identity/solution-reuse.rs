// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Assignment: Who holds the same refresh token?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-reuse.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::{HashMap, HashSet};

enum Event {
    Login(&'static str),
    Refresh(&'static str, &'static str), // the old token and the new one
}
use Event::{Login, Refresh};

fn replay(events: &[Event]) -> Vec<&'static str> {
    let mut family = HashMap::new(); // token -> the login it goes back to
    let (mut used, mut dead) = (HashSet::new(), HashSet::new());
    let mut out = vec![];
    for event in events {
        match *event {
            Login(token) => {
                family.insert(token, token);
            }
            Refresh(old, new) => out.push(match family.get(old).copied() {
                None => "unknown",
                Some(first) if dead.contains(first) => "dead",
                Some(first) if used.contains(old) => {
                    dead.insert(first);
                    "reuse"
                }
                Some(first) => {
                    used.insert(old);
                    family.insert(new, first);
                    "ok"
                }
            }),
        }
    }
    out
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
    match std::panic::catch_unwind(|| format!("{:?}", replay(&[Login("a"), Refresh("a", "b"), Refresh("b", "c")]))) {
        Ok(text) => report(r#"replay(&[Login("a"), Refresh("a", "b"), Refresh("b", "c")])"#, &text, r#"["ok", "ok"]"#),
        Err(_) => report(r#"replay(&[Login("a"), Refresh("a", "b"), Refresh("b", "c")])"#, "a panic", r#"["ok", "ok"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", replay(&[Login("a"), Refresh("a", "b"), Refresh("a", "x"), Refresh("b", "c")]))) {
        Ok(text) => report(r#"replay(&[Login("a"), Refresh("a", "b"), Refresh("a", "x"), Refresh("b", "c")])"#, &text, r#"["ok", "reuse", "dead"]"#),
        Err(_) => report(r#"replay(&[Login("a"), Refresh("a", "b"), Refresh("a", "x"), Refresh("b", "c")])"#, "a panic", r#"["ok", "reuse", "dead"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", replay(&[Login("a"), Login("k"), Refresh("a", "b"), Refresh("a", "x"), Refresh("k", "l"), Refresh("x", "y")]))) {
        Ok(text) => report(r#"replay(&[Login("a"), Login("k"), Refresh("a", "b"), Refresh("a", "x"), Refresh("k", "l"), Refresh("x", "y")])"#, &text, r#"["ok", "reuse", "ok", "unknown"]"#),
        Err(_) => report(r#"replay(&[Login("a"), Login("k"), Refresh("a", "b"), Refresh("a", "x"), Refresh("k", "l"), Refresh("x", "y")])"#, "a panic", r#"["ok", "reuse", "ok", "unknown"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", replay(&[Refresh("z", "q")]))) {
        Ok(text) => report(r#"replay(&[Refresh("z", "q")])"#, &text, r#"["unknown"]"#),
        Err(_) => report(r#"replay(&[Refresh("z", "q")])"#, "a panic", r#"["unknown"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", replay(&[]))) {
        Ok(text) => report(r#"replay(&[])"#, &text, r#"[]"#),
        Err(_) => report(r#"replay(&[])"#, "a panic", r#"[]"#),
    }
}
