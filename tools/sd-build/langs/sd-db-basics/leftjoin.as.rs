//== starter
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
    // your code here
    vec![]
}
//== solution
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
//== tests
show(left_join(&[(1, "Asha"), (2, "Bilal"), (3, "Chen")], &[(100, 1), (101, 1), (102, 2)]))
show(left_join(&[(5, "Dina")], &[]))
show(left_join(&[(1, "A"), (2, "B")], &[(9, 2), (8, 7), (7, 2)]))
show(left_join(&[], &[(1, 1)]))
