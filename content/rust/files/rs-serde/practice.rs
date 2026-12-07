// 4.2 serde: JSON, TOML and CSV
// Assignments with starter code. Replace each todo!() and run the file.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Read key=value lines =====
fn parse_config(text: &str) -> Vec<(String, String)> {
    todo!()
}

// ===== Task 2: Write JSON by hand =====
fn to_json(name: &str, age: u8, tags: &[&str]) -> String {
    todo!()
}

// ===== Task 3: Split a CSV line =====
fn split_csv(line: &str) -> Vec<String> {
    todo!()
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Read key=value lines");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse_config("# shop\nhost = 127.0.0.1\n\nport=8080\nbroken")))); let w = String::from(r#"[("host", "127.0.0.1"), ("port", "8080")]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", parse_config("")))); let w = String::from(r#"[]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 2: Write JSON by hand");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", to_json("Asha", 12, &["a", "b"])))); let w = String::from(r#""{\"name\":\"Asha\",\"age\":12,\"tags\":[\"a\",\"b\"]}""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", to_json("Ravi", 9, &[])))); let w = String::from(r#""{\"name\":\"Ravi\",\"age\":9,\"tags\":[]}""#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", to_json("say \"hi\"", 1, &[])))); let w = String::from(r#""{\"name\":\"say \\\"hi\\\"\",\"age\":1,\"tags\":[]}""#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 3: Split a CSV line");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", split_csv("pen,3,10.5")))); let w = String::from(r#"["pen", "3", "10.5"]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", split_csv("\"bag, blue\",2,499.99")))); let w = String::from(r#"["bag, blue", "2", "499.99"]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", split_csv("a,,b")))); let w = String::from(r#"["a", "", "b"]"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
