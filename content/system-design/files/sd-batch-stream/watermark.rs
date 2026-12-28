// 5.4 Batch and stream processing
// Program "watermark" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 watermark.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

use std::collections::{BTreeMap, HashMap, HashSet};

const EVENTS: [(char, i32, i32); 11] = [
    ('A', 1, 5), ('B', 2, 1), ('A', 4, 2), ('A', 7, 3), ('B', 6, 4), ('A', 12, 1),
    ('B', 3, 8), ('B', 11, 2), ('A', 9, 6), ('B', 16, 1), ('A', 17, 1),
]; // (source, minute, rupees)
const SIZE: i32 = 5;

/// slack: how far a source may be out of order. allowed: how long a closed window can still be corrected.
fn run(slack: i32, allowed: i32) -> (Vec<String>, i32) {
    let mut seen = HashMap::from([('A', 0), ('B', 0)]);
    let mut open = BTreeMap::new(); // a BTreeMap keeps the windows in order
    let (mut closed, mut out) = (HashSet::new(), vec![]);
    let (mut dropped, mut mark) = (0, 0);
    for (source, minute, rupees) in EVENTS {
        let start = minute - minute % SIZE;
        if start + SIZE + allowed <= mark {
            dropped += rupees; // nobody waits for this window any more
        } else {
            let sum = open.entry(start).or_insert(0);
            *sum += rupees;
            if closed.contains(&start) {
                out.push(format!("{start}: corrected to {sum}"));
            }
        }
        seen.entry(source).and_modify(|newest| *newest = minute.max(*newest));
        let slowest = seen.values().min().copied().unwrap_or(0);
        mark = mark.max(slowest - slack); // the slowest source decides
        for (&s, sum) in &open {
            if s + SIZE <= mark && closed.insert(s) {
                out.push(format!("{s}: {sum}"));
            }
        }
    }
    (out, dropped)
}

fn main() {
    for (slack, allowed) in [(0, 0), (4, 0), (0, 5)] {
        let (out, dropped) = run(slack, allowed);
        println!("slack {slack}, allowed lateness {allowed}: {} | dropped {dropped}", out.join(", "));
    }
}
