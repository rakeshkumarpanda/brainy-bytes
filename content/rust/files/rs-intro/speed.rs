// 1.1 What Rust is and why people love it
// Example "speed" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    // add up the squares of 1 to 1,000,000 with an iterator chain
    let total: u64 = (1..=1_000_000u64).map(|n| n * n).sum();
    println!("sum of squares = {total}");
    // the same with a plain loop gives the same answer
    let mut t = 0u64;
    let mut n = 1u64;
    while n <= 1_000_000 {
        t += n * n;
        n += 1;
    }
    println!("loop agrees: {}", t == total);
}
