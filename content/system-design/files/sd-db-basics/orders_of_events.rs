// 3.1 Database basics for design
// Program "orders_of_events" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 orders_of_events.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two buyers, each with two steps: read the number of seats, then write the number minus one.
// We try every possible order of the four steps and look at what is left of 10 seats.
use std::collections::HashMap;

#[derive(Clone, Copy, PartialEq)]
enum Action {
    Reads,
    Writes,
}
use Action::{Reads, Writes};

type Step = (char, Action);

fn permutations(steps: &[Step]) -> Vec<Vec<Step>> {
    if steps.is_empty() {
        return vec![vec![]];
    }
    let mut all = vec![];
    for &first in steps {
        let rest: Vec<Step> = steps.iter().copied().filter(|step| *step != first).collect();
        for mut order in permutations(&rest) {
            order.insert(0, first);
            all.push(order);
        }
    }
    all
}

fn main() {
    let (mut good, mut bad) = (0, 0);
    for order in permutations(&[('A', Reads), ('A', Writes), ('B', Reads), ('B', Writes)]) {
        let place = |step: Step| order.iter().position(|s| *s == step);
        if place(('A', Reads)) > place(('A', Writes)) || place(('B', Reads)) > place(('B', Writes)) {
            continue; // a buyer always reads before writing
        }
        let mut seats = 10;
        let mut seen = HashMap::new();
        for (who, action) in &order {
            match action {
                Reads => {
                    seen.insert(who, seats);
                }
                Writes => seats = seen[who] - 1,
            }
        }
        if seats == 8 { good += 1 } else { bad += 1 }
        let names: Vec<String> =
            order.iter().map(|(who, action)| format!("{who} {}", if *action == Reads { "reads" } else { "writes" })).collect();
        println!("{} -> {seats} left {}", names.join(", "), if seats == 8 { "" } else { "(wrong)" });
    }
    println!("right: {good}  wrong: {bad}");
}
