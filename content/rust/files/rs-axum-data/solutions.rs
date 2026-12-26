// A.2 sqlx with PostgreSQL: checked queries, migrations and transactions
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: The next migration =====
fn pending(files: &[&str], applied: &[i64]) -> Vec<i64> {
    let mut v: Vec<i64> = files
        .iter()
        .filter_map(|f| f.split('_').next()?.parse().ok())
        .filter(|n| !applied.contains(n))
        .collect();
    v.sort();
    v
}

// ===== Task 2: Database error to status =====
fn status(code: Option<&str>, no_row: bool) -> u16 {
    if no_row {
        return 404;
    }
    match code {
        Some("23505") => 409,
        Some("23514") | Some("23503") => 422,
        _ => 500,
    }
}

// ===== Task 3: All or nothing =====
fn borrow(copies: i32, loans: i32, fail_at: u8) -> (i32, i32, u16) {
    if copies == 0 {
        return (copies, loans, 409);
    }
    let (mut c, mut l) = (copies, loans);   // the transaction's private view
    c -= 1;
    if fail_at == 1 {
        return (copies, loans, 500);        // rollback: return the committed values
    }
    if fail_at == 2 {
        return (copies, loans, 500);
    }
    l += 1;
    (c, l, 200)                               // commit
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: The next migration");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", pending(&["2_b.sql", "1_a.sql", "3_c.sql"], &[1])))); let w = String::from(r#"[2, 3]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", pending(&["1_a.sql"], &[1])))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", pending(&["20261202000000_loans.sql", "20261201000000_books.sql"], &[])))); let w = String::from(r#"[20261201000000, 20261202000000]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: Database error to status");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", status(None, true)))); let w = String::from(r#"404"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", status(Some("23505"), false)))); let w = String::from(r#"409"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", status(Some("23514"), false)))); let w = String::from(r#"422"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", status(Some("23503"), false)))); let w = String::from(r#"422"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", status(Some("40001"), false)))); let w = String::from(r#"500"#); match g { Ok(g) if g == w => println!("  test 5 ok"), Ok(g) => println!("  test 5 FAILED, got {} want {}", g, w), Err(_) => println!("  test 5 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", status(None, false)))); let w = String::from(r#"500"#); match g { Ok(g) if g == w => println!("  test 6 ok"), Ok(g) => println!("  test 6 FAILED, got {} want {}", g, w), Err(_) => println!("  test 6 FAILED, it panicked") } }
    }
    println!("Task 3: All or nothing");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", borrow(2, 0, 0)))); let w = String::from(r#"(1, 1, 200)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", borrow(2, 0, 1)))); let w = String::from(r#"(2, 0, 500)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", borrow(1, 3, 2)))); let w = String::from(r#"(1, 3, 500)"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", borrow(0, 5, 0)))); let w = String::from(r#"(0, 5, 409)"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
}
