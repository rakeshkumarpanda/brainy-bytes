// 1.4 Requirements, availability and scalability
// Assignment: What is left of the error budget. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-budgetfn.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn budget_left(slo: f64, days: &[(u32, u32)]) -> f64 {
    let total: u32 = days.iter().map(|day| day.0).sum();
    let bad: u32 = days.iter().map(|day| day.1).sum();
    if total == 0 {
        return 1.0;
    }
    let budget = (1.0 - slo) * f64::from(total);
    ((budget - f64::from(bad)) / budget * 1000.0).round() / 1000.0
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
    match std::panic::catch_unwind(|| format!("{:?}", budget_left(0.999, &[(1000000, 300), (1000000, 200)]))) {
        Ok(text) => report(r#"budget_left(0.999, &[(1000000, 300), (1000000, 200)])"#, &text, r#"0.75"#),
        Err(_) => report(r#"budget_left(0.999, &[(1000000, 300), (1000000, 200)])"#, "a panic", r#"0.75"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", budget_left(0.999, &[(1000, 3)]))) {
        Ok(text) => report(r#"budget_left(0.999, &[(1000, 3)])"#, &text, r#"-2.0"#),
        Err(_) => report(r#"budget_left(0.999, &[(1000, 3)])"#, "a panic", r#"-2.0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", budget_left(0.99, &[(500, 0), (500, 5)]))) {
        Ok(text) => report(r#"budget_left(0.99, &[(500, 0), (500, 5)])"#, &text, r#"0.5"#),
        Err(_) => report(r#"budget_left(0.99, &[(500, 0), (500, 5)])"#, "a panic", r#"0.5"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", budget_left(0.999, &[]))) {
        Ok(text) => report(r#"budget_left(0.999, &[])"#, &text, r#"1.0"#),
        Err(_) => report(r#"budget_left(0.999, &[])"#, "a panic", r#"1.0"#),
    }
}
