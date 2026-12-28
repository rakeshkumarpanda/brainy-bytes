// 2.5 Queues and async work
// Program "press" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 press.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Too much work, for ever. A queue without a limit against a queue with one.
use std::collections::VecDeque;

const SECONDS: u32 = 60;
const ARRIVE: u32 = 12;
const CAPACITY: usize = 10;
const PATIENCE: u32 = 5;

#[derive(Default)]
struct Outcome {
    good: u32,
    late: u32,
    refused: u32,
    waiting: usize,
}

fn run(limit: Option<usize>) -> Outcome {
    let mut queue = VecDeque::new();
    let mut result = Outcome::default();
    for now in 0..SECONDS {
        for _ in 0..ARRIVE {
            if limit.is_some_and(|limit| queue.len() >= limit) {
                result.refused += 1; // an honest and immediate no
            } else {
                queue.push_back(now); // remember when it came
            }
        }
        for came in queue.drain(..CAPACITY.min(queue.len())) {
            if now - came <= PATIENCE {
                result.good += 1;
            } else {
                result.late += 1; // work for somebody who has left
            }
        }
    }
    result.waiting = queue.len();
    result
}

fn main() {
    println!("limit    in time   too late   refused   still waiting");
    for limit in [None, Some(200), Some(50), Some(10)] {
        let name = limit.map_or("none".to_string(), |limit| limit.to_string());
        let r = run(limit);
        println!("{name:>5}  {:8} {:10} {:9} {:15}", r.good, r.late, r.refused, r.waiting);
    }
}
