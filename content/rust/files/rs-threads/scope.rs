// 3.2 Threads and message passing
// Example "scope" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::thread;

fn main() {
    let marks = vec![91, 78, 85, 62, 99, 70];
    let (left, right) = marks.split_at(marks.len() / 2);

    let (a, b) = thread::scope(|s| {
        let h1 = s.spawn(|| left.iter().sum::<i32>());     // borrows, no move needed
        let h2 = s.spawn(|| right.iter().sum::<i32>());
        (h1.join().unwrap(), h2.join().unwrap())
    });                                                     // every scoped thread is joined here
    println!("left half {a}, right half {b}, total {}", a + b);
    println!("marks is still ours: {marks:?}");
    let cores = thread::available_parallelism().map(|n| n.get()).unwrap_or(1);
    println!("at least one core found: {}", cores >= 1);
}
