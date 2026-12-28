// 8.13 Object oriented design and patterns
// Assignment: A card with a daily limit. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-cardbox.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
struct LimitCard {
    cents: i32,
    limit: i32,
    today: i32,
}

impl LimitCard {
    fn new(cents: i32, limit: i32) -> Self {
        LimitCard { cents, limit, today: 0 }
    }

    fn top_up(&mut self, amount: i32) -> bool {
        if amount <= 0 {
            return false;
        }
        self.cents += amount;
        true
    }

    fn pay(&mut self, amount: i32) -> bool {
        if amount <= 0 || amount > self.cents || self.today + amount > self.limit {
            return false;
        }
        self.cents -= amount;
        self.today += amount;
        true
    }

    fn new_day(&mut self) {
        self.today = 0;
    }

    fn balance(&self) -> i32 {
        self.cents
    }
}

enum Step {
    TopUp(i32),
    Pay(i32),
    NewDay,
    Balance,
}
use Step::*;

// The answers have different types, so each one is turned into a text.
fn play(mut card: LimitCard, steps: &[Step]) -> Vec<String> {
    let answer = |step: &Step| match step {
        TopUp(amount) => card.top_up(*amount).to_string(),
        Pay(amount) => card.pay(*amount).to_string(),
        Balance => card.balance().to_string(),
        NewDay => {
            card.new_day();
            "null".to_string()
        }
    };
    steps.iter().map(answer).collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", play(LimitCard::new(2000, 800), &[Pay(650), Pay(250), Pay(150), Balance]))) {
        Ok(text) => report(r#"play(LimitCard::new(2000, 800), &[Pay(650), Pay(250), Pay(150), Balance])"#, &text, r#"["true", "false", "true", "1200"]"#),
        Err(_) => report(r#"play(LimitCard::new(2000, 800), &[Pay(650), Pay(250), Pay(150), Balance])"#, "a panic", r#"["true", "false", "true", "1200"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(LimitCard::new(2000, 800), &[Pay(800), Pay(1), NewDay, Pay(800), Balance]))) {
        Ok(text) => report(r#"play(LimitCard::new(2000, 800), &[Pay(800), Pay(1), NewDay, Pay(800), Balance])"#, &text, r#"["true", "false", "null", "true", "400"]"#),
        Err(_) => report(r#"play(LimitCard::new(2000, 800), &[Pay(800), Pay(1), NewDay, Pay(800), Balance])"#, "a panic", r#"["true", "false", "null", "true", "400"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", play(LimitCard::new(100, 800), &[Pay(200), Pay(-5), TopUp(-5), TopUp(200), Pay(300), Balance]))) {
        Ok(text) => report(r#"play(LimitCard::new(100, 800), &[Pay(200), Pay(-5), TopUp(-5), TopUp(200), Pay(300), Balance])"#, &text, r#"["false", "false", "false", "true", "true", "0"]"#),
        Err(_) => report(r#"play(LimitCard::new(100, 800), &[Pay(200), Pay(-5), TopUp(-5), TopUp(200), Pay(300), Balance])"#, "a panic", r#"["false", "false", "false", "true", "true", "0"]"#),
    }
}
