// 2.6 Rate limiting and load shedding
// Assignment: Write GCRA with a waiting time. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-gcratask.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn gcra(times: &[u64], step: u64, size: u64) -> Vec<u64> {
    let mut due = 0;
    let tolerance = (size - 1) * step;
    let mut waits = Vec::new();
    for &now in times {
        let start = now.max(due);
        let ahead = start - now;
        if ahead <= tolerance {
            due = start + step;
            waits.push(0);
        } else {
            waits.push(ahead - tolerance);
        }
    }
    waits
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
    match std::panic::catch_unwind(|| format!("{:?}", gcra(&[0, 0, 0, 0, 0, 1000, 2000], 2000, 4))) {
        Ok(text) => report(r#"gcra(&[0, 0, 0, 0, 0, 1000, 2000], 2000, 4)"#, &text, r#"[0, 0, 0, 0, 2000, 1000, 0]"#),
        Err(_) => report(r#"gcra(&[0, 0, 0, 0, 0, 1000, 2000], 2000, 4)"#, "a panic", r#"[0, 0, 0, 0, 2000, 1000, 0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", gcra(&[0, 100, 200], 200, 1))) {
        Ok(text) => report(r#"gcra(&[0, 100, 200], 200, 1)"#, &text, r#"[0, 100, 0]"#),
        Err(_) => report(r#"gcra(&[0, 100, 200], 200, 1)"#, "a panic", r#"[0, 100, 0]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", gcra(&[0, 0, 0], 200, 2))) {
        Ok(text) => report(r#"gcra(&[0, 0, 0], 200, 2)"#, &text, r#"[0, 0, 200]"#),
        Err(_) => report(r#"gcra(&[0, 0, 0], 200, 2)"#, "a panic", r#"[0, 0, 200]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", gcra(&[], 200, 2))) {
        Ok(text) => report(r#"gcra(&[], 200, 2)"#, &text, r#"[]"#),
        Err(_) => report(r#"gcra(&[], 200, 2)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", gcra(&[5000, 5000, 9000], 1000, 1))) {
        Ok(text) => report(r#"gcra(&[5000, 5000, 9000], 1000, 1)"#, &text, r#"[0, 1000, 0]"#),
        Err(_) => report(r#"gcra(&[5000, 5000, 9000], 1000, 1)"#, "a panic", r#"[0, 1000, 0]"#),
    }
}
