// 2.1 Load balancers, proxies and gateways
// Assignment: Two choices that also see errors. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-twochoice.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn pick(a: usize, b: usize, open_now: &[u32], errors: &[u32], penalty: u32) -> usize {
    let score = |s: usize| open_now[s] + errors[s] * penalty;
    if score(a) <= score(b) { a } else { b }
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
    match std::panic::catch_unwind(|| format!("{:?}", pick(0, 1, &[3, 5], &[0, 0], 10))) {
        Ok(text) => report(r#"pick(0, 1, &[3, 5], &[0, 0], 10)"#, &text, r#"0"#),
        Err(_) => report(r#"pick(0, 1, &[3, 5], &[0, 0], 10)"#, "a panic", r#"0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", pick(0, 1, &[0, 5], &[2, 0], 10))) {
        Ok(text) => report(r#"pick(0, 1, &[0, 5], &[2, 0], 10)"#, &text, r#"1"#),
        Err(_) => report(r#"pick(0, 1, &[0, 5], &[2, 0], 10)"#, "a panic", r#"1"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", pick(1, 0, &[4, 4], &[0, 0], 10))) {
        Ok(text) => report(r#"pick(1, 0, &[4, 4], &[0, 0], 10)"#, &text, r#"1"#),
        Err(_) => report(r#"pick(1, 0, &[4, 4], &[0, 0], 10)"#, "a panic", r#"1"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", pick(2, 0, &[1, 9, 0], &[0, 0, 1], 0))) {
        Ok(text) => report(r#"pick(2, 0, &[1, 9, 0], &[0, 0, 1], 0)"#, &text, r#"2"#),
        Err(_) => report(r#"pick(2, 0, &[1, 9, 0], &[0, 0, 1], 0)"#, "a panic", r#"2"#),
    }
}
