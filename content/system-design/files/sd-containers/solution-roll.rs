// 7.6 Containers and Kubernetes from zero
// Assignment: One step of a rolling update. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-roll.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn next_step(wanted: i32, surge: i32, missing: i32, old: i32, new_ready: i32, new_starting: i32) -> (i32, i32) {
    let stop = (old + new_ready - (wanted - missing)).clamp(0, old);
    let left = old - stop;
    let fresh = new_ready + new_starting;
    let start = (wanted - fresh).min(wanted + surge - left - fresh).max(0);
    (stop, start)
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
    match std::panic::catch_unwind(|| format!("{:?}", next_step(4, 1, 0, 4, 0, 0))) {
        Ok(text) => report(r#"next_step(4, 1, 0, 4, 0, 0)"#, &text, r#"(0, 1)"#),
        Err(_) => report(r#"next_step(4, 1, 0, 4, 0, 0)"#, "a panic", r#"(0, 1)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", next_step(4, 1, 0, 4, 0, 1))) {
        Ok(text) => report(r#"next_step(4, 1, 0, 4, 0, 1)"#, &text, r#"(0, 0)"#),
        Err(_) => report(r#"next_step(4, 1, 0, 4, 0, 1)"#, "a panic", r#"(0, 0)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", next_step(4, 1, 0, 4, 1, 0))) {
        Ok(text) => report(r#"next_step(4, 1, 0, 4, 1, 0)"#, &text, r#"(1, 1)"#),
        Err(_) => report(r#"next_step(4, 1, 0, 4, 1, 0)"#, "a panic", r#"(1, 1)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", next_step(4, 0, 1, 4, 0, 0))) {
        Ok(text) => report(r#"next_step(4, 0, 1, 4, 0, 0)"#, &text, r#"(1, 1)"#),
        Err(_) => report(r#"next_step(4, 0, 1, 4, 0, 0)"#, "a panic", r#"(1, 1)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", next_step(4, 1, 0, 1, 4, 0))) {
        Ok(text) => report(r#"next_step(4, 1, 0, 1, 4, 0)"#, &text, r#"(1, 0)"#),
        Err(_) => report(r#"next_step(4, 1, 0, 1, 4, 0)"#, "a panic", r#"(1, 0)"#),
    }
}
