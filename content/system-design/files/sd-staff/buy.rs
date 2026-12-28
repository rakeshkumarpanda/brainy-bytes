// 8.15 Staff level design
// Program "buy" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 buy.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Build or buy, as money over time. All inputs are assumptions of the example. Change them, that is what the program is for.
const PERSON_MONTH: f64 = 9_000.0; // euros for one engineer and month, with everything around it

/// People for the first months, then a part of a person for ever.
fn build(months: u32, people: u32, first: u32, care: f64) -> Vec<u32> {
    let sum = |m: u32| PERSON_MONTH * (f64::from(people * m.min(first)) + care * f64::from(m.saturating_sub(first)));
    (1..=months).map(|m| sum(m).round() as u32).collect()
}

/// One person connects it, then a fee that grows with our use.
fn buy(months: i32, fee: f64, growth: f64, connect: f64) -> Vec<u32> {
    let mut total = PERSON_MONTH * connect;
    let mut sums = Vec::new();
    for m in 0..months {
        total += fee * (1.0 + growth).powi(m / 12);
        sums.push(total.round() as u32);
    }
    sums
}

/// The first month in which building is cheaper in total.
fn crossing(a: &[u32], b: &[u32]) -> String {
    a.iter().zip(b).position(|(x, y)| x < y).map_or("none".to_string(), |m| (m + 1).to_string())
}

/// Puts a comma after each group of three digits.
fn money(n: u32) -> String {
    let mut text = n.to_string();
    let mut i = text.len();
    while i > 3 {
        i -= 3;
        text.insert(i, ',');
    }
    text
}

fn main() {
    let made = build(60, 3, 6, 0.5);
    for growth in [0.0, 0.5, 1.0] {
        let bought = buy(60, 4_000.0, growth, 1.0);
        println!(
            "fee grows {:3.0}% a year: after 5 years built {:>9}  bought {:>9}  building wins from month {}",
            100.0 * growth,
            money(made[59]),
            money(bought[59]),
            crossing(&made, &bought)
        );
    }

    let late = build(60, 3, 9, 1.0);
    let bought = buy(60, 4_000.0, 0.5, 1.0);
    let month = crossing(&late, &bought);
    println!("built late and with a full person of care: {}, building wins from month {month}", money(late[59]));
}
