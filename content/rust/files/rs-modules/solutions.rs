// 2.1 Packages, crates and modules
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: A child can use its parent =====
mod shop {
    fn welcome() -> String {
        String::from("hello")
    }

    pub mod counter {
        pub fn hello() -> String {
            super::welcome() + ", customer"
        }
    }
}

fn greet() -> String {
    shop::counter::hello()
}

// ===== Task 2: Protect the balance =====
mod bank {
    pub struct Account {
        balance: u32,
    }

    impl Account {
        pub fn open(amount: u32) -> Account {
            Account { balance: amount }
        }
        pub fn deposit(&mut self, amount: u32) {
            self.balance += amount;
        }
        pub fn balance(&self) -> u32 {
            self.balance
        }
    }
}

fn check(a: u32, b: u32) -> u32 {
    let mut acc = bank::Account::open(a);
    acc.deposit(b);
    acc.balance()
}

// ===== Task 3: Two functions with the same name =====
mod rect {
    pub fn area(w: f64, h: f64) -> f64 {
        w * h
    }
}

mod circle {
    pub fn area(r: f64) -> f64 {
        3.0 * r * r
    }
}

use circle::area as circle_area;
use rect::area as rect_area;

fn total(w: f64, h: f64, r: f64) -> f64 {
    rect_area(w, h) + circle_area(r)
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: A child can use its parent");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", greet()))); let w = String::from(r#""hello, customer""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
    }
    println!("Task 2: Protect the balance");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", check(100, 50)))); let w = String::from(r#"150"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", check(0, 0)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 3: Two functions with the same name");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", total(2.0, 3.0, 1.0)))); let w = String::from(r#"9.0"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", total(0.0, 5.0, 2.0)))); let w = String::from(r#"12.0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
}
