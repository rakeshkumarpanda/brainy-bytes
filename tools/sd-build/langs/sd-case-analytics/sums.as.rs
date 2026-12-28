//== starter
use std::collections::BTreeMap;

type Counts = BTreeMap<u32, u32>; // minute -> clicks

/// clicks: id, happened, arrived
fn sums(clicks: &[(&str, u32, u32)], wait: u32) -> (Counts, Counts) {
    // your code here
    (Counts::from([(99, 0)]), Counts::new())
}
//== solution
use std::collections::{BTreeMap, HashSet};

type Counts = BTreeMap<u32, u32>; // minute -> clicks

/// clicks: id, happened, arrived
fn sums(clicks: &[(&str, u32, u32)], wait: u32) -> (Counts, Counts) {
    let (mut live, mut late) = (Counts::new(), Counts::new());
    let mut seen = HashSet::new();
    for &(id, happened, arrived) in clicks {
        if !seen.insert(id) {
            continue; // insert says false if the id was there already
        }
        let minute = happened / 60;
        let counts = if arrived <= (minute + 1) * 60 + wait { &mut live } else { &mut late };
        *counts.entry(minute).or_insert(0) += 1;
    }
    (live, late)
}
//== tests
sums(&[("a", 5, 7), ("b", 50, 66), ("b", 50, 68), ("c", 62, 63), ("d", 58, 95)], 10)
sums(&[("a", 59, 70), ("b", 59, 71)], 10)
sums(&[("a", 1, 200), ("a", 1, 201)], 0)
sums(&[], 10)
