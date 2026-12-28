// 5.4 Batch and stream processing
// Assignment: A join with two fingers. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-merge.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::cmp::Ordering;

/// A row is a pair of the key and the value.
type Row = (u32, char);

fn merge_join(left: &[Row], right: &[Row]) -> Vec<(u32, char, char)> {
    let (mut result, mut i, mut j) = (vec![], 0, 0);
    while i < left.len() && j < right.len() {
        let key = left[i].0;
        match key.cmp(&right[j].0) {
            Ordering::Less => i += 1,
            Ordering::Greater => j += 1,
            Ordering::Equal => {
                let first = j; // the group of the right side goes from first to j
                while j < right.len() && right[j].0 == key {
                    j += 1;
                }
                while i < left.len() && left[i].0 == key {
                    result.extend(right[first..j].iter().map(|&(_, value)| (key, left[i].1, value)));
                    i += 1;
                }
            }
        }
    }
    result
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
    match std::panic::catch_unwind(|| format!("{:?}", merge_join(&[(1, 'a'), (2, 'b')], &[(1, 'x'), (3, 'z')]))) {
        Ok(text) => report(r#"merge_join(&[(1, 'a'), (2, 'b')], &[(1, 'x'), (3, 'z')])"#, &text, r#"[(1, 'a', 'x')]"#),
        Err(_) => report(r#"merge_join(&[(1, 'a'), (2, 'b')], &[(1, 'x'), (3, 'z')])"#, "a panic", r#"[(1, 'a', 'x')]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", merge_join(&[(1, 'a'), (1, 'b')], &[(1, 'x'), (1, 'y')]))) {
        Ok(text) => report(r#"merge_join(&[(1, 'a'), (1, 'b')], &[(1, 'x'), (1, 'y')])"#, &text, r#"[(1, 'a', 'x'), (1, 'a', 'y'), (1, 'b', 'x'), (1, 'b', 'y')]"#),
        Err(_) => report(r#"merge_join(&[(1, 'a'), (1, 'b')], &[(1, 'x'), (1, 'y')])"#, "a panic", r#"[(1, 'a', 'x'), (1, 'a', 'y'), (1, 'b', 'x'), (1, 'b', 'y')]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", merge_join(&[(2, 'a')], &[(1, 'x'), (2, 'y'), (2, 'z'), (5, 'q')]))) {
        Ok(text) => report(r#"merge_join(&[(2, 'a')], &[(1, 'x'), (2, 'y'), (2, 'z'), (5, 'q')])"#, &text, r#"[(2, 'a', 'y'), (2, 'a', 'z')]"#),
        Err(_) => report(r#"merge_join(&[(2, 'a')], &[(1, 'x'), (2, 'y'), (2, 'z'), (5, 'q')])"#, "a panic", r#"[(2, 'a', 'y'), (2, 'a', 'z')]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", merge_join(&[], &[(1, 'x')]))) {
        Ok(text) => report(r#"merge_join(&[], &[(1, 'x')])"#, &text, r#"[]"#),
        Err(_) => report(r#"merge_join(&[], &[(1, 'x')])"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", merge_join(&[(1, 'a'), (3, 'c'), (3, 'd')], &[(2, 'x'), (3, 'y')]))) {
        Ok(text) => report(r#"merge_join(&[(1, 'a'), (3, 'c'), (3, 'd')], &[(2, 'x'), (3, 'y')])"#, &text, r#"[(3, 'c', 'y'), (3, 'd', 'y')]"#),
        Err(_) => report(r#"merge_join(&[(1, 'a'), (3, 'c'), (3, 'd')], &[(2, 'x'), (3, 'y')])"#, "a panic", r#"[(3, 'c', 'y'), (3, 'd', 'y')]"#),
    }
}
