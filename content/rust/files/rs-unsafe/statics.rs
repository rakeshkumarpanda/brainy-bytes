// 3.5 Unsafe Rust and FFI
// Example "statics" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::atomic::{AtomicU32, Ordering};

static GREETING: &str = "hello";      // immutable statics are safe
static mut CALLS: u32 = 0;            // mutable statics need unsafe
static SAFE_CALLS: AtomicU32 = AtomicU32::new(0);

fn count() {
    unsafe { CALLS += 1; }            // fine on one thread, a data race on many
    SAFE_CALLS.fetch_add(1, Ordering::Relaxed);
}

fn main() {
    for _ in 0..3 {
        count();
    }
    let calls = unsafe { CALLS };     // copy it out, no reference to a static mut
    println!("{GREETING}: CALLS = {calls}, SAFE_CALLS = {}", SAFE_CALLS.load(Ordering::Relaxed));
}
