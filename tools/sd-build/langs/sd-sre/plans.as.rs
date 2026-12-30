//== starter
enum Action {
    Set,
    Clean,
}
use Action::{Clean, Set};

fn apply(writes: &[(u32, Action)]) -> (u32, Vec<u32>) {
    // your code here
    (99, vec![])
}
//== solution
use std::collections::BTreeSet;

enum Action {
    Set,
    Clean,
}
use Action::{Clean, Set};

fn apply(writes: &[(u32, Action)]) -> (u32, Vec<u32>) {
    let mut active = 0;
    let mut known = BTreeSet::new(); // a BTreeSet keeps its numbers sorted
    let mut deleted = BTreeSet::new();
    for (plan, action) in writes {
        match action {
            Set => {
                known.insert(*plan);
                active = active.max(*plan);
            }
            Clean => {
                deleted.extend(known.iter().filter(|p| *p < plan && **p != active));
                known.retain(|p| p >= plan || *p == active);
            }
        }
    }
    (active, deleted.into_iter().collect())
}
//== tests
apply(&[(1, Set), (4, Set), (2, Set), (4, Clean)])
apply(&[(1, Set), (3, Clean)])
apply(&[(2, Set), (1, Set)])
apply(&[])
apply(&[(1, Set), (2, Set), (3, Set), (3, Clean), (5, Set), (5, Clean)])
