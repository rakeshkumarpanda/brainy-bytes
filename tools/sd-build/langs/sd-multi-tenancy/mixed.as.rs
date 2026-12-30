//== starter
/// An entry of the log is (tenant, action, key).
fn mixed(log: &[(&str, &str, &'static str)]) -> Vec<&'static str> {
    // your code here
    vec!["?"]
}
//== solution
use std::collections::{BTreeSet, HashMap};

/// An entry of the log is (tenant, action, key).
fn mixed(log: &[(&str, &str, &'static str)]) -> Vec<&'static str> {
    let mut last = HashMap::new();
    let mut bad = BTreeSet::new(); // sorted, and each key once
    for &(tenant, action, key) in log {
        if action == "set" {
            last.insert(key, tenant);
        } else if last.get(key).is_some_and(|owner| *owner != tenant) {
            bad.insert(key);
        }
    }
    bad.into_iter().collect()
}
//== tests
mixed(&[("north", "set", "total"), ("south", "get", "total")])
mixed(&[("north", "set", "n:total"), ("south", "set", "s:total"), ("north", "get", "n:total"), ("south", "get", "s:total")])
mixed(&[("north", "set", "a"), ("south", "set", "a"), ("south", "get", "a")])
mixed(&[("north", "set", "b"), ("south", "set", "b"), ("north", "get", "b"), ("south", "get", "c"), ("x", "set", "a"), ("y", "get", "a"), ("y", "get", "a")])
mixed(&[])
