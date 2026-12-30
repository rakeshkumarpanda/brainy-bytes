// 6.5 Multi-tenancy: many customers on one system
// Assignment: Fair turns with weights. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-turns.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::{BTreeMap, HashMap};

/// The jobs are pairs of a tenant and its waiting jobs, and the weights are pairs of a tenant and a number.
fn serve(jobs: &[(&str, &[i32])], weight: &[(&str, usize)], n: usize) -> Vec<i32> {
    let mut left: BTreeMap<&str, &[i32]> = jobs.iter().copied().collect(); // in alphabetical order
    let weight: HashMap<&str, usize> = weight.iter().copied().collect();
    let mut out = vec![];
    while out.len() < n && left.values().any(|line| !line.is_empty()) {
        for (tenant, line) in &mut left {
            let turns = weight.get(tenant).copied().unwrap_or(1);
            let (now, later) = line.split_at(turns.min(line.len()).min(n - out.len()));
            out.extend(now);
            *line = later;
        }
    }
    out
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
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10]), ("b", &[20, 21])], &[], 99))) {
        Ok(text) => report(r#"serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10]), ("b", &[20, 21])], &[], 99)"#, &text, r#"[10, 20, 1, 21, 2, 3, 4, 5]"#),
        Err(_) => report(r#"serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10]), ("b", &[20, 21])], &[], 99)"#, "a panic", r#"[10, 20, 1, 21, 2, 3, 4, 5]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10, 11])], &[("w", 3)], 99))) {
        Ok(text) => report(r#"serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10, 11])], &[("w", 3)], 99)"#, &text, r#"[10, 1, 2, 3, 11, 4, 5]"#),
        Err(_) => report(r#"serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10, 11])], &[("w", 3)], 99)"#, "a panic", r#"[10, 1, 2, 3, 11, 4, 5]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10, 11])], &[("w", 3)], 4))) {
        Ok(text) => report(r#"serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10, 11])], &[("w", 3)], 4)"#, &text, r#"[10, 1, 2, 3]"#),
        Err(_) => report(r#"serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10, 11])], &[("w", 3)], 4)"#, "a panic", r#"[10, 1, 2, 3]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[("a", &[]), ("b", &[7])], &[], 5))) {
        Ok(text) => report(r#"serve(&[("a", &[]), ("b", &[7])], &[], 5)"#, &text, r#"[7]"#),
        Err(_) => report(r#"serve(&[("a", &[]), ("b", &[7])], &[], 5)"#, "a panic", r#"[7]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[], &[], 5))) {
        Ok(text) => report(r#"serve(&[], &[], 5)"#, &text, r#"[]"#),
        Err(_) => report(r#"serve(&[], &[], 5)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", serve(&[("a", &[1, 2])], &[], 0))) {
        Ok(text) => report(r#"serve(&[("a", &[1, 2])], &[], 0)"#, &text, r#"[]"#),
        Err(_) => report(r#"serve(&[("a", &[1, 2])], &[], 0)"#, "a panic", r#"[]"#),
    }
}
