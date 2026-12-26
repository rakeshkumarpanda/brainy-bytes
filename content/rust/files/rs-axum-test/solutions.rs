// A.4 Testing an Axum service: requests, a real database, races and time
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: The edges of a range =====
fn edges(low: i64, high: i64) -> Vec<(i64, bool)> {
    let mut v = vec![(low - 1, false), (low, true), (high, true), (high + 1, false)];
    v.dedup();
    v
}

// ===== Task 2: A retry on paper =====
fn calls(fails: usize, first: u64, cap: u64, max: usize) -> Vec<u64> {
    let (mut now, mut pause) = (0, first.min(cap));
    let mut out = Vec::new();
    for _ in 0..max.min(fails + 1) {
        out.push(now);
        now += pause;
        pause = (pause * 2).min(cap);
    }
    out
}

// ===== Task 3: Run a table of cases =====
fn run(cases: &[(&str, i64, u16)], check: fn(i64) -> u16) -> Result<usize, Vec<String>> {
    if cases.is_empty() {
        return Err(vec!["no cases".to_string()]);
    }
    let wrong: Vec<String> = cases
        .iter()
        .filter_map(|&(name, input, want)| {
            let got = check(input);
            (got != want).then(|| format!("{name}: wanted {want}, got {got}"))
        })
        .collect();
    if wrong.is_empty() { Ok(cases.len()) } else { Err(wrong) }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: The edges of a range");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", edges(1, 28)))); let w = String::from(r#"[(0, false), (1, true), (28, true), (29, false)]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", edges(5, 5)))); let w = String::from(r#"[(4, false), (5, true), (6, false)]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", edges(-1, 0)))); let w = String::from(r#"[(-2, false), (-1, true), (0, true), (1, false)]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: A retry on paper");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", calls(9, 1, 60, 4)))); let w = String::from(r#"[0, 1, 3, 7]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", calls(0, 1, 60, 4)))); let w = String::from(r#"[0]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", calls(2, 5, 60, 10)))); let w = String::from(r#"[0, 5, 15]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", calls(9, 10, 20, 5)))); let w = String::from(r#"[0, 10, 30, 50, 70]"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", calls(3, 1, 60, 0)))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
    }
    println!("Task 3: Run a table of cases");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[("one", 1, 201), ("zero", 0, 422)], |d| if d >= 1 { 201 } else { 422 })))); let w = String::from(r#"Ok(2)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[("one", 1, 201), ("too long", 29, 422)], |d| if d >= 1 { 201 } else { 422 })))); let w = String::from(r#"Err(["too long: wanted 422, got 201"])"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[], |_| 200)))); let w = String::from(r#"Err(["no cases"])"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[("a", 1, 1), ("b", 2, 2)], |_| 3).unwrap_err().len()))); let w = String::from(r#"2"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
}
