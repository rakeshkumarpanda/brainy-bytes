// 3.2 Choosing a data model
// Assignment: The newest messages across buckets. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-newest.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

/// The key of a partition is the channel with the number of the bucket.
type Partitions = HashMap<(&'static str, u32), Vec<u32>>;

fn newest(partitions: &Partitions, channel: &'static str, bucket: u32, n: usize) -> (Vec<u32>, usize) {
    let (mut found, mut asked) = (vec![], 0);
    for b in (0..=bucket).rev() {
        if found.len() == n {
            break;
        }
        asked += 1;
        if let Some(rows) = partitions.get(&(channel, b)) {
            found.extend(rows.iter().rev().take(n - found.len()));
        }
    }
    (found, asked)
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
    match std::panic::catch_unwind(|| format!("{:?}", newest(&HashMap::from([(("a", 2), vec![21, 22]), (("a", 1), vec![11, 12, 13])]), "a", 2, 3))) {
        Ok(text) => report(r#"newest(&HashMap::from([(("a", 2), vec![21, 22]), (("a", 1), vec![11, 12, 13])]), "a", 2, 3)"#, &text, r#"([22, 21, 13], 2)"#),
        Err(_) => report(r#"newest(&HashMap::from([(("a", 2), vec![21, 22]), (("a", 1), vec![11, 12, 13])]), "a", 2, 3)"#, "a panic", r#"([22, 21, 13], 2)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", newest(&HashMap::from([(("a", 2), vec![21, 22, 23])]), "a", 2, 2))) {
        Ok(text) => report(r#"newest(&HashMap::from([(("a", 2), vec![21, 22, 23])]), "a", 2, 2)"#, &text, r#"([23, 22], 1)"#),
        Err(_) => report(r#"newest(&HashMap::from([(("a", 2), vec![21, 22, 23])]), "a", 2, 2)"#, "a panic", r#"([23, 22], 1)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", newest(&HashMap::from([(("a", 0), vec![1])]), "a", 3, 5))) {
        Ok(text) => report(r#"newest(&HashMap::from([(("a", 0), vec![1])]), "a", 3, 5)"#, &text, r#"([1], 4)"#),
        Err(_) => report(r#"newest(&HashMap::from([(("a", 0), vec![1])]), "a", 3, 5)"#, "a panic", r#"([1], 4)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", newest(&HashMap::from([(("b", 1), vec![5])]), "a", 1, 1))) {
        Ok(text) => report(r#"newest(&HashMap::from([(("b", 1), vec![5])]), "a", 1, 1)"#, &text, r#"([], 2)"#),
        Err(_) => report(r#"newest(&HashMap::from([(("b", 1), vec![5])]), "a", 1, 1)"#, "a panic", r#"([], 2)"#),
    }
}
