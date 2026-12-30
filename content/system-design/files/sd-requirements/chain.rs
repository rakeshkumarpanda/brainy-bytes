// 1.4 Requirements, availability and scalability
// Program "chain" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 chain.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Availability of parts in a row, of copies side by side, and of copies that share a cause of failure.
const HOURS: f64 = 365.0 * 24.0;

fn in_a_row(parts: &[f64]) -> f64 {
    parts.iter().product() // every part must be up
}

fn copies(a: f64, n: i32) -> f64 {
    1.0 - (1.0 - a).powi(n) // down only when all n are down
}

fn copies_with_shared_cause(a: f64, n: i32, shared: f64) -> f64 {
    let down = 1.0 - a;
    let common = down * shared; // this share of the failures hits all copies together
    let alone = down - common;
    1.0 - (common + alone.powi(n))
}

fn show(name: &str, a: f64) {
    println!("{name:34} {:.4}%   down {:6.2} hours a year", a * 100.0, (1.0 - a) * HOURS);
}

fn main() {
    let one = 0.999;
    show("one part", one);
    show("three parts in a row", in_a_row(&[one, one, one]));
    show("three parts, two copies of each", in_a_row(&[copies(one, 2); 3]));
    show("one part, two copies", copies(one, 2));
    show("two copies, 10% shared failures", copies_with_shared_cause(one, 2, 0.10));
}
