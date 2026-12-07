// 3.3 Shared state: Mutex, Arc and atomics
// Example "rwlock" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::RwLock;

fn main() {
    let prices = RwLock::new(vec![40, 25, 60]);
    {
        let r1 = prices.read().unwrap();   // many readers at once are fine
        let r2 = prices.read().unwrap();
        println!("two readers see {} and {} items", r1.len(), r2.len());
        println!("can a writer get in now: {}", prices.try_write().is_ok());
    }
    {
        let mut w = prices.write().unwrap(); // one writer, nobody else
        w.push(15);
        println!("can a reader get in now: {}", prices.try_read().is_ok());
    }
    println!("after writing: {:?}", prices.read().unwrap());
}
