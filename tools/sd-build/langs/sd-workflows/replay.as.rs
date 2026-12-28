//== starter
use std::collections::BTreeMap;

/// The journal goes from the number of a step to its name.
type Journal = BTreeMap<usize, &'static str>;

fn run(program: &[&'static str], mut journal: Journal, crash: Option<usize>) -> (Vec<&'static str>, Journal, &'static str) {
    // your code here
    (vec![], journal, "done")
}
//== solution
use std::collections::BTreeMap;

/// The journal goes from the number of a step to its name.
type Journal = BTreeMap<usize, &'static str>;

fn run(program: &[&'static str], mut journal: Journal, crash: Option<usize>) -> (Vec<&'static str>, Journal, &'static str) {
    let mut calls = vec![];
    for (nr, &name) in (1..).zip(program) {
        match journal.get(&nr) {
            Some(&old) if old == name => continue,
            Some(_) => return (calls, journal, "mismatch"),
            None => calls.push(name),
        }
        if crash == Some(nr) {
            return (calls, journal, "dead");
        }
        journal.insert(nr, name);
    }
    (calls, journal, "done")
}
//== tests
run(&["a", "b"], Journal::new(), None)
run(&["a", "b", "c"], Journal::new(), Some(2))
run(&["a", "b", "c"], Journal::from([(1, "a")]), None)
run(&["x", "a", "b"], Journal::from([(1, "a")]), None)
run(&["a", "b"], Journal::from([(1, "a"), (2, "b")]), Some(1))
