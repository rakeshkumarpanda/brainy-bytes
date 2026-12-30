// 8.12 Design an LLM gateway and the path to the GPU
// Program "batch" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 batch.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Six requests, a machine with three places. Each request needs as many steps as its answer has words.
use std::collections::{BTreeMap, VecDeque};

const NEED: [(char, u32); 6] = [('a', 2), ('b', 9), ('c', 3), ('d', 2), ('e', 4), ('f', 2)];
const PLACES: usize = 3;

/// The step in which each request was ready, in the order of the names, and the number of all steps.
type Plan = (BTreeMap<char, u32>, u32);

/// A new group starts when everybody in the old one is ready.
fn whole_groups() -> Plan {
    let (mut ready, mut now) = (BTreeMap::new(), 0);
    for group in NEED.chunks(PLACES) {
        for (name, steps) in group {
            ready.insert(*name, now + steps);
        }
        now += group.iter().map(|(_, steps)| *steps).max().unwrap_or(0);
    }
    (ready, now)
}

/// After each step the free places are given away again.
fn step_by_step() -> Plan {
    let (mut ready, mut now) = (BTreeMap::new(), 0);
    let mut line = VecDeque::from(NEED);
    let mut busy: Vec<(char, u32)> = vec![];
    while !line.is_empty() || !busy.is_empty() {
        while busy.len() < PLACES
            && let Some(request) = line.pop_front()
        {
            busy.push(request);
        }
        now += 1;
        for (name, left) in &mut busy {
            *left -= 1;
            if *left == 0 {
                ready.insert(*name, now);
            }
        }
        busy.retain(|(_, left)| *left > 0);
    }
    (ready, now)
}

fn main() {
    let work: u32 = NEED.iter().map(|(_, steps)| steps).sum();
    for (name, (ready, steps)) in [("whole_groups", whole_groups()), ("step_by_step", step_by_step())] {
        let in_use = 100.0 * work as f64 / (steps as usize * PLACES) as f64;
        let wait = ready.values().sum::<u32>() as f64 / 6.0;
        println!("{name} {ready:?}");
        println!("  steps: {steps}  places in use: {in_use:.0} percent  average wait: {wait:.1}");
    }
}
