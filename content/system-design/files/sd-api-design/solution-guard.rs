// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Assignment: Can this change go live?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-guard.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeSet;

/// The fields are pairs. In a request the second part says whether the field is required, in an answer it is the type.
struct Contract {
    request: &'static [(&'static str, bool)],
    answer: &'static [(&'static str, &'static str)],
}

fn breaks(old: &Contract, new: &Contract) -> Vec<&'static str> {
    let mut bad = BTreeSet::new(); // keeps the names sorted and each name once
    for &(field, needed) in new.request {
        if needed && !old.request.contains(&(field, true)) {
            bad.insert(field);
        }
    }
    for promise in old.answer {
        if !new.answer.contains(promise) {
            bad.insert(promise.0);
        }
    }
    bad.into_iter().collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", breaks(&Contract { request: &[("a", true)], answer: &[("x", "int")] }, &Contract { request: &[("a", true)], answer: &[("x", "int"), ("y", "int")] }))) {
        Ok(text) => report(r#"breaks(&Contract { request: &[("a", true)], answer: &[("x", "int")] }, &Contract { request: &[("a", true)], answer: &[("x", "int"), ("y", "int")] })"#, &text, r#"[]"#),
        Err(_) => report(r#"breaks(&Contract { request: &[("a", true)], answer: &[("x", "int")] }, &Contract { request: &[("a", true)], answer: &[("x", "int"), ("y", "int")] })"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", breaks(&Contract { request: &[("a", true)], answer: &[("x", "int")] }, &Contract { request: &[("a", true), ("b", true), ("c", false)], answer: &[("x", "text")] }))) {
        Ok(text) => report(r#"breaks(&Contract { request: &[("a", true)], answer: &[("x", "int")] }, &Contract { request: &[("a", true), ("b", true), ("c", false)], answer: &[("x", "text")] })"#, &text, r#"["b", "x"]"#),
        Err(_) => report(r#"breaks(&Contract { request: &[("a", true)], answer: &[("x", "int")] }, &Contract { request: &[("a", true), ("b", true), ("c", false)], answer: &[("x", "text")] })"#, "a panic", r#"["b", "x"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", breaks(&Contract { request: &[("a", false)], answer: &[("x", "int"), ("z", "int")] }, &Contract { request: &[("a", true)], answer: &[("x", "int")] }))) {
        Ok(text) => report(r#"breaks(&Contract { request: &[("a", false)], answer: &[("x", "int"), ("z", "int")] }, &Contract { request: &[("a", true)], answer: &[("x", "int")] })"#, &text, r#"["a", "z"]"#),
        Err(_) => report(r#"breaks(&Contract { request: &[("a", false)], answer: &[("x", "int"), ("z", "int")] }, &Contract { request: &[("a", true)], answer: &[("x", "int")] })"#, "a panic", r#"["a", "z"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", breaks(&Contract { request: &[("a", true)], answer: &[] }, &Contract { request: &[], answer: &[] }))) {
        Ok(text) => report(r#"breaks(&Contract { request: &[("a", true)], answer: &[] }, &Contract { request: &[], answer: &[] })"#, &text, r#"[]"#),
        Err(_) => report(r#"breaks(&Contract { request: &[("a", true)], answer: &[] }, &Contract { request: &[], answer: &[] })"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", breaks(&Contract { request: &[], answer: &[("n", "int")] }, &Contract { request: &[("n", true)], answer: &[] }))) {
        Ok(text) => report(r#"breaks(&Contract { request: &[], answer: &[("n", "int")] }, &Contract { request: &[("n", true)], answer: &[] })"#, &text, r#"["n"]"#),
        Err(_) => report(r#"breaks(&Contract { request: &[], answer: &[("n", "int")] }, &Contract { request: &[("n", true)], answer: &[] })"#, "a panic", r#"["n"]"#),
    }
}
