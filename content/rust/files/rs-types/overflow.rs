// 2.2 Data types: numbers, chars, tuples and arrays
// Example "overflow" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let level: u8 = 250;
    println!("checked:    {:?}", level.checked_add(10));
    println!("wrapping:   {}", level.wrapping_add(10));
    println!("saturating: {}", level.saturating_add(10));
    println!("overflowing:{:?}", level.overflowing_add(10));
    println!("fits:       {:?}", level.checked_add(5));
}
