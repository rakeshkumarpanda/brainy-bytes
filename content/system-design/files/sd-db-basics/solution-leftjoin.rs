// 3.1 Database basics for design
// Assignment: A left join with a lookup table. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-leftjoin.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

/// Writes a result as text for the tests, for example [(Asha, 100), (Chen, None)].
fn show(lines: Vec<(String, Option<u32>)>) -> String {
    let texts: Vec<String> = lines
        .iter()
        .map(|(name, order)| format!("({name}, {})", order.map_or("None".to_string(), |id| id.to_string())))
        .collect();
    format!("[{}]", texts.join(", "))
}

/// customers has pairs of (id, name), orders has pairs of (order id, customer id).
/// A customer without orders gets None as the order id.
fn left_join(customers: &[(u32, &str)], orders: &[(u32, u32)]) -> Vec<(String, Option<u32>)> {
    let mut by_customer: HashMap<u32, Vec<u32>> = HashMap::new();
    for &(order_id, customer_id) in orders {
        by_customer.entry(customer_id).or_default().push(order_id);
    }
    let mut result = vec![];
    for &(id, name) in customers {
        match by_customer.get(&id) {
            Some(own) => result.extend(own.iter().map(|&order_id| (name.to_string(), Some(order_id)))),
            None => result.push((name.to_string(), None)),
        }
    }
    result
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", show(left_join(&[(1, "Asha"), (2, "Bilal"), (3, "Chen")], &[(100, 1), (101, 1), (102, 2)])))) {
        Ok(text) => report(r#"show(left_join(&[(1, "Asha"), (2, "Bilal"), (3, "Chen")], &[(100, 1), (101, 1), (102, 2)]))"#, &text, r#""[(Asha, 100), (Asha, 101), (Bilal, 102), (Chen, None)]""#),
        Err(_) => report(r#"show(left_join(&[(1, "Asha"), (2, "Bilal"), (3, "Chen")], &[(100, 1), (101, 1), (102, 2)]))"#, "a panic", r#""[(Asha, 100), (Asha, 101), (Bilal, 102), (Chen, None)]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(left_join(&[(5, "Dina")], &[])))) {
        Ok(text) => report(r#"show(left_join(&[(5, "Dina")], &[]))"#, &text, r#""[(Dina, None)]""#),
        Err(_) => report(r#"show(left_join(&[(5, "Dina")], &[]))"#, "a panic", r#""[(Dina, None)]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(left_join(&[(1, "A"), (2, "B")], &[(9, 2), (8, 7), (7, 2)])))) {
        Ok(text) => report(r#"show(left_join(&[(1, "A"), (2, "B")], &[(9, 2), (8, 7), (7, 2)]))"#, &text, r#""[(A, None), (B, 9), (B, 7)]""#),
        Err(_) => report(r#"show(left_join(&[(1, "A"), (2, "B")], &[(9, 2), (8, 7), (7, 2)]))"#, "a panic", r#""[(A, None), (B, 9), (B, 7)]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(left_join(&[], &[(1, 1)])))) {
        Ok(text) => report(r#"show(left_join(&[], &[(1, 1)]))"#, &text, r#""[]""#),
        Err(_) => report(r#"show(left_join(&[], &[(1, 1)]))"#, "a panic", r#""[]""#),
    }
}
