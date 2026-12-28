// 6.7 Resilience: when the neighbours are in trouble
// Program "zones" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 zones.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How much must run so that one zone may fail and nobody has to react?
fn main() {
    let needed: u32 = 60; // servers for the busiest hour
    println!("zones   per zone   in all   extra   load on a normal busy day");
    for zones in [2, 3, 4, 6] {
        let per_zone = needed.div_ceil(zones - 1);
        let total = per_zone * zones;
        let load = f64::from(needed) / f64::from(total);
        println!("{zones:5} {per_zone:10} {total:8} {:6.0}% {:11.0}%", 100.0 * (1.0 / load - 1.0), 100.0 * load);
    }
}
