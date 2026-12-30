// 3.1 Database basics for design
// Assignment: Transfers that happen completely or not at all. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-batchtransfer.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Accounts = BTreeMap<&'static str, i64>;
type Transfer = (&'static str, &'static str, i64); // source, target, amount

/// Carries out all transfers on the draft. None means that one of them was not allowed.
fn apply(draft: &mut Accounts, transfers: &[Transfer]) -> Option<()> {
    for (source, target, amount) in transfers {
        let from = draft.get_mut(source).filter(|balance| **balance >= *amount)?;
        *from -= amount;
        *draft.get_mut(target)? += amount;
    }
    Some(())
}

fn run_batch(accounts: Accounts, transactions: &[Vec<Transfer>]) -> (Accounts, Vec<bool>) {
    let mut state = accounts;
    let mut done = vec![];
    for transfers in transactions {
        let mut draft = state.clone();
        let ok = apply(&mut draft, transfers).is_some();
        if ok {
            state = draft;
        }
        done.push(ok);
    }
    (state, done)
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
    match std::panic::catch_unwind(|| format!("{:?}", run_batch(BTreeMap::from([("a", 100), ("b", 0)]), &[vec![("a", "b", 60)], vec![("a", "b", 60)]]))) {
        Ok(text) => report(r#"run_batch(BTreeMap::from([("a", 100), ("b", 0)]), &[vec![("a", "b", 60)], vec![("a", "b", 60)]])"#, &text, r#"({"a": 40, "b": 60}, [true, false])"#),
        Err(_) => report(r#"run_batch(BTreeMap::from([("a", 100), ("b", 0)]), &[vec![("a", "b", 60)], vec![("a", "b", 60)]])"#, "a panic", r#"({"a": 40, "b": 60}, [true, false])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", run_batch(BTreeMap::from([("a", 100), ("b", 0), ("c", 0)]), &[vec![("a", "b", 50), ("b", "c", 70)], vec![("a", "c", 10)]]))) {
        Ok(text) => report(r#"run_batch(BTreeMap::from([("a", 100), ("b", 0), ("c", 0)]), &[vec![("a", "b", 50), ("b", "c", 70)], vec![("a", "c", 10)]])"#, &text, r#"({"a": 90, "b": 0, "c": 10}, [false, true])"#),
        Err(_) => report(r#"run_batch(BTreeMap::from([("a", 100), ("b", 0), ("c", 0)]), &[vec![("a", "b", 50), ("b", "c", 70)], vec![("a", "c", 10)]])"#, "a panic", r#"({"a": 90, "b": 0, "c": 10}, [false, true])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", run_batch(BTreeMap::from([("a", 5)]), &[vec![("a", "x", 1)]]))) {
        Ok(text) => report(r#"run_batch(BTreeMap::from([("a", 5)]), &[vec![("a", "x", 1)]])"#, &text, r#"({"a": 5}, [false])"#),
        Err(_) => report(r#"run_batch(BTreeMap::from([("a", 5)]), &[vec![("a", "x", 1)]])"#, "a panic", r#"({"a": 5}, [false])"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", run_batch(BTreeMap::from([("a", 5)]), &[]))) {
        Ok(text) => report(r#"run_batch(BTreeMap::from([("a", 5)]), &[])"#, &text, r#"({"a": 5}, [])"#),
        Err(_) => report(r#"run_batch(BTreeMap::from([("a", 5)]), &[])"#, "a panic", r#"({"a": 5}, [])"#),
    }
}
