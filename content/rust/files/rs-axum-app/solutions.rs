// A.1 A production Axum app: extractors, state, errors and layers
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Which rejection =====
fn json_status(content_type: &str, body_is_json: bool, fits: bool, size: usize, limit: usize) -> u16 {
    if size > limit {
        413
    } else if content_type != "application/json" {
        415
    } else if !body_is_json {
        400
    } else if !fits {
        422
    } else {
        200
    }
}

// ===== Task 2: Trace the onion =====
fn onion(layers: &[&str]) -> Vec<String> {
    let mut v: Vec<String> = layers.iter().map(|l| format!("{l} in")).collect();
    v.push("handler".to_string());
    v.extend(layers.iter().rev().map(|l| format!("{l} out")));
    v
}

// ===== Task 3: A safe page window =====
fn window(page: Option<u32>, per_page: Option<u32>, max: u32) -> (u64, u64) {
    let page = page.unwrap_or(1).max(1) as u64;
    let limit = per_page.unwrap_or(10).clamp(1, max) as u64;
    ((page - 1) * limit, limit)
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Which rejection");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", json_status("application/json", true, true, 10, 1024)))); let w = String::from(r#"200"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", json_status("text/plain", true, true, 10, 1024)))); let w = String::from(r#"415"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", json_status("application/json", false, true, 10, 1024)))); let w = String::from(r#"400"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", json_status("application/json", true, false, 10, 1024)))); let w = String::from(r#"422"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", json_status("application/json", true, true, 2020, 1024)))); let w = String::from(r#"413"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
    }
    println!("Task 2: Trace the onion");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", onion(&["trace", "timeout"])))); let w = String::from(r#"["trace in", "timeout in", "handler", "timeout out", "trace out"]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", onion(&[])))); let w = String::from(r#"["handler"]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", onion(&["id"]).len()))); let w = String::from(r#"3"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: A safe page window");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", window(None, None, 50)))); let w = String::from(r#"(0, 10)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", window(Some(3), Some(20), 50)))); let w = String::from(r#"(40, 20)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", window(Some(2), Some(500), 50)))); let w = String::from(r#"(50, 50)"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", window(Some(0), Some(0), 50)))); let w = String::from(r#"(0, 1)"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", window(Some(4294967295), Some(50), 50)))); let w = String::from(r#"(214748364700, 50)"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
    }
}
