// 8.13 Object oriented design and patterns
// Program "lsp" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 lsp.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One test for the promise of a card, run against every kind of card.
use std::panic;

trait Payer {
    /// Returns true and takes the money, or returns false and changes nothing.
    fn pay(&mut self, cents: i32) -> bool;
    fn cents(&self) -> i32;
}

struct Card(i32);
impl Payer for Card {
    fn pay(&mut self, cents: i32) -> bool {
        if cents > self.0 {
            return false;
        }
        self.0 -= cents;
        true
    }
    fn cents(&self) -> i32 {
        self.0
    }
}

// keeps the promise and adds something
struct BonusCard {
    card: Card,
    points: i32,
}
impl Payer for BonusCard {
    fn pay(&mut self, cents: i32) -> bool {
        let ok = self.card.pay(cents);
        if ok {
            self.points += cents / 100;
        }
        ok
    }
    fn cents(&self) -> i32 {
        self.card.cents()
    }
}

// asks for more than the promise says
struct WeekdayCard(Card);
impl Payer for WeekdayCard {
    fn pay(&mut self, cents: i32) -> bool {
        assert!(cents <= 500, "only small amounts");
        self.0.pay(cents)
    }
    fn cents(&self) -> i32 {
        self.0.cents()
    }
}

// gives less than the promise says
struct CreditCard(i32);
impl Payer for CreditCard {
    fn pay(&mut self, cents: i32) -> bool {
        self.0 -= cents;
        self.0 >= 0
    }
    fn cents(&self) -> i32 {
        self.0
    }
}

fn check(mut card: Box<dyn Payer>) -> &'static str {
    if !card.pay(650) || card.cents() != 350 {
        return "took the wrong amount";
    }
    if card.pay(650) {
        return "said yes without money";
    }
    if card.cents() != 350 {
        return "said no and took the money";
    }
    "keeps the promise"
}

fn main() {
    panic::set_hook(Box::new(|_| {})); // no report on the screen, we print the reason ourselves
    let kinds: [(&str, fn() -> Box<dyn Payer>); 4] = [
        ("Card", || Box::new(Card(1000))),
        ("BonusCard", || Box::new(BonusCard { card: Card(1000), points: 0 })),
        ("WeekdayCard", || Box::new(WeekdayCard(Card(1000)))),
        ("CreditCard", || Box::new(CreditCard(1000))),
    ];
    for (name, make) in kinds {
        let result = match panic::catch_unwind(|| check(make())) {
            Ok(result) => result.to_string(),
            Err(e) => format!("stops the caller: {}", e.downcast_ref::<&str>().unwrap_or(&"no reason")),
        };
        println!("{name:12}{result}");
    }
}
