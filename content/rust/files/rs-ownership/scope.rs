// 1.1 Ownership: the heart of Rust
// Example "scope" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    {                                   // s is not valid here, it is not declared yet
        let s = String::from("hello");  // s is valid from this point
        println!("{s}");                // use s
    }                                   // the scope is over, s is dropped
    println!("s is gone, its memory is already free");
}
