// 5.4 What is new in Rust
// Assignments with starter code. Replace each todo!() and run the file.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Read a version string =====
fn parse_version(s: &str) -> Option<(u32, u32, u32)> {
    todo!()
}

// ===== Task 2: The biggest jump =====
fn biggest_jump(prices: &[i32]) -> Option<(usize, i32)> {
    todo!()
}

// ===== Task 3: A budget allocator =====
use std::alloc::{AllocError, Allocator, Global, Layout};
use std::cell::Cell;
use std::ptr::NonNull;

struct Budget {
    left: Cell<usize>,
}

unsafe impl Allocator for Budget {
    fn allocate(&self, layout: Layout) -> Result<NonNull<[u8]>, AllocError> {
        todo!()
    }
    unsafe fn deallocate(&self, ptr: NonNull<u8>, layout: Layout) {
        todo!()
    }
}

fn grant(budget: usize, asks: &[usize]) -> (Vec<bool>, usize) {
    let a = Budget { left: Cell::new(budget) };
    let mut held = Vec::new();
    let mut ok = Vec::new();
    for &n in asks {
        let layout = Layout::from_size_align(n, 8).unwrap();
        match a.allocate(layout) {
            Ok(p) => {
                held.push((p, layout));
                ok.push(true)
            }
            Err(_) => ok.push(false),
        }
    }
    for (p, l) in held {
        unsafe { a.deallocate(p.cast(), l) }
    }
    (ok, a.left.get())
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Read a version string");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse_version("v1.100.1")))); let w = String::from(r#"Some((1, 100, 1))"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse_version("1.85.0")))); let w = String::from(r#"Some((1, 85, 0))"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse_version("1.85")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse_version("1.x.0")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
    println!("Task 2: The biggest jump");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", biggest_jump(&[100, 104, 101, 120, 118])))); let w = String::from(r#"Some((2, 19))"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", biggest_jump(&[5])))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", biggest_jump(&[9, 7, 4])))); let w = String::from(r#"Some((0, -2))"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: A budget allocator");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", grant(100, &[40, 40, 40])))); let w = String::from(r#"([true, true, false], 100)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", grant(64, &[64, 1])))); let w = String::from(r#"([true, false], 64)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", grant(10, &[])))); let w = String::from(r#"([], 10)"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
