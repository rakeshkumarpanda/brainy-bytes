// 1.5 Collections: Vec, String and HashMap
// Example "grow" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut v: Vec<i32> = Vec::new();
    let mut last = v.capacity();
    println!("start: len 0, capacity {last}");
    for i in 1..=20 {
        v.push(i);
        if v.capacity() != last {
            last = v.capacity();
            println!("push {i:>2}: capacity grows to {last}");
        }
    }
    let mut bytes: Vec<u8> = Vec::new();
    bytes.push(1);
    println!("a Vec<u8> starts with capacity {}", bytes.capacity());

    let mut ready: Vec<i32> = Vec::with_capacity(100);
    for i in 0..100 {
        ready.push(i);
    }
    println!("with_capacity(100) after 100 pushes: capacity {}", ready.capacity());
}
