// 4.5 Isolation anomalies and distributed transactions
// Assignment: After the crash. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-recover.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn decide(states: &[&str], log: Option<&str>) -> &'static str {
    let yes = log == Some("commit") || states.contains(&"committed");
    let no = matches!(log, Some("abort" | "")) || states.contains(&"aborted") || states.contains(&"working");
    match (yes, no) {
        (true, true) => "broken",
        (true, false) => "commit",
        (false, true) => "abort",
        (false, false) => "wait",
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
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["yes", "yes"], Some("commit")))) {
        Ok(text) => report(r#"decide(&["yes", "yes"], Some("commit"))"#, &text, r#""commit""#),
        Err(_) => report(r#"decide(&["yes", "yes"], Some("commit"))"#, "a panic", r#""commit""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["yes", "yes"], Some("")))) {
        Ok(text) => report(r#"decide(&["yes", "yes"], Some(""))"#, &text, r#""abort""#),
        Err(_) => report(r#"decide(&["yes", "yes"], Some(""))"#, "a panic", r#""abort""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["yes", "yes"], None))) {
        Ok(text) => report(r#"decide(&["yes", "yes"], None)"#, &text, r#""wait""#),
        Err(_) => report(r#"decide(&["yes", "yes"], None)"#, "a panic", r#""wait""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["yes", "committed"], None))) {
        Ok(text) => report(r#"decide(&["yes", "committed"], None)"#, &text, r#""commit""#),
        Err(_) => report(r#"decide(&["yes", "committed"], None)"#, "a panic", r#""commit""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["yes", "working"], None))) {
        Ok(text) => report(r#"decide(&["yes", "working"], None)"#, &text, r#""abort""#),
        Err(_) => report(r#"decide(&["yes", "working"], None)"#, "a panic", r#""abort""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["yes", "aborted"], None))) {
        Ok(text) => report(r#"decide(&["yes", "aborted"], None)"#, &text, r#""abort""#),
        Err(_) => report(r#"decide(&["yes", "aborted"], None)"#, "a panic", r#""abort""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["committed", "aborted"], None))) {
        Ok(text) => report(r#"decide(&["committed", "aborted"], None)"#, &text, r#""broken""#),
        Err(_) => report(r#"decide(&["committed", "aborted"], None)"#, "a panic", r#""broken""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["committed", "yes"], Some("")))) {
        Ok(text) => report(r#"decide(&["committed", "yes"], Some(""))"#, &text, r#""broken""#),
        Err(_) => report(r#"decide(&["committed", "yes"], Some(""))"#, "a panic", r#""broken""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(&["working", "yes"], Some("commit")))) {
        Ok(text) => report(r#"decide(&["working", "yes"], Some("commit"))"#, &text, r#""broken""#),
        Err(_) => report(r#"decide(&["working", "yes"], Some("commit"))"#, "a panic", r#""broken""#),
    }
}
