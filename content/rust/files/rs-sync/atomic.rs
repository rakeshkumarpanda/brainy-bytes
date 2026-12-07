// 3.3 Shared state: Mutex, Arc and atomics
// Example "atomic" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn main() {
    let visits = AtomicUsize::new(0);      // no Mutex, no Arc needed with scope
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for _ in 0..1000 {
                    visits.fetch_add(1, Ordering::Relaxed);
                }
            });
        }
    });
    println!("page visits: {}", visits.load(Ordering::Relaxed));
    let old = visits.swap(0, Ordering::Relaxed);
    println!("reset: was {old}, now {}", visits.load(Ordering::Relaxed));
}
