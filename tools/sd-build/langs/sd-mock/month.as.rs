//== starter
/// Id, customer, month of use, calls, days late.
type Report = (&'static str, &'static str, u32, u32, u32);

/// Returns rows of customer, month of the bill and sum of calls.
fn bills(reports: &[Report], wait: u32) -> Vec<(&'static str, u32, u32)> {
    // your code here
    vec![("?", 0, 0)]
}
//== solution
use std::collections::{BTreeMap, HashSet};

/// Id, customer, month of use, calls, days late.
type Report = (&'static str, &'static str, u32, u32, u32);

/// Returns rows of customer, month of the bill and sum of calls.
fn bills(reports: &[Report], wait: u32) -> Vec<(&'static str, u32, u32)> {
    let mut seen = HashSet::new();
    let mut sums = BTreeMap::new(); // a BTreeMap is always sorted by its key
    for &(id, customer, month, calls, late) in reports {
        if !seen.insert(id) {
            continue;
        }
        let month = if late <= wait { month } else { month + 1 };
        *sums.entry((customer, month)).or_insert(0) += calls;
    }
    sums.into_iter().map(|((customer, month), calls)| (customer, month, calls)).collect()
}
//== tests
bills(&[("a", "Kaya", 3, 500, 0), ("a", "Kaya", 3, 500, 1), ("b", "Kaya", 3, 200, 9)], 3)
bills(&[("a", "Kaya", 3, 500, 2), ("b", "Ortiz", 3, 100, 0), ("c", "Kaya", 4, 50, 0)], 3)
bills(&[("a", "Kaya", 3, 500, 5), ("b", "Kaya", 4, 70, 0)], 0)
bills(&[], 3)
