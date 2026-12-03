// 4.4 Databases: SQLite and sqlx
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Escape a quote =====
fn sql_text(s: &str) -> String {
    format!("'{}'", s.replace('\'', "''"))
}

// ===== Task 2: An in memory SELECT =====
fn top(rows: &[(u32, &str, u32)], min: u32) -> Vec<String> {
    let mut hits: Vec<&(u32, &str, u32)> = rows.iter().filter(|r| r.2 >= min).collect();
    hits.sort_by(|a, b| b.2.cmp(&a.2).then(a.1.cmp(b.1)));
    hits.iter().map(|r| r.1.to_string()).collect()
}

// ===== Task 3: All or nothing =====
fn transfer(bal: &mut Vec<i64>, from: usize, to: usize, amount: i64) -> Result<(), String> {
    if from >= bal.len() || to >= bal.len() {
        return Err("no such account".to_string());
    }
    if amount <= 0 {
        return Err("bad amount".to_string());
    }
    if bal[from] < amount {
        return Err("not enough money".to_string());
    }
    bal[from] -= amount;
    bal[to] += amount;
    Ok(())
}

fn run(mut bal: Vec<i64>, from: usize, to: usize, amount: i64) -> (Result<(), String>, Vec<i64>) {
    let r = transfer(&mut bal, from, to, amount);
    (r, bal)
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Escape a quote");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sql_text("Asha")))); let w = String::from(r#""'Asha'""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sql_text("O'Neil")))); let w = String::from(r#""'O''Neil'""#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", sql_text("")))); let w = String::from(r#""''""#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: An in memory SELECT");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", top(&[(1, "Asha", 91), (2, "Ravi", 78), (3, "Meera", 85)], 80)))); let w = String::from(r#"["Asha", "Meera"]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", top(&[(1, "B", 70), (2, "A", 70)], 70)))); let w = String::from(r#"["A", "B"]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", top(&[], 0)))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: All or nothing");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(vec![100, 20], 0, 1, 30)))); let w = String::from(r#"(Ok(()), [70, 50])"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(vec![100, 20], 1, 0, 500)))); let w = String::from(r#"(Err("not enough money"), [100, 20])"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(vec![100, 20], 0, 5, 1)))); let w = String::from(r#"(Err("no such account"), [100, 20])"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", run(vec![100, 20], 0, 1, 0)))); let w = String::from(r#"(Err("bad amount"), [100, 20])"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
}
