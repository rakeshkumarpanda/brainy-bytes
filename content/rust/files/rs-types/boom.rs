// 2.2 Data types: numbers, chars, tuples and arrays
// Example "boom" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn add_bonus(score: u8, bonus: u8) -> u8 {
    score + bonus
}

fn main() {
    println!("{}", add_bonus(200, 50));
    println!("{}", add_bonus(250, 10));   // 260 does not fit in a u8
}
