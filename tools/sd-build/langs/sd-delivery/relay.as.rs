//== starter
/// Returns two lists: what is in the log, and what a reader with an inbox has handled.
fn carry(notes: &[u32], batch: usize, crashes: &[u32]) -> (Vec<u32>, Vec<u32>) {
    // your code here
    (vec![], vec![])
}
//== solution
use std::collections::HashSet;

/// Returns two lists: what is in the log, and what a reader with an inbox has handled.
fn carry(notes: &[u32], batch: usize, crashes: &[u32]) -> (Vec<u32>, Vec<u32>) {
    let (mut outbox, mut log, mut round) = (notes, vec![], 0);
    while !outbox.is_empty() {
        round += 1;
        let (some, rest) = outbox.split_at(batch.min(outbox.len()));
        log.extend_from_slice(some);
        if !crashes.contains(&round) {
            outbox = rest;
        }
    }
    let mut inbox = HashSet::new();
    let handled = log.iter().copied().filter(|event| inbox.insert(*event)).collect();
    (log, handled)
}
//== tests
carry(&[1, 2, 3], 2, &[])
carry(&[1, 2, 3], 2, &[1])
carry(&[1, 2, 3], 3, &[1, 2])
carry(&[5, 6], 1, &[2])
carry(&[], 2, &[1])
