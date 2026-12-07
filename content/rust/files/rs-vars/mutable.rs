// 2.1 Variables, mutability and shadowing
// Example "mutable" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut x = 5;
    println!("The value of x is: {x}");
    x = 6;
    println!("The value of x is: {x}");
    x += 10;          // the same as x = x + 10
    println!("after += 10, x is: {x}");
}
