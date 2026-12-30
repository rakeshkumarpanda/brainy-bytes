// 6.7 Resilience: when the neighbours are in trouble
// Assignment: A purse for retries. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-purse.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn retries(results: &str, most: f64, ratio: f64) -> i32 {
    let (mut tokens, mut allowed) = (most, 0);
    for r in results.chars() {
        if r == 's' {
            tokens = most.min(tokens + ratio);
        } else {
            tokens = (tokens - 1.0).max(0.0);
            if tokens > most / 2.0 {
                allowed += 1;
            }
        }
    }
    allowed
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
    match std::panic::catch_unwind(|| format!("{:?}", retries("ssfss", 10.0, 0.1))) {
        Ok(text) => report(r#"retries("ssfss", 10.0, 0.1)"#, &text, r#"1"#),
        Err(_) => report(r#"retries("ssfss", 10.0, 0.1)"#, "a panic", r#"1"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", retries("ffffffff", 10.0, 0.1))) {
        Ok(text) => report(r#"retries("ffffffff", 10.0, 0.1)"#, &text, r#"4"#),
        Err(_) => report(r#"retries("ffffffff", 10.0, 0.1)"#, "a panic", r#"4"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", retries("sfsfsfsf", 4.0, 1.0))) {
        Ok(text) => report(r#"retries("sfsfsfsf", 4.0, 1.0)"#, &text, r#"4"#),
        Err(_) => report(r#"retries("sfsfsfsf", 4.0, 1.0)"#, "a panic", r#"4"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", retries(&"ffss".repeat(3), 4.0, 0.5))) {
        Ok(text) => report(r#"retries(&"ffss".repeat(3), 4.0, 0.5)"#, &text, r#"1"#),
        Err(_) => report(r#"retries(&"ffss".repeat(3), 4.0, 0.5)"#, "a panic", r#"1"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", retries("", 10.0, 0.1))) {
        Ok(text) => report(r#"retries("", 10.0, 0.1)"#, &text, r#"0"#),
        Err(_) => report(r#"retries("", 10.0, 0.1)"#, "a panic", r#"0"#),
    }
}
