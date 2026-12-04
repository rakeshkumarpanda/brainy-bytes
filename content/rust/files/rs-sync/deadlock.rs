// 3.3 Shared state: Mutex, Arc and atomics
// Example "deadlock" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::{Mutex, TryLockError};

fn main() {
    let account = Mutex::new(100);
    let first = account.lock().unwrap();
    println!("first lock taken, balance {}", *first);
    // calling account.lock() here would wait for ourselves forever
    match account.try_lock() {
        Ok(_) => println!("got it twice"),
        Err(TryLockError::WouldBlock) => println!("second lock would block: a self deadlock"),
        Err(TryLockError::Poisoned(_)) => println!("poisoned"),
    }
    drop(first);
    println!("after drop, try_lock works: {}", account.try_lock().is_ok());
}
