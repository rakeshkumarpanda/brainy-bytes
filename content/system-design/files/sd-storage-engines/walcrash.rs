// 3.3 Logs, LSM trees and B-trees
// Program "walcrash" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 walcrash.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two transfers between accounts, and a power failure at every possible moment.
use std::collections::{HashMap, HashSet};

#[derive(Clone, Copy)]
enum Step {
    Log { tx: usize, page: char, value: i32 },
    ChangeMemory { page: char, value: i32 },
    WritePage(char),
    LogCommit(usize),
    Answer(usize),
}
use Step::*;

type Accounts = (i32, i32);
const WANT: [Accounts; 3] = [(5, 3), (4, 4), (1, 7)]; // the accounts after 0, 1 and 2 transfers

fn steps(use_log: bool) -> Vec<Step> {
    let mut steps = vec![];
    for (tx, change) in [(1, [('a', 4), ('b', 4)]), (2, [('a', 1), ('b', 7)])] {
        for (page, value) in change {
            steps.extend([Log { tx, page, value }, ChangeMemory { page, value }]);
        }
        if !use_log {
            // without a log the pages must go out before we answer
            steps.extend([WritePage('a'), WritePage('b')]);
        }
        steps.extend([LogCommit(tx), Answer(tx)]);
    }
    steps.extend([WritePage('a'), WritePage('b')]); // with a log the pages may go out much later
    steps
}

fn run(crash_after: usize, use_log: bool) -> (bool, Accounts) {
    let mut memory = HashMap::from([('a', 5), ('b', 3)]);
    let mut disk = memory.clone(); // the pages in their places
    let mut log = vec![]; // log on disk
    let mut answered = 0; // how many transfers were confirmed to the customer

    // the power fails after some of the steps, memory is lost
    for step in steps(use_log).into_iter().take(crash_after) {
        match step {
            Log { .. } | LogCommit(_) => log.push(step),
            ChangeMemory { page, value } => {
                memory.insert(page, value);
            }
            WritePage(page) => {
                disk.insert(page, memory[&page]);
            }
            Answer(tx) => answered = tx,
        }
    }
    if use_log {
        let done: HashSet<usize> = log.iter().filter_map(|line| if let LogCommit(tx) = line { Some(*tx) } else { None }).collect();
        // recovery: repeat what was committed
        for line in &log {
            if let Log { tx, page, value } = line
                && done.contains(tx)
            {
                disk.insert(*page, *value);
            }
        }
    }
    let now = (disk[&'a'], disk[&'b']);
    // no transfer is half done, and nothing is lost that was confirmed
    (WANT[answered..].contains(&now), now)
}

fn main() {
    for use_log in [false, true] {
        let mut bad = vec![];
        for n in 1..=16 {
            let (ok, now) = run(n, use_log);
            if !ok {
                bad.push((n, now));
            }
        }
        println!("{} {} of 16 moments are bad {bad:?}", if use_log { "with log:" } else { "no log:  " }, bad.len());
    }
}
