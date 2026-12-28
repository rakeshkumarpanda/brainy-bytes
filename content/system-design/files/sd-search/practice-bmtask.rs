// 2.7 Search and typeahead
// Assignment: Write BM25 and sort the pages. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-bmtask.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn search(pages: &[&str], question: &str, k1: f64, b: f64) -> Vec<(usize, f64)> {
    // your code here. (score * 1000.0).round() / 1000.0 leaves 3 digits, and total_cmp compares two floats
    vec![(99, 0.0)]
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
    match std::panic::catch_unwind(|| format!("{:?}", search(&["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot", 1.2, 0.75))) {
        Ok(text) => report(r#"search(&["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot", 1.2, 0.75)"#, &text, r#"[(0, 1.32), (1, 0.872), (2, 0.56)]"#),
        Err(_) => report(r#"search(&["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot", 1.2, 0.75)"#, "a panic", r#"[(0, 1.32), (1, 0.872), (2, 0.56)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", search(&["a b", "a b"], "b b", 1.2, 0.75))) {
        Ok(text) => report(r#"search(&["a b", "a b"], "b b", 1.2, 0.75)"#, &text, r#"[(0, 0.182), (1, 0.182)]"#),
        Err(_) => report(r#"search(&["a b", "a b"], "b b", 1.2, 0.75)"#, "a panic", r#"[(0, 0.182), (1, 0.182)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", search(&["a a a", "a b c"], "a", 0.0, 0.75))) {
        Ok(text) => report(r#"search(&["a a a", "a b c"], "a", 0.0, 0.75)"#, &text, r#"[(0, 0.182), (1, 0.182)]"#),
        Err(_) => report(r#"search(&["a a a", "a b c"], "a", 0.0, 0.75)"#, "a panic", r#"[(0, 0.182), (1, 0.182)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", search(&["x y"], "z", 1.2, 0.75))) {
        Ok(text) => report(r#"search(&["x y"], "z", 1.2, 0.75)"#, &text, r#"[]"#),
        Err(_) => report(r#"search(&["x y"], "z", 1.2, 0.75)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", search(&[], "red", 1.2, 0.75))) {
        Ok(text) => report(r#"search(&[], "red", 1.2, 0.75)"#, &text, r#"[]"#),
        Err(_) => report(r#"search(&[], "red", 1.2, 0.75)"#, "a panic", r#"[]"#),
    }
}
