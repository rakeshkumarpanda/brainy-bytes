// 3.2 Threads and message passing
// Example "multi" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::mpsc;
use std::thread;
use std::time::Duration;

fn main() {
    let (tx, rx) = mpsc::channel();
    let mut handles = vec![];
    for (name, delay) in [("A", 3), ("B", 5)] {
        let tx = tx.clone();               // each producer gets its own sender
        handles.push(thread::spawn(move || {
            for i in 1..=3 {
                tx.send(format!("{name}{i}")).unwrap();
                thread::sleep(Duration::from_millis(delay));
            }
        }));
    }
    drop(tx);                              // drop main's sender, or the loop never ends

    let all: Vec<String> = rx.iter().collect();
    println!("{} messages: {all:?}", all.len());
    for h in handles {
        h.join().unwrap();
    }
}
