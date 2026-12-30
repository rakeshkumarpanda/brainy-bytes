// 8.15 Staff level design
// Assignment: The longest chain. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 practice-chain.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// Each piece has a name, its weeks and the pieces that must be finished before.
type Piece = (&'static str, u32, Vec<&'static str>);

/// Returns None if pieces wait for each other in a circle.
fn programme(work: &[Piece]) -> Option<(u32, Vec<&'static str>)> {
    // your code here
    Some((99, vec![]))
}

/// show writes the result as the tests expect it.
fn show(result: Option<(u32, Vec<&'static str>)>) -> String {
    match result {
        Some((end, critical)) => format!("({end}, [{}])", critical.join(", ")),
        None => "(None, [])".to_string(),
    }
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
    match std::panic::catch_unwind(|| format!("{:?}", show(programme(&[("a", 4, vec![]), ("b", 6, vec!["a"]), ("c", 9, vec!["a"]), ("d", 5, vec!["b"]), ("e", 3, vec!["c", "d"])])))) {
        Ok(text) => report(r#"show(programme(&[("a", 4, vec![]), ("b", 6, vec!["a"]), ("c", 9, vec!["a"]), ("d", 5, vec!["b"]), ("e", 3, vec!["c", "d"])]))"#, &text, r#""(18, [a, b, d, e])""#),
        Err(_) => report(r#"show(programme(&[("a", 4, vec![]), ("b", 6, vec!["a"]), ("c", 9, vec!["a"]), ("d", 5, vec!["b"]), ("e", 3, vec!["c", "d"])]))"#, "a panic", r#""(18, [a, b, d, e])""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(programme(&[("end", 1, vec!["x", "y"]), ("x", 2, vec![]), ("y", 2, vec![])])))) {
        Ok(text) => report(r#"show(programme(&[("end", 1, vec!["x", "y"]), ("x", 2, vec![]), ("y", 2, vec![])]))"#, &text, r#""(3, [end, x, y])""#),
        Err(_) => report(r#"show(programme(&[("end", 1, vec!["x", "y"]), ("x", 2, vec![]), ("y", 2, vec![])]))"#, "a panic", r#""(3, [end, x, y])""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(programme(&[("a", 1, vec!["b"]), ("b", 1, vec!["a"])])))) {
        Ok(text) => report(r#"show(programme(&[("a", 1, vec!["b"]), ("b", 1, vec!["a"])]))"#, &text, r#""(None, [])""#),
        Err(_) => report(r#"show(programme(&[("a", 1, vec!["b"]), ("b", 1, vec!["a"])]))"#, "a panic", r#""(None, [])""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(programme(&[])))) {
        Ok(text) => report(r#"show(programme(&[]))"#, &text, r#""(0, [])""#),
        Err(_) => report(r#"show(programme(&[]))"#, "a panic", r#""(0, [])""#),
    }
}
