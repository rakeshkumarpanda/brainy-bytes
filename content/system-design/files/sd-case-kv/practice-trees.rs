// 8.11 Design a distributed key value store
// Assignment: Compare two copies through a tree. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-trees.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// Every letter of a and b is the check number of one box.
fn compare(a: &str, b: &str) -> (Vec<usize>, usize) {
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
    match std::panic::catch_unwind(|| format!("{:?}", compare("abcdefgh", "abcdXfgh"))) {
        Ok(text) => report(r#"compare("abcdefgh", "abcdXfgh")"#, &text, r#"([4], 7)"#),
        Err(_) => report(r#"compare("abcdefgh", "abcdXfgh")"#, "a panic", r#"([4], 7)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", compare("abcdefgh", "abcdefgh"))) {
        Ok(text) => report(r#"compare("abcdefgh", "abcdefgh")"#, &text, r#"([], 1)"#),
        Err(_) => report(r#"compare("abcdefgh", "abcdefgh")"#, "a panic", r#"([], 1)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", compare("abcd", "Xbcd"))) {
        Ok(text) => report(r#"compare("abcd", "Xbcd")"#, &text, r#"([0], 5)"#),
        Err(_) => report(r#"compare("abcd", "Xbcd")"#, "a panic", r#"([0], 5)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", compare("abcd", "XbcY"))) {
        Ok(text) => report(r#"compare("abcd", "XbcY")"#, &text, r#"([0, 3], 7)"#),
        Err(_) => report(r#"compare("abcd", "XbcY")"#, "a panic", r#"([0, 3], 7)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", compare("a", "b"))) {
        Ok(text) => report(r#"compare("a", "b")"#, &text, r#"([0], 1)"#),
        Err(_) => report(r#"compare("a", "b")"#, "a panic", r#"([0], 1)"#),
    }
}
