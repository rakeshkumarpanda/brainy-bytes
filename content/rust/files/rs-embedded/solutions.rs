// 5.3 no_std and embedded Rust
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Set and clear bits =====
fn apply(start: u8, ops: &[(char, u8)]) -> u8 {
    ops.iter().fold(start, |v, &(op, n)| match op {
        's' => v | (1 << n),
        'c' => v & !(1 << n),
        't' => v ^ (1 << n),
        _ => v,
    })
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
        if self.len == N {
            return Err(v);
        }
        self.items[self.len] = v;
        self.len += 1;
        Ok(())
    }
    fn pop(&mut self) -> Option<i32> {
        if self.len == 0 {
            return None;
        }
        self.len -= 1;
        Some(self.items[self.len])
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
    let mut state = false;
    let mut last = false;
    let mut run = 0;
    let mut count = 0;
    for &r in readings {
        if r == last {
            run += 1;
        } else {
            last = r;
            run = 1;
        }
        if run >= stable && r != state {
            state = r;
            if state {
                count += 1;
            }
        }
    }
    count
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
