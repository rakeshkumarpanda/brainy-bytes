// 8.16 Mock interviews and the final exam
// Assignment: The first bad version. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-firstbad.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn first_bad(n: u32, is_bad: impl Fn(u32) -> bool) -> (u32, u32) {
    let (mut low, mut high, mut calls) = (1, n + 1, 0);
    while low < high {
        let middle = (low + high) / 2;
        calls += 1;
        if is_bad(middle) {
            high = middle;
        } else {
            low = middle + 1;
        }
    }
    (if low <= n { low } else { 0 }, calls)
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
    match std::panic::catch_unwind(|| format!("{:?}", first_bad(8, |v| v >= 6))) {
        Ok(text) => report(r#"first_bad(8, |v| v >= 6)"#, &text, r#"(6, 3)"#),
        Err(_) => report(r#"first_bad(8, |v| v >= 6)"#, "a panic", r#"(6, 3)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", first_bad(1000, |v| v >= 731))) {
        Ok(text) => report(r#"first_bad(1000, |v| v >= 731)"#, &text, r#"(731, 10)"#),
        Err(_) => report(r#"first_bad(1000, |v| v >= 731)"#, "a panic", r#"(731, 10)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", first_bad(8, |_| false))) {
        Ok(text) => report(r#"first_bad(8, |_| false)"#, &text, r#"(0, 3)"#),
        Err(_) => report(r#"first_bad(8, |_| false)"#, "a panic", r#"(0, 3)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", first_bad(8, |_| true))) {
        Ok(text) => report(r#"first_bad(8, |_| true)"#, &text, r#"(1, 4)"#),
        Err(_) => report(r#"first_bad(8, |_| true)"#, "a panic", r#"(1, 4)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", first_bad(1, |_| true))) {
        Ok(text) => report(r#"first_bad(1, |_| true)"#, &text, r#"(1, 1)"#),
        Err(_) => report(r#"first_bad(1, |_| true)"#, "a panic", r#"(1, 1)"#),
    }
}
