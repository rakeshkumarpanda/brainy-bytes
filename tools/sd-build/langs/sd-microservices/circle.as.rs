//== starter
/// uses is a list of pairs: the name of a module and the modules that it uses.
fn circle(uses: &[(&str, &[&str])]) -> Vec<String> {
    // A HashMap or a small search helps you to find the uses of a name.
    vec!["your code here".to_string()]
}
//== solution
use std::collections::{HashMap, HashSet};

fn circle(uses: &[(&str, &[&str])]) -> Vec<String> {
    let uses: HashMap<&str, &[&str]> = uses.iter().copied().collect();
    let reach = |start: &str| {
        let mut seen = HashSet::new();
        let mut todo = uses.get(start).map_or(vec![], |names| names.to_vec());
        while let Some(m) = todo.pop() {
            if seen.insert(m) {
                todo.extend(uses.get(m).copied().unwrap_or_default());
            }
        }
        seen
    };
    let mut found: Vec<String> = uses.keys().filter(|m| reach(m).contains(*m)).map(|m| m.to_string()).collect();
    found.sort();
    found
}
//== tests
circle(&[("orders", &["catalogue"]), ("payment", &["orders"]), ("catalogue", &[])])
circle(&[("orders", &["payment"]), ("payment", &["orders"]), ("reports", &["orders"])])
circle(&[("a", &["b"]), ("b", &["c"]), ("c", &["a"]), ("d", &["d"])])
circle(&[("a", &["x"])])
