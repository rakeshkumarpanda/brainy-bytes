// 5.4 Batch and stream processing
// Assignment: Close windows with a watermark. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-windows.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// An event is a tuple of the source, the minute and the amount.
type Event = (char, i32, i32);

/// Returns the closed windows as pairs of start and sum, and the dropped sum.
fn stream(events: &[Event], size: i32, slack: i32) -> (Vec<(i32, i32)>, i32) {
    // your code here
    (vec![], 0)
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
    match std::panic::catch_unwind(|| format!("{:?}", stream(&[('A', 1, 5), ('A', 6, 1)], 5, 0))) {
        Ok(text) => report(r#"stream(&[('A', 1, 5), ('A', 6, 1)], 5, 0)"#, &text, r#"([(0, 5)], 0)"#),
        Err(_) => report(r#"stream(&[('A', 1, 5), ('A', 6, 1)], 5, 0)"#, "a panic", r#"([(0, 5)], 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", stream(&[('A', 1, 5), ('A', 6, 1), ('A', 2, 7)], 5, 0))) {
        Ok(text) => report(r#"stream(&[('A', 1, 5), ('A', 6, 1), ('A', 2, 7)], 5, 0)"#, &text, r#"([(0, 5)], 7)"#),
        Err(_) => report(r#"stream(&[('A', 1, 5), ('A', 6, 1), ('A', 2, 7)], 5, 0)"#, "a panic", r#"([(0, 5)], 7)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", stream(&[('A', 1, 5), ('A', 6, 1), ('A', 2, 7), ('A', 8, 1)], 5, 3))) {
        Ok(text) => report(r#"stream(&[('A', 1, 5), ('A', 6, 1), ('A', 2, 7), ('A', 8, 1)], 5, 3)"#, &text, r#"([(0, 12)], 0)"#),
        Err(_) => report(r#"stream(&[('A', 1, 5), ('A', 6, 1), ('A', 2, 7), ('A', 8, 1)], 5, 3)"#, "a panic", r#"([(0, 12)], 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", stream(&[('A', 1, 1), ('A', 20, 1), ('B', 3, 1)], 5, 0))) {
        Ok(text) => report(r#"stream(&[('A', 1, 1), ('A', 20, 1), ('B', 3, 1)], 5, 0)"#, &text, r#"([], 0)"#),
        Err(_) => report(r#"stream(&[('A', 1, 1), ('A', 20, 1), ('B', 3, 1)], 5, 0)"#, "a panic", r#"([], 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", stream(&[('A', 1, 1), ('B', 2, 2), ('A', 12, 3), ('B', 11, 4), ('B', 7, 9)], 5, 0))) {
        Ok(text) => report(r#"stream(&[('A', 1, 1), ('B', 2, 2), ('A', 12, 3), ('B', 11, 4), ('B', 7, 9)], 5, 0)"#, &text, r#"([(0, 3)], 9)"#),
        Err(_) => report(r#"stream(&[('A', 1, 1), ('B', 2, 2), ('A', 12, 3), ('B', 11, 4), ('B', 7, 9)], 5, 0)"#, "a panic", r#"([(0, 3)], 9)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", stream(&[], 5, 0))) {
        Ok(text) => report(r#"stream(&[], 5, 0)"#, &text, r#"([], 0)"#),
        Err(_) => report(r#"stream(&[], 5, 0)"#, "a panic", r#"([], 0)"#),
    }
}
