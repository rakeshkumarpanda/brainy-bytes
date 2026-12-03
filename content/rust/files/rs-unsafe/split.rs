// 3.5 Unsafe Rust and FFI
// Example "split" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::slice;

fn split_at_mut(values: &mut [i32], mid: usize) -> (&mut [i32], &mut [i32]) {
    let len = values.len();
    let ptr = values.as_mut_ptr();
    assert!(mid <= len, "mid {mid} is past the end {len}");   // the check that makes it safe
    // SAFETY: mid <= len, so both halves are inside the slice and do not overlap.
    unsafe {
        (
            slice::from_raw_parts_mut(ptr, mid),
            slice::from_raw_parts_mut(ptr.add(mid), len - mid),
        )
    }
}

fn main() {
    let mut v = vec![1, 2, 3, 4, 5, 6];
    let (a, b) = split_at_mut(&mut v, 2);
    a[0] = 100;      // two &mut into one Vec at once, safely
    b[0] = 300;
    println!("{v:?}");
}
