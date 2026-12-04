// 5.1 Performance
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Count the regrowths =====
fn regrowths(n: usize) -> usize {
    let mut v = Vec::new();
    let mut last = v.capacity();
    let mut count = 0;
    for i in 0..n {
        v.push(i);
        if v.capacity() != last {
            count += 1;
            last = v.capacity();
        }
    }
    count
}

// ===== Task 2: A cache friendly column sum =====
fn col_sums(grid: &[u32], w: usize) -> Vec<u64> {
    let mut sums = vec![0u64; w];
    for row in grid.chunks(w) {
        for (s, &x) in sums.iter_mut().zip(row) {
            *s += x as u64;
        }
    }
    sums
}

// ===== Task 3: Word counts with fewer allocations =====
use std::collections::HashMap;

fn top_word(text: &str) -> Option<(String, usize)> {
    let lower = text.to_lowercase();
    let mut counts: HashMap<&str, usize> = HashMap::new();
    for w in lower.split_whitespace() {
        *counts.entry(w).or_insert(0) += 1;
    }
    counts
        .into_iter()
        .max_by(|a, b| a.1.cmp(&b.1).then(b.0.cmp(a.0)))
        .map(|(w, n)| (w.to_string(), n))
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Count the regrowths");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", regrowths(0)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", regrowths(1)))); let w = String::from(r#"1"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", regrowths(1000) > 5))); let w = String::from(r#"true"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", regrowths(1000) < 20))); let w = String::from(r#"true"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
    println!("Task 2: A cache friendly column sum");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", col_sums(&[1, 2, 3, 4, 5, 6], 3)))); let w = String::from(r#"[5, 7, 9]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", col_sums(&[7, 8], 2)))); let w = String::from(r#"[7, 8]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", col_sums(&[], 4)))); let w = String::from(r#"[0, 0, 0, 0]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: Word counts with fewer allocations");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", top_word("the cat and the hat")))); let w = String::from(r#"Some(("the", 2))"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", top_word("b a")))); let w = String::from(r#"Some(("a", 1))"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", top_word("")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
