// 6.8 Monolith to microservices and back
// Assignment: Find the circle between modules. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-circle.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// uses is a list of pairs: the name of a module and the modules that it uses.
fn circle(uses: &[(&str, &[&str])]) -> Vec<String> {
    // A HashMap or a small search helps you to find the uses of a name.
    vec!["your code here".to_string()]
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
    match std::panic::catch_unwind(|| format!("{:?}", circle(&[("orders", &["catalogue"]), ("payment", &["orders"]), ("catalogue", &[])]))) {
        Ok(text) => report(r#"circle(&[("orders", &["catalogue"]), ("payment", &["orders"]), ("catalogue", &[])])"#, &text, r#"[]"#),
        Err(_) => report(r#"circle(&[("orders", &["catalogue"]), ("payment", &["orders"]), ("catalogue", &[])])"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", circle(&[("orders", &["payment"]), ("payment", &["orders"]), ("reports", &["orders"])]))) {
        Ok(text) => report(r#"circle(&[("orders", &["payment"]), ("payment", &["orders"]), ("reports", &["orders"])])"#, &text, r#"["orders", "payment"]"#),
        Err(_) => report(r#"circle(&[("orders", &["payment"]), ("payment", &["orders"]), ("reports", &["orders"])])"#, "a panic", r#"["orders", "payment"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", circle(&[("a", &["b"]), ("b", &["c"]), ("c", &["a"]), ("d", &["d"])]))) {
        Ok(text) => report(r#"circle(&[("a", &["b"]), ("b", &["c"]), ("c", &["a"]), ("d", &["d"])])"#, &text, r#"["a", "b", "c", "d"]"#),
        Err(_) => report(r#"circle(&[("a", &["b"]), ("b", &["c"]), ("c", &["a"]), ("d", &["d"])])"#, "a panic", r#"["a", "b", "c", "d"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", circle(&[("a", &["x"])]))) {
        Ok(text) => report(r#"circle(&[("a", &["x"])])"#, &text, r#"[]"#),
        Err(_) => report(r#"circle(&[("a", &["x"])])"#, "a panic", r#"[]"#),
    }
}
