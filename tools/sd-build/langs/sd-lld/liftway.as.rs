//== starter
fn visits(floor: i32, calls: &[i32]) -> (Vec<i32>, i32) {
    // your code here
    (vec![], -1)
}
//== solution
use std::collections::BTreeSet;

fn visits(floor: i32, calls: &[i32]) -> (Vec<i32>, i32) {
    let waiting: BTreeSet<i32> = calls.iter().copied().collect(); // sorted, and each floor once
    let below: Vec<i32> = waiting.range(..floor).rev().copied().collect();
    let above: Vec<i32> = waiting.range(floor + 1..).copied().collect();
    let down_first = match (below.first(), above.first()) {
        (Some(low), Some(high)) => floor - low <= high - floor,
        (low, _) => low.is_some(),
    };
    let here = waiting.contains(&floor).then_some(floor).into_iter();
    let (first, second) = if down_first { (below, above) } else { (above, below) };
    let order: Vec<i32> = here.chain(first).chain(second).collect();
    let (mut way, mut at) = (0, floor);
    for f in &order {
        way += (f - at).abs();
        at = *f;
    }
    (order, way)
}
//== tests
visits(3, &[5, 2, 8, 1])
visits(4, &[7, 1, 5])
visits(5, &[6, 4, 5, 6])
visits(2, &[])
