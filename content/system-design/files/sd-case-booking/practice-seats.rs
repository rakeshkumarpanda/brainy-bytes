// 8.6 Design ticket booking and flash sales
// Assignment: Holds that end by themselves. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-seats.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// Each event is (minute, kind, who).
fn seats(events: &[(u32, &str, &str)], length: u32) -> Vec<bool> {
    // your code here
    vec![]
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
    match std::panic::catch_unwind(|| format!("{:?}", seats(&[(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10))) {
        Ok(text) => report(r#"seats(&[(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10)"#, &text, r#"[true, false, true, false]"#),
        Err(_) => report(r#"seats(&[(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10)"#, "a panic", r#"[true, false, true, false]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", seats(&[(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10))) {
        Ok(text) => report(r#"seats(&[(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10)"#, &text, r#"[true, true, false, true]"#),
        Err(_) => report(r#"seats(&[(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10)"#, "a panic", r#"[true, true, false, true]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", seats(&[(0, "hold", "A"), (12, "pay", "A")], 10))) {
        Ok(text) => report(r#"seats(&[(0, "hold", "A"), (12, "pay", "A")], 10)"#, &text, r#"[true, false]"#),
        Err(_) => report(r#"seats(&[(0, "hold", "A"), (12, "pay", "A")], 10)"#, "a panic", r#"[true, false]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", seats(&[], 10))) {
        Ok(text) => report(r#"seats(&[], 10)"#, &text, r#"[]"#),
        Err(_) => report(r#"seats(&[], 10)"#, "a panic", r#"[]"#),
    }
}
