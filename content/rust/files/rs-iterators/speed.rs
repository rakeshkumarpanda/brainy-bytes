// 2.6 Iterators: lazy chains of work
// Example "speed" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::Instant;

fn main() {
    let data: Vec<u64> = (0..10_000_000).collect();

    let t = Instant::now();
    let mut loop_sum = 0;
    for i in 0..data.len() {
        if data[i] % 3 == 0 {
            loop_sum += data[i] * 2;
        }
    }
    let loop_time = t.elapsed();

    let t = Instant::now();
    let iter_sum: u64 = data.iter().filter(|&&x| x % 3 == 0).map(|x| x * 2).sum();
    let iter_time = t.elapsed();

    println!("same answer: {}", loop_sum == iter_sum);
    println!("loop: {loop_time:?}, iterator: {iter_time:?} (built with -O)");
}
