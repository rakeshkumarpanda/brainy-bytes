// 1.3 Latency numbers, percentiles and estimation
// Program "queueing" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 queueing.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Why servers slow down long before 100 percent busy. A simple queue (M/M/1):
// time in system W = service time / (1 - utilisation)
fn main() {
    let service_ms = 10.0;
    for busy in [0.10, 0.50, 0.70, 0.80, 0.90, 0.95, 0.99] {
        let w = service_ms / (1.0 - busy);
        println!("{:3.0}% busy -> a request spends {w:6.0} ms inside ({:4.0} x the work)", 100.0 * busy, w / service_ms);
    }
}
