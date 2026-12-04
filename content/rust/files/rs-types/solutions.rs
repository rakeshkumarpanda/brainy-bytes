// 2.2 Data types: numbers, chars, tuples and arrays
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: A score that never overflows =====
fn add_bonus(score: u8, bonus: u8) -> u8 {
    score.saturating_add(bonus)
}

// ===== Task 2: Average of an array =====
fn average(marks: [u32; 5]) -> f64 {
    let mut sum = 0;
    for m in marks {
        sum += m;
    }
    sum as f64 / 5.0
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: A score that never overflows");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", add_bonus(200, 50)))); let w = format!("{:?}", 250u8); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", add_bonus(250, 10)))); let w = format!("{:?}", 255u8); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", add_bonus(0, 0)))); let w = format!("{:?}", 0u8); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: Average of an array");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average([80, 90, 70, 60, 100])))); let w = String::from(r#"80.0"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average([1, 2, 3, 4, 5])))); let w = String::from(r#"3.0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average([0, 0, 0, 0, 1])))); let w = String::from(r#"0.2"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
