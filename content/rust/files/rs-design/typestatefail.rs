// 5.2 Idiomatic design patterns
// Example "typestatefail" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::marker::PhantomData;

struct Unpaid;
struct Paid;

struct Order<State> {
    id: u32,
    _state: PhantomData<State>,
}

impl Order<Unpaid> {
    fn new(id: u32) -> Self { Order { id, _state: PhantomData } }
}

impl Order<Paid> {
    fn ship(self) { println!("shipping {}", self.id) }
}

fn main() {
    Order::new(42).ship();
}
