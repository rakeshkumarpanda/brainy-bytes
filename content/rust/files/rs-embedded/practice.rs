// 5.3 no_std and embedded Rust
// Assignments with starter code. Replace each todo!() and run the file.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Set and clear bits =====
fn apply(start: u8, ops: &[(char, u8)]) -> u8 {
    todo!()
}

// ===== Task 2: A fixed capacity stack =====
struct Stack<const N: usize> {
    items: [i32; N],
    len: usize,
}

impl<const N: usize> Stack<N> {
    fn new() -> Self {
        Stack { items: [0; N], len: 0 }
    }
    fn push(&mut self, v: i32) -> Result<(), i32> {
        todo!()
    }
    fn pop(&mut self) -> Option<i32> {
        todo!()
    }
}

fn run(pushes: &[i32], pops: usize) -> (Vec<i32>, Vec<Option<i32>>) {
    let mut s: Stack<3> = Stack::new();
    let rejected = pushes.iter().filter_map(|&v| s.push(v).err()).collect();
    let popped = (0..pops).map(|_| s.pop()).collect();
    (rejected, popped)
}

// ===== Task 3: Debounce a button =====
fn presses(readings: &[bool], stable: usize) -> usize {
    todo!()
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Set and clear bits");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", apply(0, &[('s', 5)])))); let w = String::from(r#"32"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", apply(0, &[('s', 0), ('s', 2), ('c', 2)])))); let w = String::from(r#"1"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", apply(255, &[('t', 7), ('x', 1)])))); let w = String::from(r#"127"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: A fixed capacity stack");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[1, 2], 3)))); let w = String::from(r#"([], [Some(2), Some(1), None])"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[1, 2, 3, 4, 5], 1)))); let w = String::from(r#"([4, 5], [Some(3)])"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 3: Debounce a button");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", presses(&[false, true, false, true, true, true, true, false, false, false], 3)))); let w = String::from(r#"1"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", presses(&[true, true, true, false, false, false, true, true, true], 3)))); let w = String::from(r#"2"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", presses(&[true, false, true, false], 2)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
