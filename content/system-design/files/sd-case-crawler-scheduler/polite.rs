// 8.9 Design a web crawler and a job scheduler
// Program "polite" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 polite.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Twelve pages on four sites. One fetch takes 1 second, and a site may be asked again only after 10 seconds.
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};

const FETCH: u32 = 1;
const GAP: u32 = 10;

fn main() {
    let pages = [("big", 6), ("news", 3), ("blog", 2), ("shop", 1)];

    // One line for all: take the next address, and wait if its site needs a rest.
    let mut now = 0;
    let mut rested = HashMap::new();
    for (site, count) in pages {
        for _ in 0..count {
            now = now.max(*rested.get(site).unwrap_or(&0));
            rested.insert(site, now + GAP);
            now += FETCH;
        }
    }
    println!("one line for all:      {now} seconds");

    // One line for each site, and a heap that knows which site may be asked first.
    let mut left = HashMap::from(pages);
    let mut heap: BinaryHeap<_> = pages.iter().map(|(site, _)| Reverse((0, *site))).collect();
    let mut order = Vec::new();
    now = 0;
    while let Some(Reverse((ready, site))) = heap.pop() {
        now = now.max(ready);
        order.push(site);
        if let Some(count) = left.get_mut(site) {
            *count -= 1;
            if *count > 0 {
                heap.push(Reverse((now + GAP, site)));
            }
        }
        now += FETCH;
    }
    println!("one line for each site: {now} seconds");
    println!("order: {}", order.join(" "));
}
