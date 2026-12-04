// 1.1 Ownership: the heart of Rust
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Take and give back =====
fn shout(s: String) -> String {
    let mut loud = s.to_uppercase();
    loud.push('!');
    loud
}

// ===== Task 2: Keep the original with clone =====
fn twice(s: String) -> (String, String) {
    let mut copy = s.clone();
    copy.push_str(" again");
    (s, copy)
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Take and give back");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", shout(String::from("hello"))))); let w = String::from(r#""HELLO!""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", shout(String::from("rust"))))); let w = String::from(r#""RUST!""#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", shout(String::new())))); let w = String::from(r#""!""#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: Keep the original with clone");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", twice(String::from("hi"))))); let w = String::from(r#"("hi", "hi again")"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", twice(String::from(""))))); let w = String::from(r#"("", " again")"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
}
