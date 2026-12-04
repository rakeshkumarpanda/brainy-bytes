// 2.6 Iterators: lazy chains of work
// Example "chain" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let v = vec![1, 2, 3, 4, 5, 6, 7, 8];
    let result: Vec<i32> = v
        .iter()
        .filter(|&&x| {
            println!("  filter looks at {x}");
            x % 2 == 0
        })
        .map(|&x| x * x)
        .take(2)
        .collect();
    println!("{result:?}");
}
