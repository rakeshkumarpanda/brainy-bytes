// 2.3 CDNs and the edge
// Program "distance" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 distance.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The least time that light in a glass fibre needs, there and back. Nothing can beat these numbers.

/// Writes 6000 as 6,000.
fn thousands(n: u32) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() {
    let km_per_ms = 200.0; // light in glass travels about 200,000 km in a second
    let round_trips = 3; // TCP, TLS 1.3 and the request itself

    for (place, km) in [("same city", 50), ("next country", 800), ("across an ocean", 6000), ("other side of the world", 17000)] {
        let rtt = 2.0 * km as f64 / km_per_ms;
        let first_byte = rtt * round_trips as f64;
        println!("{place:24} {:>6} km   round trip {rtt:6.1} ms   first byte {first_byte:6.1} ms", thousands(km));
    }
}
