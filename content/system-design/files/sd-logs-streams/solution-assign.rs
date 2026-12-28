// 5.1 Logs, Kafka and brokers
// Assignment: Deal out the partitions, and move as few as possible. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-assign.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

/// old lists the members with their partitions, for example &[("a", &[0, 1])]. The result maps a member to its partitions.
fn rebalance(old: &[(&str, &[usize])], members: &[&'static str], partitions: usize) -> BTreeMap<&'static str, Vec<usize>> {
    let (base, extra) = (partitions / members.len(), partitions % members.len());
    let count = |i: usize| base + usize::from(i < extra);
    let mut taken = vec![false; partitions];
    let mut plan = BTreeMap::new();
    for (i, &m) in members.iter().enumerate() {
        // first everybody keeps what fits
        let mut mine = old.iter().find(|(name, _)| *name == m).map_or(vec![], |(_, list)| list.to_vec());
        mine.sort();
        mine.truncate(count(i));
        for &p in &mine {
            taken[p] = true;
        }
        plan.insert(m, mine);
    }
    let mut free = (0..partitions).filter(|&p| !taken[p]);
    for (i, m) in members.iter().enumerate() {
        // and then the free ones are dealt out
        if let Some(mine) = plan.get_mut(m) {
            let missing = count(i) - mine.len();
            mine.extend(free.by_ref().take(missing));
            mine.sort();
        }
    }
    plan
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
    match std::panic::catch_unwind(|| format!("{:?}", rebalance(&[], &["a"], 4))) {
        Ok(text) => report(r#"rebalance(&[], &["a"], 4)"#, &text, r#"{"a": [0, 1, 2, 3]}"#),
        Err(_) => report(r#"rebalance(&[], &["a"], 4)"#, "a panic", r#"{"a": [0, 1, 2, 3]}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rebalance(&[("a", &[0, 1, 2, 3])], &["a", "b"], 4))) {
        Ok(text) => report(r#"rebalance(&[("a", &[0, 1, 2, 3])], &["a", "b"], 4)"#, &text, r#"{"a": [0, 1], "b": [2, 3]}"#),
        Err(_) => report(r#"rebalance(&[("a", &[0, 1, 2, 3])], &["a", "b"], 4)"#, "a panic", r#"{"a": [0, 1], "b": [2, 3]}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rebalance(&[("a", &[0, 1]), ("b", &[2, 3])], &["b"], 4))) {
        Ok(text) => report(r#"rebalance(&[("a", &[0, 1]), ("b", &[2, 3])], &["b"], 4)"#, &text, r#"{"b": [0, 1, 2, 3]}"#),
        Err(_) => report(r#"rebalance(&[("a", &[0, 1]), ("b", &[2, 3])], &["b"], 4)"#, "a panic", r#"{"b": [0, 1, 2, 3]}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rebalance(&[("a", &[0, 1]), ("b", &[2, 3])], &["a", "b", "c"], 4))) {
        Ok(text) => report(r#"rebalance(&[("a", &[0, 1]), ("b", &[2, 3])], &["a", "b", "c"], 4)"#, &text, r#"{"a": [0, 1], "b": [2], "c": [3]}"#),
        Err(_) => report(r#"rebalance(&[("a", &[0, 1]), ("b", &[2, 3])], &["a", "b", "c"], 4)"#, "a panic", r#"{"a": [0, 1], "b": [2], "c": [3]}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rebalance(&[("a", &[0]), ("b", &[1])], &["a", "b", "c"], 2))) {
        Ok(text) => report(r#"rebalance(&[("a", &[0]), ("b", &[1])], &["a", "b", "c"], 2)"#, &text, r#"{"a": [0], "b": [1], "c": []}"#),
        Err(_) => report(r#"rebalance(&[("a", &[0]), ("b", &[1])], &["a", "b", "c"], 2)"#, "a panic", r#"{"a": [0], "b": [1], "c": []}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", rebalance(&[("a", &[0, 3]), ("b", &[1, 4]), ("c", &[2, 5])], &["a", "c"], 6))) {
        Ok(text) => report(r#"rebalance(&[("a", &[0, 3]), ("b", &[1, 4]), ("c", &[2, 5])], &["a", "c"], 6)"#, &text, r#"{"a": [0, 1, 3], "c": [2, 4, 5]}"#),
        Err(_) => report(r#"rebalance(&[("a", &[0, 3]), ("b", &[1, 4]), ("c", &[2, 5])], &["a", "c"], 6)"#, "a panic", r#"{"a": [0, 1, 3], "c": [2, 4, 5]}"#),
    }
}
