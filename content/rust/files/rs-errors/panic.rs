// 1.6 Error handling: panic and Result
// Example "panic" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let v = vec![1, 2, 3];
    println!("about to read item 99");
    let x = v[99];
    println!("never printed {x}");
}
