// 2.4 Lifetimes: how long references live
// Assignments with starter code. Replace each todo!() and run the file.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: The longer word =====
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    todo!()
}

// ===== Task 2: A struct that views text =====
struct Highlight<'a> {
    word: &'a str,
}

impl<'a> Highlight<'a> {
    fn new(text: &'a str) -> Self {
        todo!()
    }
    fn word(&self) -> &str {
        todo!()
    }
}

fn first(text: &str) -> String {
    Highlight::new(text).word().to_string()
}

// ===== Task 3: Return part of self =====
struct Log {
    text: String,
}

impl Log {
    fn tail(&self, n: usize) -> &str {
        todo!()
    }
}

fn check(t: &str, n: usize) -> String {
    Log { text: t.to_string() }.tail(n).to_string()
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: The longer word");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", longer("apple", "fig")))); let w = String::from(r#""apple""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", longer("ab", "cd")))); let w = String::from(r#""ab""#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", longer("", "x")))); let w = String::from(r#""x""#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: A struct that views text");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", first("hello big world")))); let w = String::from(r#""hello""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", first("solo")))); let w = String::from(r#""solo""#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 3: Return part of self");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", check("error at line 42", 2)))); let w = String::from(r#""42""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", check("ok", 10)))); let w = String::from(r#""ok""#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
}
