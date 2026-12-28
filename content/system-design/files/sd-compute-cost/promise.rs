// 7.7 Compute, autoscaling and cost
// Program "promise" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 promise.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How many machines should we promise to pay for during a whole year?
// m7i.large, Linux, N. Virginia, read on 25 December 2026: price per hour without and with a promise of one year.
const FULL: f64 = 0.1008;
const PROMISED: f64 = 0.06668;
const NEED: [u32; 12] = [4, 3, 3, 5, 8, 10, 12, 12, 11, 9, 7, 5]; // machines in use, for each two hours of a day

fn day(promise: u32) -> f64 {
    let extra: u32 = NEED.iter().map(|n| n.saturating_sub(promise)).sum(); // rented when needed
    2.0 * (f64::from(12 * promise) * PROMISED + f64::from(extra) * FULL)
}

fn main() {
    println!("a promised machine must work more than {:.0}% of the time", 100.0 * PROMISED / FULL);
    let mut best = 0;
    for k in 1..13 {
        if day(k) < day(best) {
            best = k;
        }
    }
    for k in [0, 3, 5, 7, 9, 12] {
        let busy = NEED.iter().filter(|&&n| n >= k).count() as f64 / 12.0;
        println!("promise {k:2}: {:6.2} per day, machine number {k} works {:.0}% of the time", day(k), 100.0 * busy);
    }
    println!("best: {best} machines, {:.0}% saved", 100.0 * (1.0 - day(best) / day(0)));
}
