// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: A budget with loans. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-loans.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

enum Event {
    Ask(&'static str, u32),  // id, largest cost
    Done(&'static str, u32), // id, real cost
}

fn budget(limit: u32, events: &[Event]) -> (Vec<&'static str>, u32, u32) {
    let mut loans = HashMap::new();
    let (mut passed, mut used, mut lent) = (vec![], 0, 0);
    for event in events {
        match event {
            Event::Ask(id, largest) => {
                if used + lent + largest <= limit {
                    loans.insert(*id, *largest);
                    lent += largest;
                    passed.push(*id);
                }
            }
            Event::Done(id, real) => {
                if let Some(loan) = loans.remove(id) {
                    lent -= loan;
                    used += real;
                }
            }
        }
    }
    (passed, used, lent)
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
    match std::panic::catch_unwind(|| format!("{:?}", budget(100, &[Event::Ask("a", 60), Event::Ask("b", 60), Event::Done("a", 30), Event::Ask("c", 60)]))) {
        Ok(text) => report(r#"budget(100, &[Event::Ask("a", 60), Event::Ask("b", 60), Event::Done("a", 30), Event::Ask("c", 60)])"#, &text, r#"(["a", "c"], 30, 60)"#),
        Err(_) => report(r#"budget(100, &[Event::Ask("a", 60), Event::Ask("b", 60), Event::Done("a", 30), Event::Ask("c", 60)])"#, "a panic", r#"(["a", "c"], 30, 60)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", budget(100, &[Event::Ask("a", 100), Event::Done("a", 10), Event::Done("a", 10)]))) {
        Ok(text) => report(r#"budget(100, &[Event::Ask("a", 100), Event::Done("a", 10), Event::Done("a", 10)])"#, &text, r#"(["a"], 10, 0)"#),
        Err(_) => report(r#"budget(100, &[Event::Ask("a", 100), Event::Done("a", 10), Event::Done("a", 10)])"#, "a panic", r#"(["a"], 10, 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", budget(50, &[Event::Ask("a", 51), Event::Done("a", 40)]))) {
        Ok(text) => report(r#"budget(50, &[Event::Ask("a", 51), Event::Done("a", 40)])"#, &text, r#"([], 0, 0)"#),
        Err(_) => report(r#"budget(50, &[Event::Ask("a", 51), Event::Done("a", 40)])"#, "a panic", r#"([], 0, 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", budget(10, &[]))) {
        Ok(text) => report(r#"budget(10, &[])"#, &text, r#"([], 0, 0)"#),
        Err(_) => report(r#"budget(10, &[])"#, "a panic", r#"([], 0, 0)"#),
    }
}
