// 8.4 Collaborative editing and offline sync
// Assignment: A deletion that was split. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-rewrite.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
type Range = (u32, u32); // start and length

fn rewrite(start: u32, length: u32, q: u32, n: u32) -> Vec<Range> {
    // your code here
    vec![]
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
    match std::panic::catch_unwind(|| format!("{:?}", rewrite(5, 3, 2, 4))) {
        Ok(text) => report(r#"rewrite(5, 3, 2, 4)"#, &text, r#"[(9, 3)]"#),
        Err(_) => report(r#"rewrite(5, 3, 2, 4)"#, "a panic", r#"[(9, 3)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rewrite(5, 3, 8, 4))) {
        Ok(text) => report(r#"rewrite(5, 3, 8, 4)"#, &text, r#"[(5, 3)]"#),
        Err(_) => report(r#"rewrite(5, 3, 8, 4)"#, "a panic", r#"[(5, 3)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rewrite(5, 3, 5, 1))) {
        Ok(text) => report(r#"rewrite(5, 3, 5, 1)"#, &text, r#"[(6, 3)]"#),
        Err(_) => report(r#"rewrite(5, 3, 5, 1)"#, "a panic", r#"[(6, 3)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rewrite(5, 3, 6, 2))) {
        Ok(text) => report(r#"rewrite(5, 3, 6, 2)"#, &text, r#"[(5, 1), (7, 2)]"#),
        Err(_) => report(r#"rewrite(5, 3, 6, 2)"#, "a panic", r#"[(5, 1), (7, 2)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rewrite(0, 10, 9, 1))) {
        Ok(text) => report(r#"rewrite(0, 10, 9, 1)"#, &text, r#"[(0, 9), (1, 1)]"#),
        Err(_) => report(r#"rewrite(0, 10, 9, 1)"#, "a panic", r#"[(0, 9), (1, 1)]"#),
    }
}
