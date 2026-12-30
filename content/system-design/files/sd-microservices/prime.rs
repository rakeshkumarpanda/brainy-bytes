// 6.8 Monolith to microservices and back
// Program "prime" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 prime.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Our own model of the two designs, with invented prices. Only the shape of the result means something.
const STEP: f64 = 25.0; // invented, per million steps
const REQUEST: f64 = 0.5; // invented, per million store requests
const MACHINE: f64 = 70.0; // invented, per machine and day
const SECONDS: u32 = 86_400; // one day
const STEPS: u32 = 4;
const DETECTORS: u32 = 3;
const PER_MACHINE: u32 = 50;

/// Each second of each stream: some steps of the conductor, one save, one load for each detector.
fn many_parts(streams: u32) -> (f64, f64) {
    let n = f64::from(streams * SECONDS);
    (n * f64::from(STEPS) / 1e6 * STEP, n * f64::from(1 + DETECTORS) / 1e6 * REQUEST)
}

fn one_process(streams: u32) -> f64 {
    let machines = streams.div_ceil(PER_MACHINE); // rounded up
    f64::from(machines) * MACHINE
}

/// Puts a comma after the thousands.
fn money(x: f64) -> String {
    let n = x.round() as u32;
    if n < 1000 { n.to_string() } else { format!("{},{:03}", n / 1000, n % 1000) }
}

fn main() {
    println!("streams   steps    store   together   one process");
    for streams in [1, 10, 100, 1000] {
        let (a, b) = many_parts(streams);
        let one = money(one_process(streams));
        println!("{streams:7} {:>7} {:>8} {:>10} {one:>13}", money(a), money(b), money(a + b));
    }

    let limit = 800; // invented: steps per second that the account allows
    println!("streams until the limit of the conductor: {}", limit / STEPS);
}
