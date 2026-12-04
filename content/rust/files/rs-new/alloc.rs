// 5.4 What is new in Rust
// Example "alloc" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

// Custom allocators are stable since Rust 1.100: a collection can use your allocator.
use std::alloc::{AllocError, Allocator, Global, Layout};
use std::cell::Cell;
use std::ptr::NonNull;

struct Counting<'a> {
    calls: &'a Cell<usize>,
    bytes: &'a Cell<usize>,
}

unsafe impl Allocator for Counting<'_> {
    fn allocate(&self, layout: Layout) -> Result<NonNull<[u8]>, AllocError> {
        self.calls.set(self.calls.get() + 1);
        self.bytes.set(self.bytes.get() + layout.size());
        Global.allocate(layout)            // the normal heap does the real work
    }
    unsafe fn deallocate(&self, ptr: NonNull<u8>, layout: Layout) {
        unsafe { Global.deallocate(ptr, layout) }
    }
}

fn main() {
    let (calls, bytes) = (Cell::new(0), Cell::new(0));
    let mut grow: Vec<u32, _> = Vec::new_in(Counting { calls: &calls, bytes: &bytes });
    for i in 0..100 {
        grow.push(i);
    }
    println!("push 100 one by one: {} allocations, {} bytes asked for", calls.get(), bytes.get());

    let (calls2, bytes2) = (Cell::new(0), Cell::new(0));
    let mut ready: Vec<u32, _> = Vec::with_capacity_in(100, Counting { calls: &calls2, bytes: &bytes2 });
    ready.extend(0..100);
    println!("with_capacity_in(100): {} allocation, {} bytes", calls2.get(), bytes2.get());

    let b = Box::new_in(7u64, Counting { calls: &calls2, bytes: &bytes2 });
    println!("a Box in the same allocator holds {b}, calls now {}", calls2.get());
}
