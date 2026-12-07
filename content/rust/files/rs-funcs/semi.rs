// 3.1 Functions, statements and expressions
// Example "semi" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn plus_one(x: i32) -> i32 {
    x + 1;
}

fn main() {
    println!("{}", plus_one(5));
}
