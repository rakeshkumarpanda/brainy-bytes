// 2.8 Patterns in depth
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Classify a point =====
fn place(x: i32, y: i32) -> &'static str {
    match (x, y) {
        (0, 0) => "origin",
        (_, 0) => "x axis",
        (0, _) => "y axis",
        _ => "plane",
    }
}

// ===== Task 2: Sum a nested enum =====
enum Coin {
    Single(u32),
    Bag(u32, u32),
    Gift(Box<Coin>),
}

fn value(c: &Coin) -> u32 {
    match c {
        Coin::Single(n) => *n,
        Coin::Bag(a, b) => a + b,
        Coin::Gift(inner) => 2 * value(inner),
    }
}

// ===== Task 3: Describe by shape =====
fn shape(v: &[i32]) -> String {
    match v {
        [] => String::from("none"),
        [one] => format!("one {one}"),
        [0, ..] => String::from("starts with 0"),
        [.., last] => format!("ends with {last}"),
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Classify a point");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", place(0, 0)))); let w = String::from(r#""origin""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", place(3, 0)))); let w = String::from(r#""x axis""#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", place(0, -2)))); let w = String::from(r#""y axis""#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", place(1, 1)))); let w = String::from(r#""plane""#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
    println!("Task 2: Sum a nested enum");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", value(&Coin::Single(5))))); let w = String::from(r#"5"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", value(&Coin::Bag(2, 3))))); let w = String::from(r#"5"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", value(&Coin::Gift(Box::new(Coin::Bag(1, 1))))))); let w = String::from(r#"4"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: Describe by shape");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", shape(&[])))); let w = String::from(r#""none""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", shape(&[9])))); let w = String::from(r#""one 9""#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", shape(&[0, 5, 6])))); let w = String::from(r#""starts with 0""#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", shape(&[4, 7])))); let w = String::from(r#""ends with 7""#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
}
