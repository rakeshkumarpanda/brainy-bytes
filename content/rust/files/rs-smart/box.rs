// 3.1 Smart pointers: Box, Rc and RefCell
// Example "box" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let b = Box::new(5);                  // the 5 lives on the heap, b is a pointer on the stack
    println!("b = {b}, and *b + 1 = {}", *b + 1);
    let big = Box::new([0u8; 1_000_000]); // a large array kept off the stack
    println!("the box itself is {} bytes, it points at {} bytes", std::mem::size_of_val(&big), big.len());
}
