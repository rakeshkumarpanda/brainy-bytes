// 3.1 Functions, statements and expressions
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Bus fare with early return =====
fn fare(km: u32) -> u32 {
    if km <= 2 {
        return 10;
    }
    10 + (km - 2) * 5
}

// ===== Task 2: Return a tuple =====
fn sum_and_avg(values: &[i32]) -> (i32, f64) {
    let mut sum = 0;
    for v in values {
        sum += v;
    }
    (sum, sum as f64 / values.len() as f64)
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Bus fare with early return");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", fare(1)))); let w = format!("{:?}", 10u32); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", fare(2)))); let w = format!("{:?}", 10u32); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", fare(5)))); let w = format!("{:?}", 25u32); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", fare(0)))); let w = format!("{:?}", 10u32); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
    println!("Task 2: Return a tuple");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sum_and_avg(&[2, 4, 6])))); let w = String::from(r#"(12, 4.0)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sum_and_avg(&[5])))); let w = String::from(r#"(5, 5.0)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sum_and_avg(&[1, 2])))); let w = String::from(r#"(3, 1.5)"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
