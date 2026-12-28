//== starter
use std::collections::BTreeMap;

type Accounts = BTreeMap<&'static str, i64>;
type Transfer = (&'static str, &'static str, i64); // source, target, amount

fn run_batch(accounts: Accounts, transactions: &[Vec<Transfer>]) -> (Accounts, Vec<bool>) {
    // your code here
    (accounts, vec![])
}
//== solution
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
//== tests
run_batch(BTreeMap::from([("a", 100), ("b", 0)]), &[vec![("a", "b", 60)], vec![("a", "b", 60)]])
run_batch(BTreeMap::from([("a", 100), ("b", 0), ("c", 0)]), &[vec![("a", "b", 50), ("b", "c", 70)], vec![("a", "c", 10)]])
run_batch(BTreeMap::from([("a", 5)]), &[vec![("a", "x", 1)]])
run_batch(BTreeMap::from([("a", 5)]), &[])
