// 4.1 The trouble with distributed systems
// Program "fleet" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 fleet.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How often is everything healthy at the same time? One machine is down 0.1 percent of the time.
const DOWN: f64 = 0.001;

fn main() {
    println!("machines   all healthy   something is broken   broken on average");
    for n in [1, 10, 100, 1000, 10000] {
        let all_ok = (1.0 - DOWN).powi(n);
        println!(
            "{n:8}   {:10.2}%   {:18.2}%   {:17.3}",
            100.0 * all_ok,
            100.0 * (1.0 - all_ok),
            f64::from(n) * DOWN
        );
    }

    // the same question for one request that must touch several machines, one after the other
    println!();
    for touched in [1, 5, 20] {
        let ok = 100.0 * (1.0 - DOWN).powi(touched);
        println!("a request that needs {touched:2} machines succeeds {ok:.2}% of the time");
    }
}
