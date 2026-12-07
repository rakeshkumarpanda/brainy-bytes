// 5.5 Rust careers and the road ahead
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: How ready am I =====
fn match_percent(have: &[&str], need: &[&str]) -> u32 {
    if need.is_empty() {
        return 100;
    }
    let got = need.iter().filter(|s| have.contains(s)).count();
    (got * 100 / need.len()) as u32
}

// ===== Task 2: Weeks for a plan =====
fn weeks_needed(hours: &[u32], per_week: u32) -> Option<u32> {
    let total: u32 = hours.iter().sum();
    if per_week == 0 {
        return None;
    }
    Some(total.div_ceil(per_week))
}

// ===== Task 3: The week each chapter ends =====
fn finish_weeks(chapters: &[u32], per_week: u32) -> Vec<u32> {
    chapters
        .iter()
        .scan(0, |total, &h| {
            *total += h;
            Some(total.div_ceil(per_week))
        })
        .collect()
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: How ready am I");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", match_percent(&["traits", "async"], &["traits", "async", "sql", "axum"])))); let w = String::from(r#"50"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", match_percent(&["a"], &["a", "b", "c"])))); let w = String::from(r#"33"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", match_percent(&[], &[])))); let w = String::from(r#"100"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: Weeks for a plan");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", weeks_needed(&[18, 24, 32, 32, 20], 8)))); let w = String::from(r#"Some(16)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", weeks_needed(&[10], 5)))); let w = String::from(r#"Some(2)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", weeks_needed(&[10], 0)))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: The week each chapter ends");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", finish_weeks(&[3, 3, 4, 6], 5)))); let w = String::from(r#"[1, 2, 2, 4]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", finish_weeks(&[8, 8], 8)))); let w = String::from(r#"[1, 2]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", finish_weeks(&[], 4)))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
