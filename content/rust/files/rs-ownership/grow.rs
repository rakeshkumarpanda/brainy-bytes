// 1.1 Ownership: the heart of Rust
// Example "grow" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut s = String::from("hello");
    println!("{s}: len {} capacity {}", s.len(), s.capacity());
    s.push_str(", world!");             // the text grows on the heap
    println!("{s}: len {} capacity {}", s.len(), s.capacity());
    println!("on the stack a String is {} bytes", std::mem::size_of::<String>());
}
