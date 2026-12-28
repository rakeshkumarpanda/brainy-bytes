// 1.3 Latency numbers, percentiles and estimation
// Program "latency" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 latency.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Peter Norvig's approximate timings, and the same numbers if 1 nanosecond lasted 1 second.
fn human(seconds: f64) -> String {
    for (unit, size) in [("years", 31_536_000.0), ("days", 86_400.0), ("hours", 3_600.0), ("minutes", 60.0)] {
        if seconds >= size {
            return format!("{:.1} {unit}", seconds / size);
        }
    }
    format!("{seconds:.1} seconds")
}

/// Writes 20000 as 20,000.
fn thousands(n: f64) -> String {
    if n < 1000.0 {
        return n.to_string();
    }
    format!("{},{:03}", thousands((n / 1000.0).floor()), n % 1000.0)
}

fn main() {
    let table = [
        ("L1 cache read", 0.5),
        ("main memory read", 100.0),
        ("send 2 KB over 1 Gbps", 20_000.0),
        ("read 1 MB from memory", 250_000.0),
        ("disk seek", 8_000_000.0),
        ("read 1 MB from disk", 20_000_000.0),
        ("US to Europe and back", 150_000_000.0),
    ];
    for (name, ns) in table {
        println!("{name:24} {:>13} ns   like {}", thousands(ns), human(ns));
    }
}
