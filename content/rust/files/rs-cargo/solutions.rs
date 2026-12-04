// 4.6 Cargo like a pro
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Parse a version =====
fn parse(v: &str) -> Option<(u64, u64, u64)> {
    let mut it = v.split('.').map(|p| p.parse::<u64>().ok());
    let t = (it.next()??, it.next()??, it.next()??);
    if it.next().is_some() {
        return None;
    }
    Some(t)
}

// ===== Task 2: Does it match a caret requirement =====
fn caret(req: (u64, u64, u64), v: (u64, u64, u64)) -> bool {
    if v < req {
        return false;
    }
    let upper = match req {
        (0, 0, p) => (0, 0, p + 1),
        (0, m, _) => (0, m + 1, 0),
        (major, _, _) => (major + 1, 0, 0),
    };
    v < upper
}

// ===== Task 3: Pick the version Cargo would choose =====
fn ver(v: &str) -> Option<(u64, u64, u64)> {
    let p: Vec<u64> = v.split('.').map(|x| x.parse().ok()).collect::<Option<_>>()?;
    if p.len() == 3 { Some((p[0], p[1], p[2])) } else { None }
}

fn caret_ok(req: (u64, u64, u64), v: (u64, u64, u64)) -> bool {
    let upper = match req {
        (0, 0, p) => (0, 0, p + 1),
        (0, m, _) => (0, m + 1, 0),
        (major, _, _) => (major + 1, 0, 0),
    };
    v >= req && v < upper
}

fn pick(req: &str, available: &[&str]) -> Option<String> {
    let r = ver(req)?;
    available
        .iter()
        .filter_map(|s| ver(s).map(|v| (v, *s)))
        .filter(|(v, _)| caret_ok(r, *v))
        .max_by_key(|(v, _)| *v)
        .map(|(_, s)| s.to_string())
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Parse a version");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse("1.4.2")))); let w = String::from(r#"Some((1, 4, 2))"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse("0.10.0")))); let w = String::from(r#"Some((0, 10, 0))"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse("1.4")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse("1.x.2")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
    println!("Task 2: Does it match a caret requirement");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", caret((1, 2, 3), (1, 9, 0))))); let w = String::from(r#"true"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", caret((1, 2, 3), (2, 0, 0))))); let w = String::from(r#"false"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", caret((1, 2, 3), (1, 2, 0))))); let w = String::from(r#"false"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", caret((0, 2, 3), (0, 2, 9))))); let w = String::from(r#"true"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", caret((0, 2, 3), (0, 3, 0))))); let w = String::from(r#"false"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", caret((0, 0, 3), (0, 0, 4))))); let w = String::from(r#"false"#); match g { Ok(g) if g == w => println!("  test 6 ok"), Ok(g) => println!("  test 6 FAILED, got {} want {}", g, w), Err(_) => println!("  test 6 FAILED, it panicked") } }
    }
    println!("Task 3: Pick the version Cargo would choose");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", pick("1.2.3", &["1.2.0", "1.4.1", "1.9.0", "2.0.0"])))); let w = String::from(r#"Some("1.9.0")"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", pick("0.2.3", &["0.2.5", "0.3.0", "bad"])))); let w = String::from(r#"Some("0.2.5")"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", pick("3.0.0", &["1.0.0", "2.5.0"])))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
