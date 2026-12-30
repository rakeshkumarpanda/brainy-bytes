// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "repeat" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 repeat.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The answer got lost, so the client sends the same request a second time. What does the shop look like then?
use std::collections::BTreeMap;

#[derive(Clone, PartialEq)]
struct Order {
    cups: u32,
}

enum Request {
    Put(Order),
    Delete,
    Patch { add: u32 },
    Post(Order),
}

struct Shop {
    next: u32,
    orders: BTreeMap<u32, Order>,
}

impl Shop {
    fn handle(&mut self, request: &Request, number: u32) {
        match request {
            // this is how order 7 shall look
            Request::Put(order) => {
                self.orders.insert(number, order.clone());
            }
            // order 7 shall not exist
            Request::Delete => {
                self.orders.remove(&number);
            }
            // change a part, here: add to the amount
            Request::Patch { add } => {
                if let Some(order) = self.orders.get_mut(&number) {
                    order.cups += add;
                }
            }
            // make a new one, the server picks the number
            Request::Post(order) => {
                self.next += 1;
                self.orders.insert(self.next, order.clone());
            }
        }
    }
}

fn show(orders: &BTreeMap<u32, Order>) -> String {
    let parts: Vec<String> = orders.iter().map(|(id, order)| format!("{id}: {{cups: {}}}", order.cups)).collect();
    format!("{{{}}}", parts.join(", "))
}

fn main() {
    let requests = [
        ("PUT", Request::Put(Order { cups: 5 })),
        ("DELETE", Request::Delete),
        ("PATCH", Request::Patch { add: 1 }),
        ("POST", Request::Post(Order { cups: 1 })),
    ];
    for (name, request) in &requests {
        let mut shop = Shop { next: 7, orders: BTreeMap::from([(7, Order { cups: 2 })]) };
        shop.handle(request, 7);
        let once = shop.orders.clone();
        shop.handle(request, 7);
        let twice = &shop.orders;
        let verdict = if once == *twice { "the same" } else { "NOT the same" };
        println!("{name:6} once {}", show(&once));
        println!("       twice {}   {verdict}", show(twice));
    }
}
