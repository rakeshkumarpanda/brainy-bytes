// 4.5 Isolation anomalies and distributed transactions
// Assignment: Could they have run one after the other. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-circle.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
// Every letter of reads and writes is the name of a row.
fn order(transactions: &[(&str, &str)]) -> Option<Vec<usize>> {
    let share = |a: &str, b: &str| a.chars().any(|row| b.contains(row));
    let mut before = vec![vec![]; transactions.len()]; // who must run before each one
    for (a, (reads, mine)) in transactions.iter().enumerate() {
        for (b, (_, writes)) in transactions.iter().enumerate() {
            if a == b {
                continue;
            }
            if share(mine, writes) {
                return None;
            }
            if share(reads, writes) {
                before[b].push(a);
            }
        }
    }
    let mut result = vec![];
    while result.len() < transactions.len() {
        // if nobody is free, everybody waits for somebody else: a circle, and the ? returns None
        let next = (0..before.len()).find(|i| !result.contains(i) && before[*i].iter().all(|a| result.contains(a)))?;
        result.push(next);
    }
    Some(result)
}

/// Prints Some([0, 1]) as [0, 1].
fn show(answer: Option<Vec<usize>>) -> String {
    answer.map_or("None".to_string(), |list| format!("{list:?}"))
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
    match std::panic::catch_unwind(|| format!("{:?}", show(order(&[("xy", "x"), ("xy", "y")])))) {
        Ok(text) => report(r#"show(order(&[("xy", "x"), ("xy", "y")]))"#, &text, r#""None""#),
        Err(_) => report(r#"show(order(&[("xy", "x"), ("xy", "y")]))"#, "a panic", r#""None""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(order(&[("y", "a"), ("z", "y"), ("", "z")])))) {
        Ok(text) => report(r#"show(order(&[("y", "a"), ("z", "y"), ("", "z")]))"#, &text, r#""[0, 1, 2]""#),
        Err(_) => report(r#"show(order(&[("y", "a"), ("z", "y"), ("", "z")]))"#, "a panic", r#""[0, 1, 2]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(order(&[("", "z"), ("z", "y"), ("y", "a")])))) {
        Ok(text) => report(r#"show(order(&[("", "z"), ("z", "y"), ("y", "a")]))"#, &text, r#""[2, 1, 0]""#),
        Err(_) => report(r#"show(order(&[("", "z"), ("z", "y"), ("y", "a")]))"#, "a panic", r#""[2, 1, 0]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(order(&[("a", "a"), ("b", "b")])))) {
        Ok(text) => report(r#"show(order(&[("a", "a"), ("b", "b")]))"#, &text, r#""[0, 1]""#),
        Err(_) => report(r#"show(order(&[("a", "a"), ("b", "b")]))"#, "a panic", r#""[0, 1]""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(order(&[("", "x"), ("", "x")])))) {
        Ok(text) => report(r#"show(order(&[("", "x"), ("", "x")]))"#, &text, r#""None""#),
        Err(_) => report(r#"show(order(&[("", "x"), ("", "x")]))"#, "a panic", r#""None""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(order(&[("b", "a"), ("c", "b"), ("a", "c")])))) {
        Ok(text) => report(r#"show(order(&[("b", "a"), ("c", "b"), ("a", "c")]))"#, &text, r#""None""#),
        Err(_) => report(r#"show(order(&[("b", "a"), ("c", "b"), ("a", "c")]))"#, "a panic", r#""None""#),
    }
}
