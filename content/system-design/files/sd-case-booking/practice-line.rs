// 8.6 Design ticket booking and flash sales
// Assignment: Who still has a chance. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-line.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn line(tickets: f64, basket: f64, share: f64, number: u32, per_minute: u32) -> (bool, u32) {
    // your code here
    (true, 0)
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
    match std::panic::catch_unwind(|| format!("{:?}", line(60000.0, 2.5, 0.6, 5120, 3000))) {
        Ok(text) => report(r#"line(60000.0, 2.5, 0.6, 5120, 3000)"#, &text, r#"(true, 2)"#),
        Err(_) => report(r#"line(60000.0, 2.5, 0.6, 5120, 3000)"#, "a panic", r#"(true, 2)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", line(60000.0, 2.5, 0.6, 40001, 3000))) {
        Ok(text) => report(r#"line(60000.0, 2.5, 0.6, 40001, 3000)"#, &text, r#"(false, 0)"#),
        Err(_) => report(r#"line(60000.0, 2.5, 0.6, 40001, 3000)"#, "a panic", r#"(false, 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", line(100.0, 1.0, 0.5, 200, 50))) {
        Ok(text) => report(r#"line(100.0, 1.0, 0.5, 200, 50)"#, &text, r#"(true, 4)"#),
        Err(_) => report(r#"line(100.0, 1.0, 0.5, 200, 50)"#, "a panic", r#"(true, 4)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", line(100.0, 1.0, 0.5, 201, 50))) {
        Ok(text) => report(r#"line(100.0, 1.0, 0.5, 201, 50)"#, &text, r#"(false, 0)"#),
        Err(_) => report(r#"line(100.0, 1.0, 0.5, 201, 50)"#, "a panic", r#"(false, 0)"#),
    }
}
