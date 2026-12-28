// 3.6 Partitioning and sharding
// Assignment: Move as few boxes as possible. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-moveplan.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::cmp::Reverse;
use std::collections::{HashMap, VecDeque};

type Machine = (&'static str, Vec<u32>); // the name and its boxes. The table is a slice, because its order counts.
type Move = (u32, &'static str, &'static str); // box, from, to

fn plan(table: &[Machine], machines: &[&'static str]) -> Vec<Move> {
    let have: HashMap<&str, usize> = table.iter().map(|(name, boxes)| (*name, boxes.len())).collect();
    let has = |name: &str| have.get(name).copied().unwrap_or(0);
    let total: usize = have.values().sum();
    let (base, extra) = (total / machines.len(), total % machines.len());

    let mut by_load = machines.to_vec();
    by_load.sort_by_key(|name| Reverse(has(name))); // this sort keeps the order of equal ones
    let target: HashMap<&str, usize> =
        by_load.into_iter().enumerate().map(|(i, name)| (name, if i < extra { base + 1 } else { base })).collect();

    let mut spare = VecDeque::new();
    for (name, boxes) in table {
        let keep = target.get(name).copied().unwrap_or(0);
        spare.extend(boxes.iter().skip(keep).rev().map(|number| (*number, *name)));
    }
    let mut moves = vec![];
    for &to in machines {
        for _ in has(to)..target[to] {
            if let Some((number, from)) = spare.pop_front() {
                moves.push((number, from, to));
            }
        }
    }
    moves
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
    match std::panic::catch_unwind(|| format!("{:?}", plan(&[("a", vec![0, 1, 2]), ("b", vec![3, 4, 5])], &["a", "b", "c"]))) {
        Ok(text) => report(r#"plan(&[("a", vec![0, 1, 2]), ("b", vec![3, 4, 5])], &["a", "b", "c"])"#, &text, r#"[(2, "a", "c"), (5, "b", "c")]"#),
        Err(_) => report(r#"plan(&[("a", vec![0, 1, 2]), ("b", vec![3, 4, 5])], &["a", "b", "c"])"#, "a panic", r#"[(2, "a", "c"), (5, "b", "c")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&[("a", vec![0, 1]), ("b", vec![2, 3])], &["a", "b"]))) {
        Ok(text) => report(r#"plan(&[("a", vec![0, 1]), ("b", vec![2, 3])], &["a", "b"])"#, &text, r#"[]"#),
        Err(_) => report(r#"plan(&[("a", vec![0, 1]), ("b", vec![2, 3])], &["a", "b"])"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&[("a", vec![0, 1]), ("b", vec![2, 3]), ("c", vec![4, 5])], &["a", "b"]))) {
        Ok(text) => report(r#"plan(&[("a", vec![0, 1]), ("b", vec![2, 3]), ("c", vec![4, 5])], &["a", "b"])"#, &text, r#"[(5, "c", "a"), (4, "c", "b")]"#),
        Err(_) => report(r#"plan(&[("a", vec![0, 1]), ("b", vec![2, 3]), ("c", vec![4, 5])], &["a", "b"])"#, "a panic", r#"[(5, "c", "a"), (4, "c", "b")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&[("a", vec![0, 1, 2, 3, 4]), ("b", vec![])], &["a", "b"]))) {
        Ok(text) => report(r#"plan(&[("a", vec![0, 1, 2, 3, 4]), ("b", vec![])], &["a", "b"])"#, &text, r#"[(4, "a", "b"), (3, "a", "b")]"#),
        Err(_) => report(r#"plan(&[("a", vec![0, 1, 2, 3, 4]), ("b", vec![])], &["a", "b"])"#, "a panic", r#"[(4, "a", "b"), (3, "a", "b")]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&["a", "b", "c", "d", "e", "f", "g", "h"].iter().zip(0..).map(|(name, i)| (*name, (i * 15..i * 15 + 15).collect())).collect::<Vec<Machine>>(), &["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l"]).len())) {
        Ok(text) => report(r#"plan(&["a", "b", "c", "d", "e", "f", "g", "h"].iter().zip(0..).map(|(name, i)| (*name, (i * 15..i * 15 + 15).collect())).collect::<Vec<Machine>>(), &["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l"]).len()"#, &text, r#"40"#),
        Err(_) => report(r#"plan(&["a", "b", "c", "d", "e", "f", "g", "h"].iter().zip(0..).map(|(name, i)| (*name, (i * 15..i * 15 + 15).collect())).collect::<Vec<Machine>>(), &["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l"]).len()"#, "a panic", r#"40"#),
    }
}
