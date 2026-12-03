// 3.1 Smart pointers: Box, Rc and RefCell
// Example "shared" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::cell::RefCell;
use std::rc::Rc;

#[derive(Debug)]
struct Account {
    owner: String,
    balance: i64,
}

fn main() {
    let joint = Rc::new(RefCell::new(Account { owner: String::from("Asha and Ravi"), balance: 1000 }));
    let asha = Rc::clone(&joint);
    let ravi = Rc::clone(&joint);

    asha.borrow_mut().balance -= 300;      // Asha pays rent
    ravi.borrow_mut().balance += 500;      // Ravi adds salary
    println!("{:?}, {} owners", joint.borrow(), Rc::strong_count(&joint));
}
