//== starter
use std::collections::HashMap;

type Rights = HashMap<&'static str, Vec<&'static str>>;

fn reach(rights: &Rights, start: &str) -> Vec<&'static str> {
    // your code here
    vec!["?"]
}
//== solution
use std::collections::{BTreeSet, HashMap};

type Rights = HashMap<&'static str, Vec<&'static str>>;

fn reach(rights: &Rights, start: &str) -> Vec<&'static str> {
    let mut seen = BTreeSet::new(); // a BTreeSet is always sorted
    let mut todo = vec![start];
    while let Some(part) = todo.pop() {
        for &next in rights.get(part).into_iter().flatten() {
            if next != start && seen.insert(next) {
                todo.push(next);
            }
        }
    }
    seen.into_iter().collect()
}
//== tests
reach(&HashMap::from([("web", vec!["orders"]), ("orders", vec!["db", "queue"]), ("queue", vec![]), ("db", vec![]), ("salaries", vec!["db"])]), "web")
reach(&HashMap::from([("web", vec![]), ("orders", vec!["db"]), ("db", vec![])]), "web")
reach(&HashMap::from([("a", vec!["b"]), ("b", vec!["c"]), ("c", vec!["a"])]), "a")
reach(&HashMap::from([("build", vec!["registry", "secrets"]), ("secrets", vec!["db", "payments"])]), "build")
