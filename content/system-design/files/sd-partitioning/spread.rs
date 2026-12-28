// 3.6 Partitioning and sharding
// Program "spread" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add md-5 in it.
// Save the file as src/main.rs and run it with cargo run.

use md5::{Digest, Md5};
use std::collections::BTreeSet;

/// The same text gives the same number on every machine.
fn h(text: &str) -> usize {
    let sum = Md5::digest(text);
    u32::from_be_bytes([sum[12], sum[13], sum[14], sum[15]]) as usize
}

fn show(title: &str, counts: [u32; 4]) {
    println!("{title:34} {}", counts.map(|c| format!("{c:5}")).join(" "));
}

const DAYS: [&str; 3] = ["2026-12-22", "2026-12-23", "2026-12-24"]; // machine 0 below the first border, and so on

fn range_of(key: &str) -> usize {
    DAYS.iter().filter(|&&day| key >= day).count()
}

fn main() {
    // 9,000 orders of one busy hour, 9 to 10 o'clock on 24 December, and four machines
    let mut orders = Vec::new();
    for m in 0..60 {
        for s in (1..60).step_by(2) {
            orders.extend((0..5).map(|n| format!("2026-12-24 09:{m:02}:{s:02} #{n}")));
        }
    }

    let (mut by_range, mut by_hash) = ([0; 4], [0; 4]);
    for key in &orders {
        by_range[range_of(key)] += 1;
        by_hash[h(key) % 4] += 1;
    }
    println!("{},{:03} orders of one hour", orders.len() / 1000, orders.len() % 1000);
    show("ranges of the date", by_range);
    show("hash of the whole key", by_hash);

    // a report for one minute: which machines must be asked?
    let minute: Vec<&String> = orders.iter().filter(|key| key.starts_with("2026-12-24 09:30")).collect();
    println!("one minute has {} orders", minute.len());
    println!("  ranges: machines {:?}", minute.iter().map(|key| range_of(key)).collect::<BTreeSet<_>>());
    println!("  hash:   machines {:?}", minute.iter().map(|key| h(key) % 4).collect::<BTreeSet<_>>());

    // both at once: the hash of the shop chooses the machine, inside it the rows are sorted by time
    let shops: Vec<usize> = (0..40).map(|i| h(&format!("shop-{i}")) % 4).collect();
    let mut load = [0; 4];
    for i in 0..orders.len() {
        load[shops[i % 40]] += 1;
    }
    show("hash of the shop, then the time", load);
    println!("one minute of shop-7: machines [{}]", shops[7]);
}
