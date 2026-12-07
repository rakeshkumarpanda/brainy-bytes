// 3.2 Threads and message passing
// Example "move" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::thread;

fn main() {
    let v = vec![1, 2, 3];
    let handle = thread::spawn(move || {
        let total: i32 = v.iter().sum();
        println!("Here's a vector: {v:?}, total {total}");
        total * 10                        // a thread can return a value
    });
    let result = handle.join().unwrap();  // join gives it back
    println!("the thread returned {result}");
}
