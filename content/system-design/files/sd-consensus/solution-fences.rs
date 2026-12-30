// 4.4 Consensus, leases and coordination
// Assignment: A storage with a fence for each file. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-fences.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

#[derive(Default)]
struct Storage {
    text: HashMap<&'static str, String>,
    highest: HashMap<&'static str, u32>,
}

impl Storage {
    fn seen(&mut self, file: &'static str, token: u32) -> bool {
        let highest = self.highest.entry(file).or_default();
        if token < *highest {
            return false;
        }
        *highest = token;
        true
    }

    fn write(&mut self, file: &'static str, token: u32, text: &str) -> String {
        if !self.seen(file, token) {
            return "too old".to_string();
        }
        self.text.insert(file, text.to_string());
        "ok".to_string()
    }

    /// Returns the text, or None if there is none.
    fn read(&mut self, file: &'static str, token: u32) -> Option<String> {
        if self.seen(file, token) { self.text.get(file).cloned() } else { Some("too old".to_string()) }
    }
}

enum Call {
    Write(&'static str, u32, &'static str), // file, token, text
    Read(&'static str, u32),                // file, token
}
use Call::{Read, Write};

/// The answers as text. The word None stands for a read that found nothing.
fn play(calls: &[Call]) -> Vec<String> {
    let mut s = Storage::default();
    let mut answers = vec![];
    for call in calls {
        answers.push(match *call {
            Write(file, token, text) => s.write(file, token, text),
            Read(file, token) => s.read(file, token).unwrap_or("None".to_string()),
        });
    }
    answers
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
    match std::panic::catch_unwind(|| format!("{:?}", play(&[Write("a", 33, "x"), Write("a", 34, "y"), Write("a", 33, "z"), Read("a", 34)]))) {
        Ok(text) => report(r#"play(&[Write("a", 33, "x"), Write("a", 34, "y"), Write("a", 33, "z"), Read("a", 34)])"#, &text, r#"["ok", "ok", "too old", "y"]"#),
        Err(_) => report(r#"play(&[Write("a", 33, "x"), Write("a", 34, "y"), Write("a", 33, "z"), Read("a", 34)])"#, "a panic", r#"["ok", "ok", "too old", "y"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(&[Write("a", 33, "x"), Read("a", 34), Write("a", 33, "late")]))) {
        Ok(text) => report(r#"play(&[Write("a", 33, "x"), Read("a", 34), Write("a", 33, "late")])"#, &text, r#"["ok", "x", "too old"]"#),
        Err(_) => report(r#"play(&[Write("a", 33, "x"), Read("a", 34), Write("a", 33, "late")])"#, "a panic", r#"["ok", "x", "too old"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(&[Write("a", 34, "x"), Write("b", 33, "y")]))) {
        Ok(text) => report(r#"play(&[Write("a", 34, "x"), Write("b", 33, "y")])"#, &text, r#"["ok", "ok"]"#),
        Err(_) => report(r#"play(&[Write("a", 34, "x"), Write("b", 33, "y")])"#, "a panic", r#"["ok", "ok"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(&[Write("a", 34, "x"), Write("a", 34, "y"), Read("a", 33)]))) {
        Ok(text) => report(r#"play(&[Write("a", 34, "x"), Write("a", 34, "y"), Read("a", 33)])"#, &text, r#"["ok", "ok", "too old"]"#),
        Err(_) => report(r#"play(&[Write("a", 34, "x"), Write("a", 34, "y"), Read("a", 33)])"#, "a panic", r#"["ok", "ok", "too old"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(&[Read("c", 5), Write("c", 4, "x"), Write("c", 5, "y")]))) {
        Ok(text) => report(r#"play(&[Read("c", 5), Write("c", 4, "x"), Write("c", 5, "y")])"#, &text, r#"["None", "too old", "ok"]"#),
        Err(_) => report(r#"play(&[Read("c", 5), Write("c", 4, "x"), Write("c", 5, "y")])"#, "a panic", r#"["None", "too old", "ok"]"#),
    }
}
