// 8.5 Design nearby search and ride hailing
// Assignment: The cells that a circle may touch. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-cells.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn cells(x: i32, y: i32, r: i32, size: i32) -> Vec<(i32, i32)> {
    let touched = |middle: i32| (middle - r).max(0) / size..=(middle + r) / size;
    touched(x).flat_map(|i| touched(y).map(move |j| (i, j))).collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", cells(49, 45, 15, 25))) {
        Ok(text) => report(r#"cells(49, 45, 15, 25)"#, &text, r#"[(1, 1), (1, 2), (2, 1), (2, 2)]"#),
        Err(_) => report(r#"cells(49, 45, 15, 25)"#, "a panic", r#"[(1, 1), (1, 2), (2, 1), (2, 2)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", cells(12, 12, 5, 25))) {
        Ok(text) => report(r#"cells(12, 12, 5, 25)"#, &text, r#"[(0, 0)]"#),
        Err(_) => report(r#"cells(12, 12, 5, 25)"#, "a panic", r#"[(0, 0)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", cells(49, 45, 25, 10).len())) {
        Ok(text) => report(r#"cells(49, 45, 25, 10).len()"#, &text, r#"36"#),
        Err(_) => report(r#"cells(49, 45, 25, 10).len()"#, "a panic", r#"36"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", cells(2, 2, 5, 25))) {
        Ok(text) => report(r#"cells(2, 2, 5, 25)"#, &text, r#"[(0, 0)]"#),
        Err(_) => report(r#"cells(2, 2, 5, 25)"#, "a panic", r#"[(0, 0)]"#),
    }
}
