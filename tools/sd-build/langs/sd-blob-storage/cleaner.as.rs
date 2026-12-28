//== starter
use std::collections::BTreeMap;

// A BTreeMap keeps its keys sorted. A row is (state, time). Return (remove, report).
fn audit(rows: &BTreeMap<&str, (&str, i32)>, objects: &BTreeMap<&str, i32>, now: i32) -> (Vec<String>, Vec<String>) {
    // your code here
    (vec!["?".to_string()], vec!["?".to_string()])
}
//== solution
use std::collections::BTreeMap;

// A BTreeMap keeps its keys sorted. A row is (state, time). Return (remove, report).
fn audit(rows: &BTreeMap<&str, (&str, i32)>, objects: &BTreeMap<&str, i32>, now: i32) -> (Vec<String>, Vec<String>) {
    let mut remove = Vec::new();
    for (&key, &written) in objects {
        let useless = match rows.get(key) {
            Some((state, _)) => *state == "deleted",
            None => now - written > 24,
        };
        if useless {
            remove.push(key.to_string());
        }
    }
    let mut report = Vec::new();
    for (&key, &(state, _)) in rows {
        if state == "ready" && !objects.contains_key(key) {
            report.push(key.to_string());
        }
    }
    (remove, report)
}
//== tests
audit(&BTreeMap::from([("a", ("ready", 0)), ("b", ("ready", 0))]), &BTreeMap::from([("a", 1)]), 50)
audit(&BTreeMap::new(), &BTreeMap::from([("x", 10), ("y", 40)]), 50)
audit(&BTreeMap::from([("d", ("deleted", 45))]), &BTreeMap::from([("d", 1)]), 50)
audit(&BTreeMap::from([("w", ("waiting", 49))]), &BTreeMap::new(), 50)
