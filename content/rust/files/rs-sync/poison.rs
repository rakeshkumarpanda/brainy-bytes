// 3.3 Shared state: Mutex, Arc and atomics
// Example "poison" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    let data = Arc::new(Mutex::new(vec![1, 2, 3]));
    let d = Arc::clone(&data);
    let r = thread::spawn(move || {
        let mut v = d.lock().unwrap();
        v.push(4);
        panic!("something went wrong halfway");   // panics while holding the lock
    })
    .join();
    println!("the thread panicked: {}", r.is_err());
    match data.lock() {
        Ok(v) => println!("fine: {v:?}"),
        Err(poisoned) => {
            println!("the mutex is poisoned");
            let v = poisoned.into_inner();        // we can still look, carefully
            println!("data left behind: {:?}", *v);
        }
    }
}
