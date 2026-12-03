// 1.5 Collections: Vec, String and HashMap
// Example "others" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::collections::{BTreeMap, BinaryHeap, HashSet, VecDeque};

fn main() {
    let mut queue = VecDeque::new();       // a line at a ticket counter
    queue.push_back("Asha");
    queue.push_back("Ravi");
    queue.push_front("VIP");
    println!("next served: {:?}, then {:?}", queue.pop_front(), queue.pop_front());

    let mut seen = HashSet::new();
    for id in [3, 1, 3, 2, 1] {
        if !seen.insert(id) {
            println!("{id} is a duplicate");
        }
    }

    let mut marks = BTreeMap::new();       // keeps keys sorted
    marks.insert("maths", 91);
    marks.insert("art", 78);
    marks.insert("science", 85);
    println!("{marks:?}");

    let mut heap = BinaryHeap::from(vec![4, 9, 1, 7]);   // a max heap
    println!("largest first: {:?} {:?}", heap.pop(), heap.pop());
}
