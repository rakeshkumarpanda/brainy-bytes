// 3.1 Functions, statements and expressions
// Example "tuple" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn min_max(values: &[i32]) -> (i32, i32) {
    let mut lo = values[0];
    let mut hi = values[0];
    for &v in values {
        if v < lo { lo = v; }
        if v > hi { hi = v; }
    }
    (lo, hi)
}

fn main() {
    let temps = [31, 27, 35, 29, 33];
    let (low, high) = min_max(&temps);
    println!("lowest {low}, highest {high}, range {}", high - low);
}
