//== starter
/// An event is a tuple of the source, the minute and the amount.
type Event = (char, i32, i32);

/// Returns the closed windows as pairs of start and sum, and the dropped sum.
fn stream(events: &[Event], size: i32, slack: i32) -> (Vec<(i32, i32)>, i32) {
    // your code here
    (vec![], 0)
}
//== solution
use std::collections::{BTreeMap, HashMap};

/// An event is a tuple of the source, the minute and the amount.
type Event = (char, i32, i32);

/// Returns the closed windows as pairs of start and sum, and the dropped sum.
fn stream(events: &[Event], size: i32, slack: i32) -> (Vec<(i32, i32)>, i32) {
    // None is smaller than every Some, so a source that has sent nothing holds the watermark at None
    let mut newest: HashMap<char, Option<i32>> = events.iter().map(|&(source, _, _)| (source, None)).collect();
    let mut sums = BTreeMap::new();
    let (mut closed, mut dropped, mut mark) = (vec![], 0, None);
    for &(source, minute, amount) in events {
        let start = minute - minute % size;
        if Some(start + size) <= mark {
            dropped += amount;
        } else {
            *sums.entry(start).or_insert(0) += amount;
        }
        newest.entry(source).and_modify(|seen| *seen = Some(minute).max(*seen));
        let slowest = newest.values().min().copied().flatten();
        mark = mark.max(slowest.map(|minute| minute - slack));
        while let Some(first) = sums.first_entry().filter(|first| Some(first.key() + size) <= mark) {
            closed.push(first.remove_entry());
        }
    }
    (closed, dropped)
}
//== tests
stream(&[('A', 1, 5), ('A', 6, 1)], 5, 0)
stream(&[('A', 1, 5), ('A', 6, 1), ('A', 2, 7)], 5, 0)
stream(&[('A', 1, 5), ('A', 6, 1), ('A', 2, 7), ('A', 8, 1)], 5, 3)
stream(&[('A', 1, 1), ('A', 20, 1), ('B', 3, 1)], 5, 0)
stream(&[('A', 1, 1), ('B', 2, 2), ('A', 12, 3), ('B', 11, 4), ('B', 7, 9)], 5, 0)
stream(&[], 5, 0)
