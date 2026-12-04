// 3.5 Unsafe Rust and FFI
// Example "sendtrait" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::thread;

struct Pixels {
    ptr: *mut u8,      // raw pointers are not Send, so this struct is not Send either
    len: usize,
}

// SAFETY: Pixels owns its buffer alone and only one thread uses it at a time.
unsafe impl Send for Pixels {}

fn main() {
    let mut data = vec![1u8, 2, 3, 4];
    let px = Pixels { ptr: data.as_mut_ptr(), len: data.len() };
    let total = thread::scope(|s| {
        s.spawn(move || {
            let px = px;   // move the whole struct in, not just its fields
            let view = unsafe { std::slice::from_raw_parts(px.ptr, px.len) };
            view.iter().map(|&b| b as u32).sum::<u32>()
        })
        .join()
        .unwrap()
    });
    println!("sum computed in another thread: {total}");
}
