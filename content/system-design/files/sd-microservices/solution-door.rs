// 6.8 Monolith to microservices and back
// Assignment: Which program does the customer meet. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-door.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn route(path: &str, user: u32, plan: &[(&str, u32)]) -> &'static str {
    let longest = plan.iter().filter(|(p, _)| path.starts_with(p)).max_by_key(|(p, _)| p.len());
    match longest {
        Some((_, percent)) if user % 100 < *percent => "new",
        _ => "old",
    }
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", route("/price/7", 105, &[("/price", 10)]))) {
        Ok(text) => report(r#"route("/price/7", 105, &[("/price", 10)])"#, &text, r#""new""#),
        Err(_) => report(r#"route("/price/7", 105, &[("/price", 10)])"#, "a panic", r#""new""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", route("/price/7", 110, &[("/price", 10)]))) {
        Ok(text) => report(r#"route("/price/7", 110, &[("/price", 10)])"#, &text, r#""old""#),
        Err(_) => report(r#"route("/price/7", 110, &[("/price", 10)])"#, "a panic", r#""old""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", route("/price/students", 5, &[("/price", 100), ("/price/students", 0)]))) {
        Ok(text) => report(r#"route("/price/students", 5, &[("/price", 100), ("/price/students", 0)])"#, &text, r#""old""#),
        Err(_) => report(r#"route("/price/students", 5, &[("/price", 100), ("/price/students", 0)])"#, "a panic", r#""old""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", route("/basket", 5, &[("/price", 100)]))) {
        Ok(text) => report(r#"route("/basket", 5, &[("/price", 100)])"#, &text, r#""old""#),
        Err(_) => report(r#"route("/basket", 5, &[("/price", 100)])"#, "a panic", r#""old""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", route("/basket", 99, &[("/", 100)]))) {
        Ok(text) => report(r#"route("/basket", 99, &[("/", 100)])"#, &text, r#""new""#),
        Err(_) => report(r#"route("/basket", 99, &[("/", 100)])"#, "a panic", r#""new""#),
    }
}
