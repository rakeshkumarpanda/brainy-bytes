// 1.3 Latency numbers, percentiles and estimation
// Program "fanout" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 fanout.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The tail at scale: a request waits for its slowest server.
fn main() {
    let q: f64 = 0.01; // one server is slow on 1 percent of requests
    println!("servers   plain   with a second try");
    for n in [1, 10, 50, 100, 500] {
        let slow = 1.0 - (1.0 - q).powi(n); // at least one of n answers is slow
        let hedged = 1.0 - (1.0 - q * q).powi(n); // slow only when two servers are slow together
        println!("{n:7}  {:5.1}%   {:5.1}%", 100.0 * slow, 100.0 * hedged);
    }
}
