// A.5 Axum on a server: settings, logs, metrics, jobs, a clean stop and limits
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: A percentile =====
fn percentile(times: &[u64], p: usize) -> Option<u64> {
    let mut v = times.to_vec();
    v.sort_unstable();
    let place = (v.len() * p).div_ceil(100).max(1);
    v.get(place - 1).copied()
}

// ===== Task 2: When is a job tried again =====
fn next(attempts: u32, now: u64, base: u64, cap: u64, max: u32) -> Option<u64> {
    if attempts >= max {
        return None;
    }
    let factor = 2u64.checked_pow(attempts.saturating_sub(1)).unwrap_or(u64::MAX);
    Some(now + base.saturating_mul(factor).min(cap))
}

// ===== Task 3: Who is let in =====
fn serve(arrivals: &[u64], work: u64, places: usize, inside: usize) -> Vec<Option<u64>> {
    let mut ends: Vec<u64> = Vec::new(); // of all that were let in, in rising order
    arrivals
        .iter()
        .map(|&t| {
            let here = ends.iter().filter(|&&e| e > t).count();
            if here >= inside {
                return None;
            }
            // the place that becomes free when all but places - 1 of them are done
            let start = if here < places { t } else { ends[ends.len() - places] };
            ends.push(start + work);
            Some(start + work)
        })
        .collect()
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: A percentile");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", percentile(&[30, 10, 20, 40], 50)))); let w = String::from(r#"Some(20)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", percentile(&[30, 10, 20, 40], 99)))); let w = String::from(r#"Some(40)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", percentile(&[], 50)))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", percentile(&[7], 0)))); let w = String::from(r#"Some(7)"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", percentile(&[5, 1, 4, 2, 3], 90)))); let w = String::from(r#"Some(5)"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
    }
    println!("Task 2: When is a job tried again");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", next(1, 100, 60, 3600, 5)))); let w = String::from(r#"Some(160)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", next(3, 0, 60, 3600, 5)))); let w = String::from(r#"Some(240)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", next(5, 0, 60, 3600, 5)))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", next(9, 0, 60, 3600, 20)))); let w = String::from(r#"Some(3600)"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", next(90, 10, 60, 3600, 100)))); let w = String::from(r#"Some(3610)"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
    }
    println!("Task 3: Who is let in");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", serve(&[0, 0, 0, 0], 200, 1, 3)))); let w = String::from(r#"[Some(200), Some(400), Some(600), None]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", serve(&[0, 0, 0], 200, 2, 10)))); let w = String::from(r#"[Some(200), Some(200), Some(400)]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", serve(&[0, 10, 200], 200, 1, 1)))); let w = String::from(r#"[Some(200), None, Some(400)]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", serve(&[], 200, 1, 1)))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", serve(&[0, 500], 200, 1, 5)))); let w = String::from(r#"[Some(200), Some(700)]"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
    }
}
