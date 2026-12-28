//== starter
/// Gives the numbers that were shown, the new have, and the missing numbers.
fn receive(have: u32, incoming: &[u32]) -> (Vec<u32>, u32, Vec<u32>) {
    // your code here
    (vec![], 0, vec![])
}
//== solution
use std::collections::BTreeSet;

/// Gives the numbers that were shown, the new have, and the missing numbers.
fn receive(mut have: u32, incoming: &[u32]) -> (Vec<u32>, u32, Vec<u32>) {
    let mut waiting = BTreeSet::new();
    let mut shown = Vec::new();
    for &n in incoming {
        if n > have {
            waiting.insert(n); // a set keeps a double only once
        }
        // remove says true if the next number was there
        while waiting.remove(&(have + 1)) {
            have += 1;
            shown.push(have);
        }
    }
    let top = waiting.last().copied().unwrap_or(have);
    let missing = (have + 1..top).filter(|n| !waiting.contains(n)).collect();
    (shown, have, missing)
}
//== tests
receive(50, &[51, 52, 53])
receive(50, &[52, 51, 52, 54])
receive(50, &[49, 50])
receive(0, &[3, 2, 5])
receive(0, &[3, 2, 1])
