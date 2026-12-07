// 1.6 Error handling: panic and Result
// Assignments with starter code. Replace each todo!() and run the file.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Add numbers from text with ? =====
fn sum_all(parts: &[&str]) -> Result<i32, std::num::ParseIntError> {
    todo!()
}

// ===== Task 2: A checked withdraw =====
fn withdraw(balance: u32, amount: u32) -> Result<u32, String> {
    todo!()
}

// ===== Task 3: Missing value to error =====
const PRICES: [(&str, u32); 3] = [("tea", 20), ("coffee", 35), ("cake", 60)];

fn price_of(item: &str) -> Result<u32, String> {
    todo!()
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Add numbers from text with ?");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sum_all(&["1", "2", "3"])))); let w = String::from(r#"Ok(6)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sum_all(&[])))); let w = String::from(r#"Ok(0)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sum_all(&["1", "x"]).is_err()))); let w = String::from(r#"true"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: A checked withdraw");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", withdraw(100, 30)))); let w = String::from(r#"Ok(70)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", withdraw(10, 50)))); let w = String::from(r#"Err("not enough money")"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", withdraw(10, 0)))); let w = String::from(r#"Err("amount must be more than 0")"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: Missing value to error");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", price_of("coffee")))); let w = String::from(r#"Ok(35)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", price_of("juice")))); let w = String::from(r#"Err("no price for juice")"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
}
