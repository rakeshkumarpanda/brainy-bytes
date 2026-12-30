// 4.4 Consensus, leases and coordination
// Assignment: Vote and commit, the two rules of Raft. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-commit.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn may_vote(voter: &[u32], candidate: &[u32]) -> bool {
    // a pair is compared by its first value, and by the second one if the first ones are equal
    let key = |log: &[u32]| (log.last().copied().unwrap_or(0), log.len());
    key(candidate) >= key(voter)
}

fn commit(leader: &[u32], stored: &[usize], term: u32) -> usize {
    let need = stored.len() / 2 + 1;
    (1..=leader.len())
        .rev()
        .find(|&position| {
            let copies = stored.iter().filter(|&&s| s >= position).count();
            copies >= need && leader[position - 1] == term
        })
        .unwrap_or(0)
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
    match std::panic::catch_unwind(|| format!("{:?}", may_vote(&[1, 1, 2], &[1, 1, 1, 1]))) {
        Ok(text) => report(r#"may_vote(&[1, 1, 2], &[1, 1, 1, 1])"#, &text, r#"false"#),
        Err(_) => report(r#"may_vote(&[1, 1, 2], &[1, 1, 1, 1])"#, "a panic", r#"false"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", may_vote(&[1, 1, 2], &[1, 1, 2]))) {
        Ok(text) => report(r#"may_vote(&[1, 1, 2], &[1, 1, 2])"#, &text, r#"true"#),
        Err(_) => report(r#"may_vote(&[1, 1, 2], &[1, 1, 2])"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", may_vote(&[], &[]))) {
        Ok(text) => report(r#"may_vote(&[], &[])"#, &text, r#"true"#),
        Err(_) => report(r#"may_vote(&[], &[])"#, "a panic", r#"true"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", commit(&[1, 1, 2, 2], &[4, 3, 3, 1, 1], 2))) {
        Ok(text) => report(r#"commit(&[1, 1, 2, 2], &[4, 3, 3, 1, 1], 2)"#, &text, r#"3"#),
        Err(_) => report(r#"commit(&[1, 1, 2, 2], &[4, 3, 3, 1, 1], 2)"#, "a panic", r#"3"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", commit(&[1, 2], &[2, 2, 2, 1, 1], 3))) {
        Ok(text) => report(r#"commit(&[1, 2], &[2, 2, 2, 1, 1], 3)"#, &text, r#"0"#),
        Err(_) => report(r#"commit(&[1, 2], &[2, 2, 2, 1, 1], 3)"#, "a panic", r#"0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", commit(&[1, 2, 3], &[3, 3, 3, 1, 1], 3))) {
        Ok(text) => report(r#"commit(&[1, 2, 3], &[3, 3, 3, 1, 1], 3)"#, &text, r#"3"#),
        Err(_) => report(r#"commit(&[1, 2, 3], &[3, 3, 3, 1, 1], 3)"#, "a panic", r#"3"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", commit(&[1, 1], &[2, 2, 1, 1], 1))) {
        Ok(text) => report(r#"commit(&[1, 1], &[2, 2, 1, 1], 1)"#, &text, r#"1"#),
        Err(_) => report(r#"commit(&[1, 1], &[2, 2, 1, 1], 1)"#, "a panic", r#"1"#),
    }
}
