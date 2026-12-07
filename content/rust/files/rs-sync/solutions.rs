// 3.3 Shared state: Mutex, Arc and atomics
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: A shared bank balance =====
use std::sync::{Arc, Mutex};
use std::thread;

fn deposits(start: i64, each: i64, threads: usize) -> i64 {
    let balance = Arc::new(Mutex::new(start));
    let handles: Vec<_> = (0..threads)
        .map(|_| {
            let b = Arc::clone(&balance);
            thread::spawn(move || {
                *b.lock().unwrap() += each;
            })
        })
        .collect();
    for h in handles {
        h.join().unwrap();
    }
    let total = *balance.lock().unwrap();
    total
}

// ===== Task 2: An atomic hit counter =====
use std::sync::atomic::{AtomicUsize, Ordering};

fn hits(threads: usize, per: usize) -> usize {
    let count = AtomicUsize::new(0);
    thread::scope(|s| {
        for _ in 0..threads {
            s.spawn(|| {
                for _ in 0..per {
                    count.fetch_add(1, Ordering::Relaxed);
                }
            });
        }
    });
    count.load(Ordering::Relaxed)
}

// ===== Task 3: A read heavy settings store =====
use std::collections::HashMap;
use std::sync::RwLock;

fn run(updates: &[(&str, u32)], key: &str) -> Option<u32> {
    let store = RwLock::new(HashMap::new());
    for (k, v) in updates {
        store.write().unwrap().insert(k.to_string(), *v);
    }
    let seen: Vec<Option<u32>> = thread::scope(|s| {
        let handles: Vec<_> = (0..4)
            .map(|_| s.spawn(|| store.read().unwrap().get(key).copied()))
            .collect();
        handles.into_iter().map(|h| h.join().unwrap()).collect()
    });
    seen[0]
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: A shared bank balance");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", deposits(100, 10, 5)))); let w = String::from(r#"150"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", deposits(0, 7, 0)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", deposits(-20, 5, 4)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: An atomic hit counter");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", hits(4, 250)))); let w = String::from(r#"1000"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", hits(3, 0)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", hits(1, 7)))); let w = String::from(r#"7"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: A read heavy settings store");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[("volume", 3), ("theme", 1), ("volume", 7)], "volume")))); let w = String::from(r#"Some(7)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[("a", 1)], "b")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(&[], "a")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
