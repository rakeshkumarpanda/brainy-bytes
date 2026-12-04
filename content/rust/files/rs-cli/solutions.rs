// 4.1 Command line tools
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Find an option value =====
fn get_option(args: &[&str], key: &str) -> Option<String> {
    let flag = format!("--{key}");
    let pos = args.iter().position(|a| *a == flag)?;
    args.get(pos + 1).map(|v| v.to_string())
}

// ===== Task 2: A small grep =====
fn grep(text: &str, query: &str, ignore_case: bool) -> Vec<(usize, String)> {
    let q = if ignore_case { query.to_lowercase() } else { query.to_string() };
    text.lines()
        .enumerate()
        .filter(|(_, line)| {
            if ignore_case { line.to_lowercase().contains(&q) } else { line.contains(&q) }
        })
        .map(|(i, line)| (i + 1, line.to_string()))
        .collect()
}

// ===== Task 3: Your own wc =====
fn wc(text: &str) -> (usize, usize, usize) {
    let lines = text.bytes().filter(|&b| b == b'\n').count();
    let words = text.split_whitespace().count();
    (lines, words, text.len())
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Find an option value");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", get_option(&["Asha", "--times", "3"], "times")))); let w = String::from(r#"Some("3")"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", get_option(&["Asha"], "times")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", get_option(&["--times"], "times")))); let w = String::from(r#"None"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: A small grep");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", grep("Rust\ngo\nrusty", "rust", true)))); let w = String::from(r#"[(1, "Rust"), (3, "rusty")]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", grep("Rust\ngo\nrusty", "rust", false)))); let w = String::from(r#"[(3, "rusty")]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", grep("", "x", true)))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: Your own wc");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", wc("Roses are red\nViolets are blue\n")))); let w = String::from(r#"(2, 6, 31)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", wc("")))); let w = String::from(r#"(0, 0, 0)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", wc("no newline")))); let w = String::from(r#"(0, 2, 10)"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
