//== starter
struct Bank {
    balance: i32,
    keep: i32,
}

impl Bank {
    fn new(balance: i32, keep: i32) -> Self {
        Bank { balance, keep }
    }

    /// Returns the new balance, or the error "key reused" or "refused".
    fn pay(&mut self, key: &str, amount: i32, now: i32) -> Result<i32, &'static str> {
        // your code here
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
//== solution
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
//== tests
play(1000, 60, &[("a", 100, 0), ("a", 100, 5), ("b", 100, 6)])
play(1000, 60, &[("a", 100, 0), ("b", 50, 1), ("a", 100, 2)])
play(1000, 60, &[("a", 100, 0), ("a", 200, 5)])
play(50, 60, &[("a", 100, 0), ("a", 40, 1), ("a", 40, 2)])
play(1000, 60, &[("a", 100, 0), ("a", 100, 60), ("a", 100, 61)])
