// 4.6 Cargo like a pro
// Example "overflow" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut level: u8 = 250;
    for _ in 0..10 {
        level += 1;                 // a u8 can only hold 0 to 255
    }
    println!("level {level}");
}
