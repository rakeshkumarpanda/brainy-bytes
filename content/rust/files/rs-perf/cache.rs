// 5.1 Performance
// Example "cache" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::hint::black_box;
use std::time::Instant;

fn main() {
    const N: usize = 4096;
    let grid: Vec<u32> = (0..N * N).map(|i| (i % 7) as u32).collect();   // 64 MB, row after row
    let grid = black_box(grid);                      // stop the optimiser guessing the contents

    let t = Instant::now();
    let mut sum = 0u64;
    for r in 0..N {
        for c in 0..N {
            sum += grid[r * N + c] as u64;           // next item is right beside the last
        }
    }
    let rows = t.elapsed();

    let t = Instant::now();
    let mut sum2 = 0u64;
    for c in 0..N {
        for r in 0..N {
            sum2 += grid[r * N + c] as u64;          // next item is 16 KB away
        }
    }
    let cols = t.elapsed();

    println!("same answer: {}", black_box(sum) == black_box(sum2));
    println!("row by row is faster: {}", rows < cols);
    println!("column by column is at least twice as slow: {}", cols > rows * 2);
}
