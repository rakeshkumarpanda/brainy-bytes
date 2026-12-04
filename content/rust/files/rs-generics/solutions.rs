// 2.2 Generics: code for many types
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: A generic smallest =====
fn smallest<T: PartialOrd>(list: &[T]) -> &T {
    let mut small = &list[0];
    for item in list {
        if item < small {
            small = item;
        }
    }
    small
}

// ===== Task 2: A generic pair =====
#[derive(Debug, PartialEq)]
struct Pair<A, B> {
    first: A,
    second: B,
}

impl<A, B> Pair<A, B> {
    fn new(first: A, second: B) -> Self {
        Pair { first, second }
    }
    fn swap(self) -> Pair<B, A> {
        Pair { first: self.second, second: self.first }
    }
}

// ===== Task 3: Average of any length array =====
fn average<const N: usize>(nums: [f64; N]) -> f64 {
    if N == 0 {
        return 0.0;
    }
    nums.iter().sum::<f64>() / N as f64
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: A generic smallest");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", *smallest(&[34, 50, 25, 100])))); let w = String::from(r#"25"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", *smallest(&['y', 'm', 'a'])))); let w = String::from(r#"'a'"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", *smallest(&[2.5, -1.0])))); let w = String::from(r#"-1.0"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: A generic pair");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", Pair::new(1, "one").swap()))); let w = format!("{:?}", Pair { first: "one", second: 1 }); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", Pair::new('x', 2.5).swap().first))); let w = String::from(r#"2.5"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 3: Average of any length array");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average([1.0, 2.0, 3.0])))); let w = String::from(r#"2.0"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average([5.0; 4])))); let w = String::from(r#"5.0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", average::<0>([])))); let w = String::from(r#"0.0"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
