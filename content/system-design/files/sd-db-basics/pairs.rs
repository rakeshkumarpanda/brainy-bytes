// 3.1 Database basics for design
// Program "pairs" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 pairs.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two ways to join. The nested loop compares every pair. The hash join builds a small phone book first.
use std::collections::HashMap;

/// Writes 10000 as 10,000.
fn thousands(n: u64) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() {
    let customers = [(1, "Asha"), (2, "Bilal"), (3, "Chen"), (4, "Dina")];
    let orders = [(101, 1), (102, 1), (103, 2), (104, 4), (105, 2), (106, 1)];

    let mut looks = 0;
    let mut nested = vec![];
    for (order_id, customer_id) in orders {
        for (id, name) in customers {
            looks += 1;
            if id == customer_id {
                nested.push((order_id, name));
            }
        }
    }
    println!("nested loop: {nested:?}");
    println!("  comparisons: {looks}");

    let phone_book = HashMap::from(customers); // customer id -> name
    let hashed: Vec<_> = orders.iter().map(|(order_id, customer_id)| (*order_id, phone_book[customer_id])).collect();
    println!("hash join gives the same result: {}", hashed == nested);
    println!("  rows touched: {}", customers.len() + orders.len());

    let (big_c, big_o) = (10_000, 200_000);
    println!(
        "with {} customers and {} orders: {} comparisons against {} rows touched",
        thousands(big_c),
        thousands(big_o),
        thousands(big_c * big_o),
        thousands(big_c + big_o)
    );
}
