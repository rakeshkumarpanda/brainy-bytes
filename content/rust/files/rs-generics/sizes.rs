// 2.2 Generics: code for many types
// Example "sizes" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::mem::size_of;

struct Wrapper<T> {
    value: T,
}

fn main() {
    println!("Wrapper<u8>: {} byte", size_of::<Wrapper<u8>>());
    println!("Wrapper<u64>: {} bytes", size_of::<Wrapper<u64>>());
    println!("Wrapper<String>: {} bytes", size_of::<Wrapper<String>>());
    println!("Wrapper<[u16; 10]>: {} bytes", size_of::<Wrapper<[u16; 10]>>());
    let w = Wrapper { value: 'x' };
    println!("the char inside is {}", w.value);
}
