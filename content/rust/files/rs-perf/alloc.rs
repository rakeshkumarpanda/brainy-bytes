// 5.1 Performance
// Example "alloc" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut grown = Vec::new();
    let mut moves = 0;
    let mut last = grown.capacity();
    for i in 0..1000 {
        grown.push(i);
        if grown.capacity() != last {           // a new, bigger buffer was allocated
            moves += 1;
            last = grown.capacity();
        }
    }
    println!("push 1000 items one by one: {moves} allocations, capacity now {}", grown.capacity());

    let mut ready: Vec<i32> = Vec::with_capacity(1000);
    let before = ready.capacity();
    for i in 0..1000 {
        ready.push(i);
    }
    println!("with_capacity(1000): capacity before {before}, after {}, so 1 allocation", ready.capacity());
}
