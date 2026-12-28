// 1.2 Networking that changes designs
// Assignment: A caching resolver. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-resolver.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

fn upstream_queries(lookups: &[(u32, &str)], ttl: u32) -> u32 {
    let mut expires = HashMap::new();
    let mut count = 0;
    for &(second, name) in lookups {
        if expires.get(name).is_some_and(|&until| second < until) {
            continue;
        }
        expires.insert(name, second + ttl);
        count += 1;
    }
    count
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
    match std::panic::catch_unwind(|| format!("{:?}", upstream_queries(&[(0, "a"), (1, "a"), (3, "b"), (4, "a"), (6, "a"), (7, "b"), (12, "a")], 5))) {
        Ok(text) => report(r#"upstream_queries(&[(0, "a"), (1, "a"), (3, "b"), (4, "a"), (6, "a"), (7, "b"), (12, "a")], 5)"#, &text, r#"4"#),
        Err(_) => report(r#"upstream_queries(&[(0, "a"), (1, "a"), (3, "b"), (4, "a"), (6, "a"), (7, "b"), (12, "a")], 5)"#, "a panic", r#"4"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", upstream_queries(&[(0, "a"), (59, "a"), (60, "a")], 60))) {
        Ok(text) => report(r#"upstream_queries(&[(0, "a"), (59, "a"), (60, "a")], 60)"#, &text, r#"2"#),
        Err(_) => report(r#"upstream_queries(&[(0, "a"), (59, "a"), (60, "a")], 60)"#, "a panic", r#"2"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", upstream_queries(&[], 30))) {
        Ok(text) => report(r#"upstream_queries(&[], 30)"#, &text, r#"0"#),
        Err(_) => report(r#"upstream_queries(&[], 30)"#, "a panic", r#"0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", upstream_queries(&[(0, "x"), (0, "y"), (0, "x")], 1))) {
        Ok(text) => report(r#"upstream_queries(&[(0, "x"), (0, "y"), (0, "x")], 1)"#, &text, r#"2"#),
        Err(_) => report(r#"upstream_queries(&[(0, "x"), (0, "y"), (0, "x")], 1)"#, "a panic", r#"2"#),
    }
}
