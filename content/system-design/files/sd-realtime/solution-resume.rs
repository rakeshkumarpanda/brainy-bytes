// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: What does the returning client get?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-resume.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::fmt;

/// Either the texts that were missed, or the advice to load everything. The tests print it.
enum Answer {
    Missed(Vec<&'static str>),
    Load,
}
use Answer::{Load, Missed};

impl fmt::Debug for Answer {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Missed(texts) => write!(f, "{texts:?}"),
            Load => write!(f, "load"),
        }
    }
}

fn resume(memory: &[(u32, &'static str)], newest: u32, last: u32) -> Answer {
    let missed: Vec<_> = memory.iter().filter(|(number, _)| *number > last).map(|(_, text)| *text).collect();
    // there must be exactly this many. A client from the future gives None here
    match newest.checked_sub(last) {
        Some(needed) if missed.len() == needed as usize => Missed(missed),
        _ => Load,
    }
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
    match std::panic::catch_unwind(|| format!("{:?}", resume(&[(4, "d"), (5, "e")], 5, 3))) {
        Ok(text) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 3)"#, &text, r#"["d", "e"]"#),
        Err(_) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 3)"#, "a panic", r#"["d", "e"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", resume(&[(4, "d"), (5, "e")], 5, 5))) {
        Ok(text) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 5)"#, &text, r#"[]"#),
        Err(_) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 5)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", resume(&[(4, "d"), (5, "e")], 5, 2))) {
        Ok(text) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 2)"#, &text, r#"load"#),
        Err(_) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 2)"#, "a panic", r#"load"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", resume(&[(4, "d"), (5, "e")], 5, 9))) {
        Ok(text) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 9)"#, &text, r#"load"#),
        Err(_) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 9)"#, "a panic", r#"load"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", resume(&[], 5, 5))) {
        Ok(text) => report(r#"resume(&[], 5, 5)"#, &text, r#"[]"#),
        Err(_) => report(r#"resume(&[], 5, 5)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", resume(&[], 5, 4))) {
        Ok(text) => report(r#"resume(&[], 5, 4)"#, &text, r#"load"#),
        Err(_) => report(r#"resume(&[], 5, 4)"#, "a panic", r#"load"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", resume(&[(4, "d"), (5, "e")], 5, 4))) {
        Ok(text) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 4)"#, &text, r#"["e"]"#),
        Err(_) => report(r#"resume(&[(4, "d"), (5, "e")], 5, 4)"#, "a panic", r#"["e"]"#),
    }
}
