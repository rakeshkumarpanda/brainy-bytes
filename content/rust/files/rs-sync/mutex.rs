// 3.3 Shared state: Mutex, Arc and atomics
// Example "mutex" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::Mutex;

fn main() {
    let m = Mutex::new(5);
    {
        let mut num = m.lock().unwrap();   // a MutexGuard: the key to the box
        *num += 1;
        println!("inside the lock: {num}");
    }                                      // guard dropped here, lock released
    println!("after the block: {m:?}");
    let value = m.into_inner().unwrap();   // take the value out when nobody else can lock
    println!("final value {value}");
}
