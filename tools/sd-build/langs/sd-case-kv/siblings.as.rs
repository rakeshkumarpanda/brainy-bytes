//== starter
/// versions: the names behind a version, its value
fn survivors(versions: &[(&[&str], &'static str)]) -> Vec<&'static str> {
    // your code here. A BTreeSet has the method is_subset
    vec!["?"]
}
//== solution
use std::collections::BTreeSet;

/// versions: the names behind a version, its value
fn survivors(versions: &[(&[&str], &'static str)]) -> Vec<&'static str> {
    // sets instead of lists, and the outer set throws away a version that came twice
    let sets: BTreeSet<(BTreeSet<&str>, &'static str)> =
        versions.iter().map(|(seen, value)| (seen.iter().copied().collect(), *value)).collect();
    let is_old = |seen: &BTreeSet<&str>| sets.iter().any(|(other, _)| seen.is_subset(other) && seen != other);
    let mut values: Vec<_> = sets.iter().filter(|(seen, _)| !is_old(seen)).map(|(_, value)| *value).collect();
    values.sort();
    values
}
//== tests
survivors(&[(&["C1"], "tea"), (&["C1", "C2"], "tea milk"), (&["C1", "C3"], "tea salt")])
survivors(&[(&["C1", "C2"], "tea milk"), (&["C1", "C2", "C3", "C4"], "all"), (&["C3", "C1"], "tea salt")])
survivors(&[(&["A1"], "x"), (&["A1"], "x")])
survivors(&[(&["A1"], "x"), (&["B1"], "a")])
survivors(&[])
