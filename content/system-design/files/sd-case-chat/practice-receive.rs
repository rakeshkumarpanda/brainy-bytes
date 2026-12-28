// 8.3 Chat and presence
// Assignment: A phone that notices holes. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-receive.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// Gives the numbers that were shown, the new have, and the missing numbers.
fn receive(have: u32, incoming: &[u32]) -> (Vec<u32>, u32, Vec<u32>) {
    // your code here
    (vec![], 0, vec![])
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
    match std::panic::catch_unwind(|| format!("{:?}", receive(50, &[51, 52, 53]))) {
        Ok(text) => report(r#"receive(50, &[51, 52, 53])"#, &text, r#"([51, 52, 53], 53, [])"#),
        Err(_) => report(r#"receive(50, &[51, 52, 53])"#, "a panic", r#"([51, 52, 53], 53, [])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", receive(50, &[52, 51, 52, 54]))) {
        Ok(text) => report(r#"receive(50, &[52, 51, 52, 54])"#, &text, r#"([51, 52], 52, [53])"#),
        Err(_) => report(r#"receive(50, &[52, 51, 52, 54])"#, "a panic", r#"([51, 52], 52, [53])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", receive(50, &[49, 50]))) {
        Ok(text) => report(r#"receive(50, &[49, 50])"#, &text, r#"([], 50, [])"#),
        Err(_) => report(r#"receive(50, &[49, 50])"#, "a panic", r#"([], 50, [])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", receive(0, &[3, 2, 5]))) {
        Ok(text) => report(r#"receive(0, &[3, 2, 5])"#, &text, r#"([], 0, [1, 4])"#),
        Err(_) => report(r#"receive(0, &[3, 2, 5])"#, "a panic", r#"([], 0, [1, 4])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", receive(0, &[3, 2, 1]))) {
        Ok(text) => report(r#"receive(0, &[3, 2, 1])"#, &text, r#"([1, 2, 3], 3, [])"#),
        Err(_) => report(r#"receive(0, &[3, 2, 1])"#, "a panic", r#"([1, 2, 3], 3, [])"#),
    }
}
