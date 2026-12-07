// 3.1 Smart pointers: Box, Rc and RefCell
// Example "borrowpanic" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::cell::RefCell;

fn main() {
    let cell = RefCell::new(vec![1, 2, 3]);
    let first = cell.borrow_mut();
    println!("first mutable borrow taken");
    let second = cell.borrow_mut();       // a second &mut at the same time
    println!("never printed {first:?} {second:?}");
}
