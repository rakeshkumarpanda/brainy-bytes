// 4.3 Consistency: what readers may expect
// Assignment: A copy that waits for reasons. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-hold.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
// writer, number, and what the author had seen of the others as pairs of writer and number
type Message = (&'static str, u32, &'static [(&'static str, u32)]);

fn deliver(messages: &[Message]) -> Vec<(&'static str, u32)> {
    // your code here
    messages.iter().map(|&(writer, number, _)| (writer, number)).collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", deliver(&[("asha", 1, &[]), ("bilal", 1, &[("asha", 2)]), ("asha", 2, &[])]))) {
        Ok(text) => report(r#"deliver(&[("asha", 1, &[]), ("bilal", 1, &[("asha", 2)]), ("asha", 2, &[])])"#, &text, r#"[("asha", 1), ("asha", 2), ("bilal", 1)]"#),
        Err(_) => report(r#"deliver(&[("asha", 1, &[]), ("bilal", 1, &[("asha", 2)]), ("asha", 2, &[])])"#, "a panic", r#"[("asha", 1), ("asha", 2), ("bilal", 1)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliver(&[("asha", 2, &[]), ("chen", 1, &[]), ("asha", 1, &[])]))) {
        Ok(text) => report(r#"deliver(&[("asha", 2, &[]), ("chen", 1, &[]), ("asha", 1, &[])])"#, &text, r#"[("chen", 1), ("asha", 1), ("asha", 2)]"#),
        Err(_) => report(r#"deliver(&[("asha", 2, &[]), ("chen", 1, &[]), ("asha", 1, &[])])"#, "a panic", r#"[("chen", 1), ("asha", 1), ("asha", 2)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliver(&[("asha", 1, &[]), ("asha", 1, &[]), ("asha", 2, &[])]))) {
        Ok(text) => report(r#"deliver(&[("asha", 1, &[]), ("asha", 1, &[]), ("asha", 2, &[])])"#, &text, r#"[("asha", 1), ("asha", 2)]"#),
        Err(_) => report(r#"deliver(&[("asha", 1, &[]), ("asha", 1, &[]), ("asha", 2, &[])])"#, "a panic", r#"[("asha", 1), ("asha", 2)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliver(&[("c", 1, &[("b", 1)]), ("b", 1, &[("a", 1)]), ("a", 1, &[])]))) {
        Ok(text) => report(r#"deliver(&[("c", 1, &[("b", 1)]), ("b", 1, &[("a", 1)]), ("a", 1, &[])])"#, &text, r#"[("a", 1), ("b", 1), ("c", 1)]"#),
        Err(_) => report(r#"deliver(&[("c", 1, &[("b", 1)]), ("b", 1, &[("a", 1)]), ("a", 1, &[])])"#, "a panic", r#"[("a", 1), ("b", 1), ("c", 1)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", deliver(&[("a", 2, &[]), ("b", 1, &[("a", 2)])]))) {
        Ok(text) => report(r#"deliver(&[("a", 2, &[]), ("b", 1, &[("a", 2)])])"#, &text, r#"[]"#),
        Err(_) => report(r#"deliver(&[("a", 2, &[]), ("b", 1, &[("a", 2)])])"#, "a panic", r#"[]"#),
    }
}
