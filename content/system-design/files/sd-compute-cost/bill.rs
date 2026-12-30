// 7.7 Compute, autoscaling and cost
// Program "bill" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 bill.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The same work for one month, once as a function and once as containers.
// Prices of AWS for N. Virginia, read on 25 December 2026, in dollars. The free amounts are left out.
const GB_SECOND: f64 = 0.0000166667; // function: one GB of memory for one second
const PER_REQUEST: f64 = 0.20 / 1_000_000.0; // function: every request
const CORE_HOUR: f64 = 0.04048; // container: one core for one hour
const GB_HOUR: f64 = 0.004445; // container: one GB for one hour
const HOURS: f64 = 730.0; // an average month

fn function(rate: f64, seconds: f64, gb: f64) -> f64 {
    let requests = rate * 3600.0 * HOURS;
    requests * (seconds * gb * GB_SECOND + PER_REQUEST)
}

fn containers(rate: f64, seconds: f64, at_once: f64) -> (u32, f64) {
    let busy = rate * seconds; // Little's law: requests in work at the same moment
    let count = 2.max((busy / at_once).ceil() as u32);
    (count, f64::from(count) * (1.0 * CORE_HOUR + 2.0 * GB_HOUR) * HOURS)
}

fn main() {
    for rate in [0.1, 1.0, 10.0, 15.0, 100.0] {
        let f = function(rate, 0.1, 1.0);
        let (n, c) = containers(rate, 0.1, 20.0);
        let cheaper = if f < c { "function" } else { "containers" };
        println!("{rate:5} per second: function {f:7.2}, {n} containers {c:6.2}, cheaper: {cheaper}");
    }

    let always_busy = 2.0 * GB_SECOND * 3600.0 * HOURS; // a function with 2 GB that never rests
    let one = containers(0.0, 0.0, 1.0).1 / 2.0;
    println!("2 GB, busy all month: function {always_busy:.2}, one container {one:.2}");
    println!("equal when the function is busy {:.0}% of the time", 100.0 * one / always_busy);
}
