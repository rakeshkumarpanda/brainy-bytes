// 3.5 Unsafe Rust and FFI
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: A safe read through a raw pointer =====
fn peek(v: &[i32], i: usize) -> Option<i32> {
    if i >= v.len() {
        return None;
    }
    // SAFETY: i < len, so the pointer stays inside the slice.
    Some(unsafe { *v.as_ptr().add(i) })
}

// ===== Task 2: Swap with raw pointers =====
fn swap_raw(a: &mut i32, b: &mut i32) {
    let pa: *mut i32 = a;
    let pb: *mut i32 = b;
    // SAFETY: both come from live &mut references, so they are valid and do not overlap.
    unsafe { std::ptr::swap(pa, pb) }
}

fn swapped(mut x: i32, mut y: i32) -> (i32, i32) {
    swap_raw(&mut x, &mut y);
    (x, y)
}

// ===== Task 3: Your own split_at_mut =====
fn my_split(v: &mut [i32], mid: usize) -> Option<(&mut [i32], &mut [i32])> {
    let len = v.len();
    if mid > len {
        return None;
    }
    let ptr = v.as_mut_ptr();
    // SAFETY: mid <= len, so [0, mid) and [mid, len) are inside v and do not overlap.
    unsafe {
        Some((
            std::slice::from_raw_parts_mut(ptr, mid),
            std::slice::from_raw_parts_mut(ptr.add(mid), len - mid),
        ))
    }
}

fn sums(mut v: Vec<i32>, mid: usize) -> Option<(i32, i32)> {
    let (a, b) = my_split(&mut v, mid)?;
    a.iter_mut().for_each(|x| *x += 1);
    Some((a.iter().sum(), b.iter().sum()))
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: A safe read through a raw pointer");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", peek(&[4, 5, 6], 1)))); let w = String::from(r#"Some(5)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", peek(&[4, 5, 6], 3)))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", peek(&[], 0)))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: Swap with raw pointers");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", swapped(1, 2)))); let w = String::from(r#"(2, 1)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", swapped(-5, 9)))); let w = String::from(r#"(9, -5)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 3: Your own split_at_mut");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sums(vec![1, 2, 3, 4], 1)))); let w = String::from(r#"Some((2, 9))"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sums(vec![1, 2], 2)))); let w = String::from(r#"Some((5, 0))"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sums(vec![1, 2], 3)))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
