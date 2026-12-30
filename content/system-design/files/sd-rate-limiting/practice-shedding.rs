// 2.6 Rate limiting and load shedding
// Assignment: Refuse the least important first. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-shedding.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn shed(requests: &[(u32, u32)], capacity: u32) -> Vec<usize> {
    // your code here. A request is (class, cost), and sort_by_key keeps the order of equal elements
    vec![99]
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
    match std::panic::catch_unwind(|| format!("{:?}", shed(&[(1, 1), (0, 1), (2, 1), (0, 1)], 3))) {
        Ok(text) => report(r#"shed(&[(1, 1), (0, 1), (2, 1), (0, 1)], 3)"#, &text, r#"[0, 1, 3]"#),
        Err(_) => report(r#"shed(&[(1, 1), (0, 1), (2, 1), (0, 1)], 3)"#, "a panic", r#"[0, 1, 3]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", shed(&[(2, 5), (1, 5), (0, 5)], 10))) {
        Ok(text) => report(r#"shed(&[(2, 5), (1, 5), (0, 5)], 10)"#, &text, r#"[1, 2]"#),
        Err(_) => report(r#"shed(&[(2, 5), (1, 5), (0, 5)], 10)"#, "a panic", r#"[1, 2]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", shed(&[(0, 8), (0, 5), (1, 2)], 10))) {
        Ok(text) => report(r#"shed(&[(0, 8), (0, 5), (1, 2)], 10)"#, &text, r#"[0, 2]"#),
        Err(_) => report(r#"shed(&[(0, 8), (0, 5), (1, 2)], 10)"#, "a panic", r#"[0, 2]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", shed(&[(0, 1)], 0))) {
        Ok(text) => report(r#"shed(&[(0, 1)], 0)"#, &text, r#"[]"#),
        Err(_) => report(r#"shed(&[(0, 1)], 0)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", shed(&[], 5))) {
        Ok(text) => report(r#"shed(&[], 5)"#, &text, r#"[]"#),
        Err(_) => report(r#"shed(&[], 5)"#, "a panic", r#"[]"#),
    }
}
