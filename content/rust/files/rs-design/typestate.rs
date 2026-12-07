// 5.2 Idiomatic design patterns
// Example "typestate" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::marker::PhantomData;

struct Unpaid;
struct Paid;
struct Shipped;

struct Order<State> {
    id: u32,
    _state: PhantomData<State>,     // zero bytes: the state lives only in the type
}

impl Order<Unpaid> {
    fn new(id: u32) -> Self { println!("order {id} created"); Order { id, _state: PhantomData } }
    fn pay(self) -> Order<Paid> { println!("order {} paid", self.id); Order { id: self.id, _state: PhantomData } }
}

impl Order<Paid> {
    fn ship(self) -> Order<Shipped> { println!("order {} shipped", self.id); Order { id: self.id, _state: PhantomData } }
}

impl Order<Shipped> {
    fn track(&self) -> String { format!("order {} is on its way", self.id) }
}

fn main() {
    let o = Order::new(42).pay().ship();
    println!("{}", o.track());
    println!("size of an Order: {} bytes", std::mem::size_of::<Order<Shipped>>());
}
