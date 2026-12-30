// 8.7 Design payments, a wallet and a stock exchange
// Assignment: A ledger that says no. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-post.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Amounts = BTreeMap<&'static str, i64>;

/// Writes the two results of post as text, with the accounts always in the same order.
fn show((now, refused): (Amounts, Vec<usize>)) -> String {
    let order = ["bank", "asha", "shop", "fees"];
    let parts: Vec<_> = order.iter().filter_map(|name| now.get(name).map(|balance| format!("{name}: {balance}"))).collect();
    format!("({{{}}}, {refused:?})", parts.join(", "))
}

fn post(accounts: &Amounts, transfers: &[Amounts]) -> (Amounts, Vec<usize>) {
    let (mut now, mut refused) = (accounts.clone(), vec![]);
    for (place, lines) in (1..).zip(transfers) {
        let after: Amounts = lines.iter().map(|(name, amount)| (*name, now.get(name).unwrap_or(&0) + amount)).collect();
        if lines.values().sum::<i64>() != 0 || after.iter().any(|(name, balance)| *balance < 0 && *name != "bank") {
            refused.push(place);
        } else {
            now.extend(after);
        }
    }
    (now, refused)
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
    match std::panic::catch_unwind(|| format!("{:?}", show(post(&BTreeMap::from([("bank", 0), ("asha", 0)]), &[BTreeMap::from([("bank", -500), ("asha", 500)])])))) {
        Ok(text) => report(r#"show(post(&BTreeMap::from([("bank", 0), ("asha", 0)]), &[BTreeMap::from([("bank", -500), ("asha", 500)])]))"#, &text, r#""({bank: -500, asha: 500}, [])""#),
        Err(_) => report(r#"show(post(&BTreeMap::from([("bank", 0), ("asha", 0)]), &[BTreeMap::from([("bank", -500), ("asha", 500)])]))"#, "a panic", r#""({bank: -500, asha: 500}, [])""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(post(&BTreeMap::from([("asha", 100), ("shop", 0), ("fees", 0)]), &[BTreeMap::from([("asha", -100), ("shop", 98), ("fees", 2)]), BTreeMap::from([("asha", -1), ("shop", 1)])])))) {
        Ok(text) => report(r#"show(post(&BTreeMap::from([("asha", 100), ("shop", 0), ("fees", 0)]), &[BTreeMap::from([("asha", -100), ("shop", 98), ("fees", 2)]), BTreeMap::from([("asha", -1), ("shop", 1)])]))"#, &text, r#""({asha: 0, shop: 98, fees: 2}, [2])""#),
        Err(_) => report(r#"show(post(&BTreeMap::from([("asha", 100), ("shop", 0), ("fees", 0)]), &[BTreeMap::from([("asha", -100), ("shop", 98), ("fees", 2)]), BTreeMap::from([("asha", -1), ("shop", 1)])]))"#, "a panic", r#""({asha: 0, shop: 98, fees: 2}, [2])""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(post(&BTreeMap::from([("asha", 100), ("shop", 0)]), &[BTreeMap::from([("asha", -50), ("shop", 49)]), BTreeMap::from([("asha", -60), ("shop", 60)])])))) {
        Ok(text) => report(r#"show(post(&BTreeMap::from([("asha", 100), ("shop", 0)]), &[BTreeMap::from([("asha", -50), ("shop", 49)]), BTreeMap::from([("asha", -60), ("shop", 60)])]))"#, &text, r#""({asha: 40, shop: 60}, [1])""#),
        Err(_) => report(r#"show(post(&BTreeMap::from([("asha", 100), ("shop", 0)]), &[BTreeMap::from([("asha", -50), ("shop", 49)]), BTreeMap::from([("asha", -60), ("shop", 60)])]))"#, "a panic", r#""({asha: 40, shop: 60}, [1])""#),
    }
}
