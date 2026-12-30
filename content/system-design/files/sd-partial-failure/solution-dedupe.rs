// 4.1 The trouble with distributed systems
// Assignment: A bank that recognises repeated requests. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-dedupe.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

struct Done {
    at: i32,
    amount: i32,
    answer: i32,
}

struct Bank {
    balance: i32,
    keep: i32,
    done: HashMap<String, Done>,
}

impl Bank {
    fn new(balance: i32, keep: i32) -> Self {
        Bank { balance, keep, done: HashMap::new() }
    }

    /// Returns the new balance, or the error "key reused" or "refused".
    fn pay(&mut self, key: &str, amount: i32, now: i32) -> Result<i32, &'static str> {
        if let Some(old) = self.done.get(key) {
            if now - old.at <= self.keep {
                return if amount == old.amount { Ok(old.answer) } else { Err("key reused") };
            }
        }
        if amount > self.balance {
            return Err("refused");
        }
        self.balance -= amount;
        self.done.insert(key.to_string(), Done { at: now, amount, answer: self.balance });
        Ok(self.balance)
    }
}

/// Every call is a key, an amount and a time. The answers are texts.
fn play(balance: i32, keep: i32, calls: &[(&str, i32, i32)]) -> Vec<String> {
    let mut bank = Bank::new(balance, keep);
    let mut answers = vec![];
    for &(key, amount, now) in calls {
        answers.push(match bank.pay(key, amount, now) {
            Ok(left) => left.to_string(),
            Err(reason) => reason.to_string(),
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
    match std::panic::catch_unwind(|| format!("{:?}", play(1000, 60, &[("a", 100, 0), ("a", 100, 5), ("b", 100, 6)]))) {
        Ok(text) => report(r#"play(1000, 60, &[("a", 100, 0), ("a", 100, 5), ("b", 100, 6)])"#, &text, r#"["900", "900", "800"]"#),
        Err(_) => report(r#"play(1000, 60, &[("a", 100, 0), ("a", 100, 5), ("b", 100, 6)])"#, "a panic", r#"["900", "900", "800"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(1000, 60, &[("a", 100, 0), ("b", 50, 1), ("a", 100, 2)]))) {
        Ok(text) => report(r#"play(1000, 60, &[("a", 100, 0), ("b", 50, 1), ("a", 100, 2)])"#, &text, r#"["900", "850", "900"]"#),
        Err(_) => report(r#"play(1000, 60, &[("a", 100, 0), ("b", 50, 1), ("a", 100, 2)])"#, "a panic", r#"["900", "850", "900"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(1000, 60, &[("a", 100, 0), ("a", 200, 5)]))) {
        Ok(text) => report(r#"play(1000, 60, &[("a", 100, 0), ("a", 200, 5)])"#, &text, r#"["900", "key reused"]"#),
        Err(_) => report(r#"play(1000, 60, &[("a", 100, 0), ("a", 200, 5)])"#, "a panic", r#"["900", "key reused"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(50, 60, &[("a", 100, 0), ("a", 40, 1), ("a", 40, 2)]))) {
        Ok(text) => report(r#"play(50, 60, &[("a", 100, 0), ("a", 40, 1), ("a", 40, 2)])"#, &text, r#"["refused", "10", "10"]"#),
        Err(_) => report(r#"play(50, 60, &[("a", 100, 0), ("a", 40, 1), ("a", 40, 2)])"#, "a panic", r#"["refused", "10", "10"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(1000, 60, &[("a", 100, 0), ("a", 100, 60), ("a", 100, 61)]))) {
        Ok(text) => report(r#"play(1000, 60, &[("a", 100, 0), ("a", 100, 60), ("a", 100, 61)])"#, &text, r#"["900", "900", "800"]"#),
        Err(_) => report(r#"play(1000, 60, &[("a", 100, 0), ("a", 100, 60), ("a", 100, 61)])"#, "a panic", r#"["900", "900", "800"]"#),
    }
}
