// 8.3 Chat and presence
// Assignment: The ticks of a group. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-ticks.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
type Mark = (u32, u32); // delivered and read

fn ticks(n: u32, marks: &[Mark]) -> &'static str {
    if marks.iter().all(|&(_, read)| read >= n) {
        "read"
    } else if marks.iter().all(|&(delivered, _)| delivered >= n) {
        "delivered"
    } else {
        "sent"
    }
}

fn merge(old: Mark, new: Mark) -> Mark {
    (old.0.max(new.0), old.1.max(new.1))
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
    match std::panic::catch_unwind(|| format!("{:?}", ticks(5, &[(7, 6), (5, 5)]))) {
        Ok(text) => report(r#"ticks(5, &[(7, 6), (5, 5)])"#, &text, r#""read""#),
        Err(_) => report(r#"ticks(5, &[(7, 6), (5, 5)])"#, "a panic", r#""read""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", ticks(5, &[(7, 6), (5, 4)]))) {
        Ok(text) => report(r#"ticks(5, &[(7, 6), (5, 4)])"#, &text, r#""delivered""#),
        Err(_) => report(r#"ticks(5, &[(7, 6), (5, 4)])"#, "a panic", r#""delivered""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", ticks(5, &[(7, 6), (4, 4)]))) {
        Ok(text) => report(r#"ticks(5, &[(7, 6), (4, 4)])"#, &text, r#""sent""#),
        Err(_) => report(r#"ticks(5, &[(7, 6), (4, 4)])"#, "a panic", r#""sent""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", merge((5, 3), (4, 4)))) {
        Ok(text) => report(r#"merge((5, 3), (4, 4))"#, &text, r#"(5, 4)"#),
        Err(_) => report(r#"merge((5, 3), (4, 4))"#, "a panic", r#"(5, 4)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", merge(merge((0, 0), (9, 9)), (2, 1)))) {
        Ok(text) => report(r#"merge(merge((0, 0), (9, 9)), (2, 1))"#, &text, r#"(9, 9)"#),
        Err(_) => report(r#"merge(merge((0, 0), (9, 9)), (2, 1))"#, "a panic", r#"(9, 9)"#),
    }
}
