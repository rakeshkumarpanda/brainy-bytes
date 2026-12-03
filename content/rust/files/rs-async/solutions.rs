// 3.4 Async and await with Tokio
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Your first async fn =====
use std::future::Future;
use std::pin::pin;
use std::task::{Context, Poll, Waker};

fn block_on<F: Future>(f: F) -> F::Output {
    let mut f = pin!(f);
    let mut cx = Context::from_waker(Waker::noop());
    loop {
        if let Poll::Ready(v) = f.as_mut().poll(&mut cx) {
            return v;
        }
    }
}

async fn double(x: i32) -> i32 {
    x * 2
}

fn run(x: i32) -> i32 {
    block_on(double(x))
}

// ===== Task 2: Awaiting inside async =====



async fn price(item: &str) -> Option<u32> {
    match item {
        "tea" => Some(30),
        "cake" => Some(120),
        _ => None,
    }
}

async fn bill(items: &[&str]) -> Option<u32> {
    let mut sum = 0;
    for item in items {
        sum += price(item).await?;
    }
    Some(sum)
}

fn total(items: &[&str]) -> Option<u32> {
    block_on(bill(items))
}

// ===== Task 3: An async retry loop =====



// a pretend network call: the first `fails` tries fail
async fn attempt(n: u32, fails: u32) -> Result<(), String> {
    if n <= fails { Err(format!("try {n} failed")) } else { Ok(()) }
}

async fn retry(fails: u32, max: u32) -> Result<u32, String> {
    for n in 1..=max {
        if attempt(n, fails).await.is_ok() {
            return Ok(n);
        }
    }
    Err(format!("gave up after {max} tries"))
}

fn go(fails: u32, max: u32) -> Result<u32, String> {
    block_on(retry(fails, max))
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Your first async fn");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(21)))); let w = String::from(r#"42"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(0)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(-4)))); let w = String::from(r#"-8"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: Awaiting inside async");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", total(&["tea", "cake", "tea"])))); let w = String::from(r#"Some(180)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", total(&["tea", "soup"])))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", total(&[])))); let w = String::from(r#"Some(0)"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: An async retry loop");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", go(0, 3)))); let w = String::from(r#"Ok(1)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", go(2, 5)))); let w = String::from(r#"Ok(3)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", go(4, 3)))); let w = String::from(r#"Err("gave up after 3 tries")"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
