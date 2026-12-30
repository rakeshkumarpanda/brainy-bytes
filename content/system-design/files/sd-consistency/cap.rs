// 4.3 Consistency: what readers may expect
// Program "cap" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 cap.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A line between two halves is cut for 10 of 60 seconds. What do users on both sides get?
use std::ops::Range;

const CUT: Range<u32> = 20..30; // the seconds of the cut
const BIG: usize = 0; // the two sides
const SMALL: usize = 1;

#[derive(Clone, Copy, Default, PartialEq)]
struct Change {
    n: u32, // its number, which rises with the time
    second: u32,
}

fn day(refuse: bool) -> String {
    let mut sides = [[Change::default(); 5]; 2]; // the last change of each of 5 records, on both sides
    let (mut served, mut refused, mut conflicts, mut n) = (0, 0, 0, 0);
    for second in 0..60 {
        let apart = CUT.contains(&second);
        if second == CUT.end {
            // the line is back: compare and join
            for record in 0..5 {
                let (a, b) = (sides[BIG][record], sides[SMALL][record]);
                if a != b && CUT.contains(&a.second) && CUT.contains(&b.second) {
                    conflicts += 1;
                }
                let newest = if a.n > b.n { a } else { b };
                sides[BIG][record] = newest;
                sides[SMALL][record] = newest;
            }
        }
        for (side, count) in [(BIG, 7), (SMALL, 3)] {
            for _ in 0..count {
                n += 1;
                let record = n as usize % 5;
                if apart && refuse && side == SMALL {
                    refused += 1; // this side has no majority
                    continue;
                }
                served += 1;
                sides[side][record] = Change { n, second };
                if !apart {
                    sides[1 - side][record] = Change { n, second }; // the other side hears it at once
                }
            }
        }
    }
    format!("served {served}, refused {refused}, records in conflict {conflicts}")
}

fn main() {
    println!("the minority refuses:   {}", day(true));
    println!("both sides go on:       {}", day(false));

    println!("\nno cut at all: how long does one write take?");
    let mut to_copy = [2, 70, 140]; // ms there and back to each of three copies
    to_copy.sort();
    println!("  answer after the nearest copy: {} ms", to_copy[0]);
    println!("  answer after a majority:       {} ms", to_copy[1]);
}
