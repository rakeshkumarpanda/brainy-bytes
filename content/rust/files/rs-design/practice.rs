// 5.2 Idiomatic design patterns
// Assignments with starter code. Replace each todo!() and run the file.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: A temperature newtype =====
#[derive(Debug, Clone, Copy)]
struct Fahrenheit(f64);
#[derive(Debug, Clone, Copy, PartialEq)]
struct Celsius(f64);

impl From<Fahrenheit> for Celsius {
    fn from(f: Fahrenheit) -> Celsius {
        todo!()
    }
}

fn to_c(f: f64) -> f64 {
    let c: Celsius = Fahrenheit(f).into();
    c.0
}

// ===== Task 2: A checked Percent =====
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Percent(u8);

impl TryFrom<i32> for Percent {
    type Error = String;
    fn try_from(v: i32) -> Result<Self, String> {
        todo!()
    }
}

impl FromStr for Percent {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        todo!()
    }
}

fn check(s: &str) -> Result<u8, String> {
    s.parse::<Percent>().map(|p| p.0)
}

// ===== Task 3: A validated builder =====
#[derive(Debug)]
struct Pizza {
    size: u8,
    toppings: Vec<String>,
}

#[derive(Default)]
struct PizzaBuilder {
    size: Option<u8>,
    toppings: Vec<String>,
}

impl PizzaBuilder {
    fn size(mut self, s: u8) -> Self {
        todo!()
    }
    fn topping(mut self, t: &str) -> Self {
        todo!()
    }
    fn build(self) -> Result<Pizza, String> {
        todo!()
    }
}

fn order(size: Option<u8>, tops: &[&str]) -> Result<(u8, usize), String> {
    let mut b = PizzaBuilder::default();
    if let Some(s) = size {
        b = b.size(s);
    }
    for t in tops {
        b = b.topping(t);
    }
    b.build().map(|p| (p.size, p.toppings.len()))
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: A temperature newtype");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", to_c(212.0)))); let w = String::from(r#"100.0"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", to_c(32.0)))); let w = String::from(r#"0.0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", to_c(98.6)))); let w = String::from(r#"37.0"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", to_c(-40.0)))); let w = String::from(r#"-40.0"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
    println!("Task 2: A checked Percent");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", check("45%")))); let w = String::from(r#"Ok(45)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", check("100")))); let w = String::from(r#"Ok(100)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", check("140")))); let w = String::from(r#"Err("140 is out of range")"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", check("abc").is_err()))); let w = String::from(r#"true"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
    println!("Task 3: A validated builder");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", order(None, &["cheese"])))); let w = String::from(r#"Ok((25, 1))"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", order(Some(30), &[])))); let w = String::from(r#"Ok((30, 0))"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", order(Some(12), &[])))); let w = String::from(r#"Err("bad size")"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", order(None, &["a", "b", "c", "d", "e"])))); let w = String::from(r#"Err("too many toppings")"#); match g { Ok(g) if g == w => println!("  test 4 ok"), Ok(g) => println!("  test 4 FAILED, got {} want {}", g, w), Err(_) => println!("  test 4 FAILED, it panicked") } }
    }
}
