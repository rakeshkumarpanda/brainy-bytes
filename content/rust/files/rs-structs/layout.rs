// 1.3 Structs and methods
// Example "layout" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::mem::size_of;

struct Mixed {
    active: bool,
    id: u64,
    age: u8,
    score: u32,
}

#[repr(C)]
struct MixedC {
    active: bool,
    id: u64,
    age: u8,
    score: u32,
}

fn main() {
    println!("data alone: {} bytes", 1 + 8 + 1 + 4);
    println!("Mixed (rustc may reorder): {} bytes", size_of::<Mixed>());
    println!("MixedC (order as written): {} bytes", size_of::<MixedC>());
}
