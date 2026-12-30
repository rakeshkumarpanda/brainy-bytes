// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: How long does the right survive?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-window.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::cmp::Reverse;

struct Service {
    name: &'static str,
    exp: i32,
    push: Option<i32>,
    cache: Option<(i32, i32)>, // when it asked, and for how many seconds it remembers
}

fn windows(services: &[Service], revoked_at: i32) -> Vec<(i32, &'static str)> {
    let mut out: Vec<_> = services
        .iter()
        .map(|s| {
            let cache = s.cache.map(|(asked, seconds)| if asked >= revoked_at { revoked_at } else { asked + seconds });
            let end = s.exp.min(s.push.unwrap_or(s.exp)).min(cache.unwrap_or(s.exp));
            (0.max(end - revoked_at), s.name)
        })
        .collect();
    out.sort_by_key(|&(seconds, name)| (Reverse(seconds), name));
    out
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
    match std::panic::catch_unwind(|| format!("{:?}", windows(&[Service { name: "orders", exp: 600, push: None, cache: None }, Service { name: "mail", exp: 600, push: Some(102), cache: None }], 100))) {
        Ok(text) => report(r#"windows(&[Service { name: "orders", exp: 600, push: None, cache: None }, Service { name: "mail", exp: 600, push: Some(102), cache: None }], 100)"#, &text, r#"[(500, "orders"), (2, "mail")]"#),
        Err(_) => report(r#"windows(&[Service { name: "orders", exp: 600, push: None, cache: None }, Service { name: "mail", exp: 600, push: Some(102), cache: None }], 100)"#, "a panic", r#"[(500, "orders"), (2, "mail")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", windows(&[Service { name: "a", exp: 600, push: None, cache: Some((90, 30)) }, Service { name: "b", exp: 110, push: None, cache: Some((90, 30)) }], 100))) {
        Ok(text) => report(r#"windows(&[Service { name: "a", exp: 600, push: None, cache: Some((90, 30)) }, Service { name: "b", exp: 110, push: None, cache: Some((90, 30)) }], 100)"#, &text, r#"[(20, "a"), (10, "b")]"#),
        Err(_) => report(r#"windows(&[Service { name: "a", exp: 600, push: None, cache: Some((90, 30)) }, Service { name: "b", exp: 110, push: None, cache: Some((90, 30)) }], 100)"#, "a panic", r#"[(20, "a"), (10, "b")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", windows(&[Service { name: "a", exp: 600, push: None, cache: Some((100, 30)) }, Service { name: "b", exp: 50, push: None, cache: None }], 100))) {
        Ok(text) => report(r#"windows(&[Service { name: "a", exp: 600, push: None, cache: Some((100, 30)) }, Service { name: "b", exp: 50, push: None, cache: None }], 100)"#, &text, r#"[(0, "a"), (0, "b")]"#),
        Err(_) => report(r#"windows(&[Service { name: "a", exp: 600, push: None, cache: Some((100, 30)) }, Service { name: "b", exp: 50, push: None, cache: None }], 100)"#, "a panic", r#"[(0, "a"), (0, "b")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", windows(&[Service { name: "a", exp: 600, push: None, cache: Some((20, 30)) }], 100))) {
        Ok(text) => report(r#"windows(&[Service { name: "a", exp: 600, push: None, cache: Some((20, 30)) }], 100)"#, &text, r#"[(0, "a")]"#),
        Err(_) => report(r#"windows(&[Service { name: "a", exp: 600, push: None, cache: Some((20, 30)) }], 100)"#, "a panic", r#"[(0, "a")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", windows(&[], 5))) {
        Ok(text) => report(r#"windows(&[], 5)"#, &text, r#"[]"#),
        Err(_) => report(r#"windows(&[], 5)"#, "a panic", r#"[]"#),
    }
}
