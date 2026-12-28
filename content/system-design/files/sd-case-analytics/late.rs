// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "late" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 late.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Clicks of one ad: when it happened and when it reached us, in seconds. Minutes are closed, late clicks go aside.
use std::collections::BTreeMap;

const WAIT: u32 = 15; // seconds that we wait after the end of a minute

fn main() {
    let mut clicks = [(5, 6), (31, 33), (58, 61), (64, 65), (55, 72), (90, 91), (40, 200), (130, 131), (118, 140)];
    clicks.sort_by_key(|(_, arrived)| *arrived);

    let mut live: BTreeMap<u32, u32> = BTreeMap::new(); // minute -> clicks
    let mut late = Vec::new();
    for (happened, arrived) in clicks {
        let minute = happened / 60;
        if arrived <= (minute + 1) * 60 + WAIT {
            *live.entry(minute).or_insert(0) += 1; // the minute was still open
        } else {
            late.push((minute, arrived));
        }
    }
    println!("shown on the screen: {live:?}");
    println!("came too late:       {late:?}");

    let mut bill = live.clone();
    for (minute, _) in late {
        *bill.entry(minute).or_insert(0) += 1; // the nightly count reads everything again
    }
    println!("on the bill:         {bill:?}");
    let missing = |minute, count| count - live.get(minute).unwrap_or(&0);
    let correction: BTreeMap<_, _> =
        bill.iter().map(|(minute, count)| (minute, missing(minute, count))).filter(|(_, n)| *n != 0).collect();
    println!("correction:          {correction:?}");
}
