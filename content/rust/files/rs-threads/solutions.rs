// 3.2 Threads and message passing
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Sum with two scoped threads =====
use std::thread;

fn par_sum(v: &[i64]) -> i64 {
    let (a, b) = v.split_at(v.len() / 2);
    thread::scope(|s| {
        let h1 = s.spawn(|| a.iter().sum::<i64>());
        let h2 = s.spawn(|| b.iter().sum::<i64>());
        h1.join().unwrap() + h2.join().unwrap()
    })
}

// ===== Task 2: Results through a channel =====
use std::sync::mpsc;

fn squares(n: u32) -> Vec<u32> {
    let (tx, rx) = mpsc::channel();
    for i in 1..=n {
        let tx = tx.clone();
        thread::spawn(move || {
            tx.send((i, i * i)).unwrap();
        });
    }
    drop(tx);
    let mut got: Vec<(u32, u32)> = rx.iter().collect();
    got.sort();
    got.into_iter().map(|(_, sq)| sq).collect()
}

// ===== Task 3: Count words in parallel =====

fn total_words(lines: &[&str]) -> usize {
    thread::scope(|s| {
        let handles: Vec<_> = lines
            .iter()
            .map(|line| s.spawn(move || line.split_whitespace().count()))
            .collect();
        handles.into_iter().map(|h| h.join().unwrap()).sum()
    })
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Sum with two scoped threads");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", par_sum(&[1, 2, 3, 4, 5])))); let w = String::from(r#"15"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", par_sum(&[])))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", par_sum(&[7])))); let w = String::from(r#"7"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: Results through a channel");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", squares(4)))); let w = String::from(r#"[1, 4, 9, 16]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", squares(0)))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 3: Count words in parallel");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", total_words(&["a b c", "d e", ""])))); let w = String::from(r#"5"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", total_words(&[])))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
}
