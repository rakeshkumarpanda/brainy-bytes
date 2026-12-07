// 4.6 Cargo like a pro
// Example "overflowrel" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    println!("debug assertions on: {}", cfg!(debug_assertions));
    let mut level: u8 = 250;
    for _ in 0..10 {
        level += 1;                 // in release, overflow wraps around silently
    }
    println!("level {level}");
    println!("checked_add says: {:?}", 250u8.checked_add(10));
    println!("saturating_add says: {}", 250u8.saturating_add(10));
    println!("wrapping_add says: {}", 250u8.wrapping_add(10));
}
