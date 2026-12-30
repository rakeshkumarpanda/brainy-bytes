// 6.5 Multi-tenancy: many customers on one system
// Program "keys" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 keys.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The database is right, and still a customer sees foreign numbers. Three places that forgot the tenant.
use std::cell::Cell;
use std::collections::HashMap;

type Order = (&'static str, u32, u32); // tenant, number, sum

struct Job {
    order: u32,
    tenant: Option<&'static str>,
}

const ORDERS: [Order; 3] = [("north", 1, 40), ("south", 1, 900), ("south", 2, 70)];

thread_local! {
    static TENANT: Cell<&'static str> = const { Cell::new("nobody") }; // set once at the entrance of each request
}

fn total(cache: &mut HashMap<String, u32>, key: String) -> u32 {
    let sum = || ORDERS.iter().filter(|order| order.0 == TENANT.get()).map(|order| order.2).sum();
    *cache.entry(key).or_insert_with(sum)
}

// the lookup forgets the tenant
fn order(number: u32) -> Option<Order> {
    ORDERS.into_iter().find(|order| order.1 == number)
}

fn order_safe(number: u32) -> Option<Order> {
    ORDERS.into_iter().find(|order| order.0 == TENANT.get() && order.1 == number)
}

fn show(order: Option<Order>) -> String {
    order.map_or("None".into(), |order| format!("{order:?}"))
}

fn main() {
    let mut cache = HashMap::new();
    for name in ["north", "south"] {
        TENANT.set(name);
        let (careless, careful) = (total(&mut cache, "total".into()), total(&mut cache, format!("{name}:total")));
        println!("{name}: key 'total' gives {careless}, key with tenant gives {careful}");
    }
    println!("south asks for order 1: {} | with the tenant: {}", show(order(1)), show(order_safe(1)));

    let careless = Job { order: 1, tenant: None }; // which order 1?
    let careful = Job { order: 1, tenant: Some("south") };
    TENANT.set("nobody"); // the worker runs later, outside of any request
    for job in [careful, careless] {
        match job.tenant {
            Some(tenant) => {
                TENANT.set(tenant);
                println!("the worker with the tenant in the job: {}", show(order_safe(job.order)));
            }
            None => println!("the worker without it: does not know whose order {} is meant", job.order),
        }
    }
}
