// 1.4 Requirements, availability and scalability
// Assignment: Availability of a chain with copies. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-chainfn.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn chain(parts: &[(f64, i32)]) -> f64 {
    let total: f64 = parts.iter().map(|&(a, copies)| 1.0 - (1.0 - a).powi(copies)).product();
    (total * 1e6).round() / 1e6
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
    match std::panic::catch_unwind(|| format!("{:?}", chain(&[(0.999, 1), (0.999, 1), (0.999, 1)]))) {
        Ok(text) => report(r#"chain(&[(0.999, 1), (0.999, 1), (0.999, 1)])"#, &text, r#"0.997003"#),
        Err(_) => report(r#"chain(&[(0.999, 1), (0.999, 1), (0.999, 1)])"#, "a panic", r#"0.997003"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", chain(&[(0.99, 2)]))) {
        Ok(text) => report(r#"chain(&[(0.99, 2)])"#, &text, r#"0.9999"#),
        Err(_) => report(r#"chain(&[(0.99, 2)])"#, "a panic", r#"0.9999"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", chain(&[(0.999, 2), (0.9, 1)]))) {
        Ok(text) => report(r#"chain(&[(0.999, 2), (0.9, 1)])"#, &text, r#"0.899999"#),
        Err(_) => report(r#"chain(&[(0.999, 2), (0.9, 1)])"#, "a panic", r#"0.899999"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", chain(&[]))) {
        Ok(text) => report(r#"chain(&[])"#, &text, r#"1.0"#),
        Err(_) => report(r#"chain(&[])"#, "a panic", r#"1.0"#),
    }
}
