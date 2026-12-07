// 5.2 Idiomatic design patterns
// Example "newtypefail" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

struct Kg(f64);
struct Pounds(f64);

fn enough_fuel(have: Kg, need: Kg) -> bool {
    have.0 >= need.0
}

fn main() {
    let ok = enough_fuel(Pounds(22_300.0), Kg(22_300.0));
    println!("{ok}");
}
