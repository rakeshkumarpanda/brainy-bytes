//== starter
// an expense is (payer, cents, people), a payment is (from, to, cents)
fn settle(expenses: &[(&'static str, i32, &[&'static str])]) -> Vec<(&'static str, &'static str, i32)> {
    // your code here
    vec![("", "", 0)]
}
//== solution
use std::collections::BTreeMap;

// an expense is (payer, cents, people), a payment is (from, to, cents)
fn settle(expenses: &[(&'static str, i32, &[&'static str])]) -> Vec<(&'static str, &'static str, i32)> {
    let mut balance: BTreeMap<&str, i32> = BTreeMap::new(); // goes through the names in the order of the alphabet
    for (payer, cents, people) in expenses {
        *balance.entry(payer).or_default() += cents;
        let n = people.len() as i32;
        for (person, i) in people.iter().zip(0..) {
            *balance.entry(person).or_default() -= cents / n + i32::from(i < cents % n);
        }
    }
    let mut plan = vec![];
    // min_by_key takes the first of two equal ones
    while let Some((&poor, &low)) = balance.iter().min_by_key(|(_, cents)| **cents)
        && let Some((&rich, &high)) = balance.iter().min_by_key(|(_, cents)| -**cents)
        && high > 0
    {
        let cents = high.min(-low);
        balance.insert(poor, low + cents);
        balance.insert(rich, high - cents);
        plan.push((poor, rich, cents));
    }
    plan
}
//== tests
settle(&[("Ana", 9000, &["Ana", "Ben", "Cem"])])
settle(&[("Ana", 1000, &["Ana", "Ben", "Cem"]), ("Ben", 100, &["Cem"])])
settle(&[("Ana", 500, &["Ben"]), ("Ben", 500, &["Ana"])])
settle(&[("Ana", 500, &["Ben"]), ("Ben", 500, &["Cem"])])
