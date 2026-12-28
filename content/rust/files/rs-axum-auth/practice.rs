// A.3 Logins in Axum: passwords, sessions, tokens and permissions
// Assignments with starter code. Replace each todo!() and run the file.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Which answer =====
fn answer(logged_in: bool, role: &str, needs: &str, exists: bool, owner: bool) -> u16 {
    todo!()
}

// ===== Task 2: Check the claims =====
fn claims_ok(now: u64, exp: Option<u64>, aud: Option<&str>, want: &str, leeway: u64) -> Result<(), &'static str> {
    todo!()
}

// ===== Task 3: Count attempts in a window =====
fn allowed(times: &[u64], limit: usize, window: u64) -> Vec<bool> {
    todo!()
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Which answer");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", answer(false, "", "", true, false)))); let w = String::from(r#"401"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", answer(true, "member", "librarian", true, true)))); let w = String::from(r#"403"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", answer(true, "member", "", true, false)))); let w = String::from(r#"404"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", answer(true, "librarian", "", true, false)))); let w = String::from(r#"200"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", answer(true, "member", "", false, false)))); let w = String::from(r#"404"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", answer(true, "member", "", true, true)))); let w = String::from(r#"200"#); match g { Ok(g) if g == w => println!("  test 6 ok"), Ok(g) => println!("  test 6 FAILED, got {} want {}", g, w), Err(_) => println!("  test 6 FAILED, it panicked") } }
    }
    println!("Task 2: Check the claims");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", claims_ok(100, Some(200), Some("library"), "library", 10)))); let w = String::from(r#"Ok(())"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", claims_ok(205, Some(200), Some("library"), "library", 10)))); let w = String::from(r#"Ok(())"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", claims_ok(211, Some(200), Some("library"), "library", 10)))); let w = String::from(r#"Err("expired")"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", claims_ok(100, None, Some("library"), "library", 10)))); let w = String::from(r#"Err("no exp")"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", claims_ok(100, Some(200), None, "library", 10)))); let w = String::from(r#"Err("audience")"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", claims_ok(100, Some(u64::MAX), Some("cafe"), "library", 10)))); let w = String::from(r#"Err("audience")"#); match g { Ok(g) if g == w => println!("  test 6 ok"), Ok(g) => println!("  test 6 FAILED, got {} want {}", g, w), Err(_) => println!("  test 6 FAILED, it panicked") } }
    }
    println!("Task 3: Count attempts in a window");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", allowed(&[0, 1, 2, 3], 3, 60)))); let w = String::from(r#"[true, true, true, false]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", allowed(&[0, 1, 2, 59, 60], 3, 60)))); let w = String::from(r#"[true, true, true, false, true]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", allowed(&[], 3, 60)))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", allowed(&[5, 5, 5], 1, 10)))); let w = String::from(r#"[true, false, false]"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", allowed(&[0, 10, 20], 1, 10)))); let w = String::from(r#"[true, true, true]"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
    }
}
