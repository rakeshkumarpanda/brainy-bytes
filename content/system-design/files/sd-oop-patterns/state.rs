// 8.13 Object oriented design and patterns
// Program "state" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 state.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// An order that accepts a wish only in the right state. The table is the whole rule.
#[derive(Clone, Copy)]
enum State {
    New,
    Paid,
    Cooking,
    Refunding,
    Served,
    Cancelled,
}
use State::*;

impl State {
    /// The wishes that are allowed in a state, and where they lead.
    fn next(self) -> &'static [(&'static str, State)] {
        match self {
            New => &[("pay", Paid), ("cancel", Cancelled)],
            Paid => &[("cook", Cooking), ("cancel", Refunding)],
            Cooking => &[("serve", Served)],
            Refunding => &[("money_back", Cancelled)],
            Served => &[],
            Cancelled => &[],
        }
    }

    fn name(self) -> &'static str {
        match self {
            New => "new",
            Paid => "paid",
            Cooking => "cooking",
            Refunding => "refunding",
            Served => "served",
            Cancelled => "cancelled",
        }
    }
}

struct Order {
    state: State,
    story: Vec<&'static str>,
}

impl Order {
    fn new() -> Self {
        Order { state: New, story: vec![New.name()] }
    }

    fn wish(&mut self, wish: &str) -> bool {
        let Some((_, after)) = self.state.next().iter().find(|(name, _)| *name == wish) else {
            return false;
        };
        self.state = *after;
        self.story.push(after.name());
        true
    }
}

fn main() {
    for wishes in ["pay cook cancel serve", "pay cancel cook money_back", "cook pay pay"] {
        let mut order = Order::new();
        let answers: Vec<_> = wishes.split(' ').map(|w| if order.wish(w) { "yes" } else { "no" }).collect();
        println!("{wishes:28}{:16}{}", answers.join(" "), order.story.join(" > "));
    }
    let mut can: Vec<_> = Paid.next().iter().map(|(wish, _)| *wish).collect();
    can.sort();
    println!("a paid order can: {can:?}");
}
