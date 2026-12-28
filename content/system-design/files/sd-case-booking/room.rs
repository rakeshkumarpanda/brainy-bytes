// 8.6 Design ticket booking and flash sales
// Program "room" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 room.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A waiting room: two million people come at the opening, and the shop can serve only some of them at a time.
const VISIT: f64 = 180.0; // seconds that a visitor stays in the shop
const PEOPLE: u32 = 2_000_000;
const TICKETS: f64 = 60_000.0;
const BASKET: f64 = 2.5;
const SHARE: f64 = 0.6; // 60 percent of those who enter really buy

/// Writes a number with commas between the groups of three digits.
fn thousands(n: u32) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() {
    let buyers = TICKETS / BASKET;
    let let_in = (buyers / SHARE).round(); // so many must enter until the tickets are gone
    // how many visitors the shop can serve at the same time
    for inside in [3_000, 9_000] {
        // Little's law: people inside = arrivals per second x time inside
        let per_second = f64::from(inside) / VISIT;
        let minutes = let_in / per_second / 60.0;
        println!("{} inside: {per_second:.1} enter each second, sold out after {minutes:.0} minutes", thousands(inside));
    }
    println!("number {} in the line is about the last one with a chance", thousands(let_in as u32));
    println!("{} people wait for nothing, so tell them early", thousands(PEOPLE - let_in as u32));
}
