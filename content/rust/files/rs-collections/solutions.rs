// 1.5 Collections: Vec, String and HashMap
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Average of a list =====
fn average(nums: &[f64]) -> Option<f64> {
    if nums.is_empty() {
        return None;
    }
    let sum: f64 = nums.iter().sum();
    Some(sum / nums.len() as f64)
}

// ===== Task 2: Count letters =====
use std::collections::HashMap;

fn letter_count(s: &str) -> Vec<(char, usize)> {
    let mut map = HashMap::new();
    for c in s.chars().filter(|c| c.is_alphabetic()) {
        *map.entry(c).or_insert(0) += 1;
    }
    let mut pairs: Vec<(char, usize)> = map.into_iter().collect();
    pairs.sort();
    pairs
}

// ===== Task 3: Remove duplicates, keep order =====
use std::collections::HashSet;

fn unique(items: &[i32]) -> Vec<i32> {
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for &x in items {
        if seen.insert(x) {
            out.push(x);
        }
    }
    out
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Average of a list");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average(&[2.0, 4.0, 6.0])))); let w = String::from(r#"Some(4.0)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average(&[])))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average(&vec![1.5])))); let w = String::from(r#"Some(1.5)"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: Count letters");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", letter_count("banana")))); let w = String::from(r#"[('a', 3), ('b', 1), ('n', 2)]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", letter_count("a a!")))); let w = String::from(r#"[('a', 2)]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", letter_count("")))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: Remove duplicates, keep order");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", unique(&[3, 1, 3, 2, 1])))); let w = String::from(r#"[3, 1, 2]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", unique(&[])))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", unique(&[7, 7, 7])))); let w = String::from(r#"[7]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
