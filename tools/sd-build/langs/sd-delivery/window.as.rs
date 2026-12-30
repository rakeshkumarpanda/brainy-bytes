//== starter
/// An event is a tuple of the minute, the id and the rupees.
fn total(events: &[(u32, &str, u32)], window: u32) -> u32 {
    // your code here
    0
}
//== solution
use std::collections::HashMap;

/// An event is a tuple of the minute, the id and the rupees.
fn total(events: &[(u32, &str, u32)], window: u32) -> u32 {
    let mut counted = HashMap::new(); // id -> minute in which it was counted
    let mut result = 0;
    for &(minute, id, rupees) in events {
        if counted.get(id).is_some_and(|before| minute - before < window) {
            continue;
        }
        counted.insert(id, minute);
        result += rupees;
    }
    result
}
//== tests
total(&[(0, "a", 10), (1, "a", 10)], 5)
total(&[(0, "a", 10), (5, "a", 10)], 5)
total(&[(0, "a", 10), (4, "a", 10), (6, "a", 10)], 5)
total(&[(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 10)
total(&[(0, "a", 10), (1, "b", 20), (3, "a", 10), (9, "b", 20), (12, "a", 10), (12, "c", 5)], 20)
total(&[], 5)
