// 4.3 Consistency: what readers may expect
// Assignment: Find the reads that came too late. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-stale.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
type Op = (&'static str, u32, u32, u32); // kind ("read" or "write"), version, start, end

fn violations(history: &[Op]) -> Vec<u32> {
    let mut bad = vec![];
    for &(kind, version, start, end) in history {
        if kind != "read" {
            continue;
        }
        let too_old = history.iter().any(|&(_, v, _, e)| e < start && v > version);
        let from_future = history.iter().any(|&(k, v, s, _)| k == "write" && v == version && s > end);
        if too_old || from_future {
            bad.push(start);
        }
    }
    bad.sort();
    bad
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
    match std::panic::catch_unwind(|| format!("{:?}", violations(&[("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 5, 8)]))) {
        Ok(text) => report(r#"violations(&[("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 5, 8)])"#, &text, r#"[5]"#),
        Err(_) => report(r#"violations(&[("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 5, 8)])"#, "a panic", r#"[5]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", violations(&[("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 3, 8)]))) {
        Ok(text) => report(r#"violations(&[("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 3, 8)])"#, &text, r#"[]"#),
        Err(_) => report(r#"violations(&[("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 3, 8)])"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", violations(&[("write", 1, 0, 2), ("read", 0, 3, 4), ("write", 2, 5, 9), ("read", 1, 6, 7)]))) {
        Ok(text) => report(r#"violations(&[("write", 1, 0, 2), ("read", 0, 3, 4), ("write", 2, 5, 9), ("read", 1, 6, 7)])"#, &text, r#"[3]"#),
        Err(_) => report(r#"violations(&[("write", 1, 0, 2), ("read", 0, 3, 4), ("write", 2, 5, 9), ("read", 1, 6, 7)])"#, "a panic", r#"[3]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", violations(&[("read", 1, 0, 1), ("write", 1, 2, 3)]))) {
        Ok(text) => report(r#"violations(&[("read", 1, 0, 1), ("write", 1, 2, 3)])"#, &text, r#"[0]"#),
        Err(_) => report(r#"violations(&[("read", 1, 0, 1), ("write", 1, 2, 3)])"#, "a panic", r#"[0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", violations(&[("write", 1, 0, 2), ("write", 2, 3, 9), ("read", 2, 4, 5), ("read", 1, 6, 7), ("read", 1, 8, 10)]))) {
        Ok(text) => report(r#"violations(&[("write", 1, 0, 2), ("write", 2, 3, 9), ("read", 2, 4, 5), ("read", 1, 6, 7), ("read", 1, 8, 10)])"#, &text, r#"[6, 8]"#),
        Err(_) => report(r#"violations(&[("write", 1, 0, 2), ("write", 2, 3, 9), ("read", 2, 4, 5), ("read", 1, 6, 7), ("read", 1, 8, 10)])"#, "a panic", r#"[6, 8]"#),
    }
}
