// 8.9 Design a web crawler and a job scheduler
// Assignment: Plan the visits. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-visits.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn visits(pages: &[&'static str], gap: u32) -> Vec<(u32, &'static str)> {
    // your code here
    vec![(99, "?")]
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
    match std::panic::catch_unwind(|| format!("{:?}", visits(&["a", "a", "b"], 5))) {
        Ok(text) => report(r#"visits(&["a", "a", "b"], 5)"#, &text, r#"[(0, "a"), (1, "b"), (5, "a")]"#),
        Err(_) => report(r#"visits(&["a", "a", "b"], 5)"#, "a panic", r#"[(0, "a"), (1, "b"), (5, "a")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", visits(&["a", "a", "b", "b", "c"], 3))) {
        Ok(text) => report(r#"visits(&["a", "a", "b", "b", "c"], 3)"#, &text, r#"[(0, "a"), (1, "b"), (2, "c"), (3, "a"), (4, "b")]"#),
        Err(_) => report(r#"visits(&["a", "a", "b", "b", "c"], 3)"#, "a panic", r#"[(0, "a"), (1, "b"), (2, "c"), (3, "a"), (4, "b")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", visits(&["a", "a"], 1))) {
        Ok(text) => report(r#"visits(&["a", "a"], 1)"#, &text, r#"[(0, "a"), (1, "a")]"#),
        Err(_) => report(r#"visits(&["a", "a"], 1)"#, "a panic", r#"[(0, "a"), (1, "a")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", visits(&[], 5))) {
        Ok(text) => report(r#"visits(&[], 5)"#, &text, r#"[]"#),
        Err(_) => report(r#"visits(&[], 5)"#, "a panic", r#"[]"#),
    }
}
