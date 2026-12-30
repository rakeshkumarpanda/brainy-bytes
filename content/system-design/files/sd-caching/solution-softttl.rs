// 2.2 Caching patterns and failures
// Assignment: A copy with two limits. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-softttl.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn decide(age: Option<u32>, soft: u32, hard: u32, lock_free: bool, db_ok: bool) -> &'static str {
    match age {
        Some(age) if age < soft => "fresh",
        Some(age) if age < hard && lock_free && db_ok => "old and renew",
        Some(age) if age < hard => "old",
        _ if !db_ok => "error",
        _ if lock_free => "build",
        _ => "wait",
    }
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
    match std::panic::catch_unwind(|| format!("{:?}", decide(Some(10), 60, 600, true, true))) {
        Ok(text) => report(r#"decide(Some(10), 60, 600, true, true)"#, &text, r#""fresh""#),
        Err(_) => report(r#"decide(Some(10), 60, 600, true, true)"#, "a panic", r#""fresh""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Some(90), 60, 600, true, true))) {
        Ok(text) => report(r#"decide(Some(90), 60, 600, true, true)"#, &text, r#""old and renew""#),
        Err(_) => report(r#"decide(Some(90), 60, 600, true, true)"#, "a panic", r#""old and renew""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Some(90), 60, 600, true, false))) {
        Ok(text) => report(r#"decide(Some(90), 60, 600, true, false)"#, &text, r#""old""#),
        Err(_) => report(r#"decide(Some(90), 60, 600, true, false)"#, "a panic", r#""old""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(None, 60, 600, false, true))) {
        Ok(text) => report(r#"decide(None, 60, 600, false, true)"#, &text, r#""wait""#),
        Err(_) => report(r#"decide(None, 60, 600, false, true)"#, "a panic", r#""wait""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Some(700), 60, 600, true, false))) {
        Ok(text) => report(r#"decide(Some(700), 60, 600, true, false)"#, &text, r#""error""#),
        Err(_) => report(r#"decide(Some(700), 60, 600, true, false)"#, "a panic", r#""error""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Some(600), 60, 600, true, true))) {
        Ok(text) => report(r#"decide(Some(600), 60, 600, true, true)"#, &text, r#""build""#),
        Err(_) => report(r#"decide(Some(600), 60, 600, true, true)"#, "a panic", r#""build""#),
    }
}
