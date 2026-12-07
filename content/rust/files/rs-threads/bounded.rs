// 3.2 Threads and message passing
// Example "bounded" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::mpsc;
use std::thread;
use std::time::Duration;

fn main() {
    let (tx, rx) = mpsc::sync_channel(2);  // at most 2 waiting messages
    let producer = thread::spawn(move || {
        for job in 1..=5 {
            tx.send(job).unwrap();         // blocks while the queue is full
            println!("queued job {job}");
        }
    });
    thread::sleep(Duration::from_millis(50));
    while let Ok(job) = rx.recv_timeout(Duration::from_millis(100)) {
        println!("  working on job {job}");
    }
    producer.join().unwrap();
    println!("all jobs done");
}
