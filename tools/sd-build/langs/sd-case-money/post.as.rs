//== starter
use std::collections::BTreeMap;

type Amounts = BTreeMap<&'static str, i64>;

/// Writes the two results of post as text, with the accounts always in the same order.
fn show((now, refused): (Amounts, Vec<usize>)) -> String {
    let order = ["bank", "asha", "shop", "fees"];
    let parts: Vec<_> = order.iter().filter_map(|name| now.get(name).map(|balance| format!("{name}: {balance}"))).collect();
    format!("({{{}}}, {refused:?})", parts.join(", "))
}

fn post(accounts: &Amounts, transfers: &[Amounts]) -> (Amounts, Vec<usize>) {
    // your code here
    (accounts.clone(), vec![])
}
//== solution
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
//== tests
show(post(&BTreeMap::from([("bank", 0), ("asha", 0)]), &[BTreeMap::from([("bank", -500), ("asha", 500)])]))
show(post(&BTreeMap::from([("asha", 100), ("shop", 0), ("fees", 0)]), &[BTreeMap::from([("asha", -100), ("shop", 98), ("fees", 2)]), BTreeMap::from([("asha", -1), ("shop", 1)])]))
show(post(&BTreeMap::from([("asha", 100), ("shop", 0)]), &[BTreeMap::from([("asha", -50), ("shop", 49)]), BTreeMap::from([("asha", -60), ("shop", 60)])]))
