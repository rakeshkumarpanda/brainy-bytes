// 8.15 Staff level design
// Assignment: From which month on is building cheaper. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-rent.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn wins(build: f64, care: f64, fee: f64, growth: f64, months: i32) -> i32 {
    // your code here
    -1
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
    match std::panic::catch_unwind(|| format!("{:?}", wins(120000.0, 2000.0, 7000.0, 0.0, 60))) {
        Ok(text) => report(r#"wins(120000.0, 2000.0, 7000.0, 0.0, 60)"#, &text, r#"25"#),
        Err(_) => report(r#"wins(120000.0, 2000.0, 7000.0, 0.0, 60)"#, "a panic", r#"25"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", wins(162000.0, 4500.0, 4000.0, 50.0, 60))) {
        Ok(text) => report(r#"wins(162000.0, 4500.0, 4000.0, 50.0, 60)"#, &text, r#"47"#),
        Err(_) => report(r#"wins(162000.0, 4500.0, 4000.0, 50.0, 60)"#, "a panic", r#"47"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", wins(162000.0, 4500.0, 4000.0, 0.0, 60))) {
        Ok(text) => report(r#"wins(162000.0, 4500.0, 4000.0, 0.0, 60)"#, &text, r#"0"#),
        Err(_) => report(r#"wins(162000.0, 4500.0, 4000.0, 0.0, 60)"#, "a panic", r#"0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", wins(1000.0, 0.0, 2000.0, 10.0, 12))) {
        Ok(text) => report(r#"wins(1000.0, 0.0, 2000.0, 10.0, 12)"#, &text, r#"1"#),
        Err(_) => report(r#"wins(1000.0, 0.0, 2000.0, 10.0, 12)"#, "a panic", r#"1"#),
    }
}
