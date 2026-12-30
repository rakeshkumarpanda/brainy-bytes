// 7.3 Changing code and settings safely
// Program "harm" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 harm.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How many bad answers does one faulty release cause? Only three numbers matter.
const PER_SECOND: u32 = 1000; // requests of the whole shop
const BROKEN: f64 = 0.10; // the fault hits one request in ten

/// Writes 10000 as 10,000.
fn thousands(n: u32) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn bad(share: f64, minutes: u32) -> String {
    let answers = f64::from(PER_SECOND * 60 * minutes) * share * BROKEN;
    thousands(answers.round() as u32)
}

fn main() {
    println!("everybody at once, noticed and undone in 30 min: {:>9}", bad(1.00, 30));
    println!("everybody at once, noticed and undone in 5 min : {:>9}", bad(1.00, 5));
    println!("5 percent first,   noticed and undone in 30 min: {:>9}", bad(0.05, 30));
    println!("5 percent first,   noticed and undone in 5 min : {:>9}", bad(0.05, 5));

    println!("changes  chance that all are fine  pairs that may be the reason");
    for changes in [1, 3, 10, 30] {
        let fine = 0.98_f64.powi(changes); // we assume that 2 percent of all changes are faulty
        println!("{changes:7}  {:23.0}%  {:28}", 100.0 * fine, changes * (changes - 1) / 2);
    }
}
