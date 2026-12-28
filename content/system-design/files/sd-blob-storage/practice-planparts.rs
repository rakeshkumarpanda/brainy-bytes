// 2.4 Object and blob storage
// Assignment: Plan the parts of an upload. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-planparts.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn plan(size: u32, wanted: u32, done: &[u32]) -> Vec<(u32, u32, u32)> {
    // your code here. One missing part is (number, start, length)
    vec![(0, 0, 0)]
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
    match std::panic::catch_unwind(|| format!("{:?}", plan(22, 10, &[]))) {
        Ok(text) => report(r#"plan(22, 10, &[])"#, &text, r#"[(1, 0, 10), (2, 10, 10), (3, 20, 2)]"#),
        Err(_) => report(r#"plan(22, 10, &[])"#, "a panic", r#"[(1, 0, 10), (2, 10, 10), (3, 20, 2)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(22, 10, &[1, 3]))) {
        Ok(text) => report(r#"plan(22, 10, &[1, 3])"#, &text, r#"[(2, 10, 10)]"#),
        Err(_) => report(r#"plan(22, 10, &[1, 3])"#, "a panic", r#"[(2, 10, 10)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(12, 1, &[]))) {
        Ok(text) => report(r#"plan(12, 1, &[])"#, &text, r#"[(1, 0, 5), (2, 5, 5), (3, 10, 2)]"#),
        Err(_) => report(r#"plan(12, 1, &[])"#, "a panic", r#"[(1, 0, 5), (2, 5, 5), (3, 10, 2)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(200000, 5, &(2..=10000).collect::<Vec<_>>()))) {
        Ok(text) => report(r#"plan(200000, 5, &(2..=10000).collect::<Vec<_>>())"#, &text, r#"[(1, 0, 20)]"#),
        Err(_) => report(r#"plan(200000, 5, &(2..=10000).collect::<Vec<_>>())"#, "a panic", r#"[(1, 0, 20)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(10, 5, &[1, 2]))) {
        Ok(text) => report(r#"plan(10, 5, &[1, 2])"#, &text, r#"[]"#),
        Err(_) => report(r#"plan(10, 5, &[1, 2])"#, "a panic", r#"[]"#),
    }
}
