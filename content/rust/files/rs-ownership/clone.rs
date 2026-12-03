// 1.1 Ownership: the heart of Rust
// Example "clone" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let s1 = String::from("hello");
    let s2 = s1.clone();             // a deep copy of the heap data
    println!("s1 = {s1}, s2 = {s2}");

    let x = 5;
    let y = x;                       // i32 is Copy: x is still fine
    println!("x = {x}, y = {y}");
}
