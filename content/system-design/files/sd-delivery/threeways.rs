// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "threeways" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 threeways.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

use std::collections::HashSet;

struct Random(u64);

impl Random {
    /// A number from 0 up to 1.
    fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
}

#[derive(PartialEq)]
enum Way {
    SaveFirst,
    WorkFirst,
    RememberIds,
}

/// Each event is worth 10 rupees. The worker may crash between its two steps.
fn run(way: Way, events: u32, crash: f64, seed: u64) -> (u32, i32) {
    let mut random = Random(seed);
    let mut seen = HashSet::new();
    let (mut total, mut deliveries) = (0, 0);
    for event in 0..events {
        loop {
            // until the place behind this event is saved
            deliveries += 1;
            let crashed = random.next() < crash;
            if way == Way::SaveFirst {
                if !crashed {
                    total += 10;
                }
                break; // the place is saved, whatever happened to the work
            }
            if way == Way::WorkFirst || !seen.contains(&event) {
                total += 10;
                seen.insert(event); // in one transaction with the work
            }
            if !crashed {
                break;
            }
        }
    }
    (deliveries, total)
}

fn main() {
    for (name, way) in [
        ("save the place first", Way::SaveFirst),
        ("work first", Way::WorkFirst),
        ("work first, remember ids", Way::RememberIds),
    ] {
        let (deliveries, total) = run(way, 1000, 0.05, 4);
        println!("{name:25} {deliveries} deliveries  {total:6} rupees  off by {:+}", total - 10_000);
    }
}
