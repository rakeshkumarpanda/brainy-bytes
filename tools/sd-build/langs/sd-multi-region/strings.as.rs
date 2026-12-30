//== starter
use std::collections::{HashMap, HashSet};

fn broken_steps(
    steps: &[&'static str],
    needs: &HashMap<&str, Vec<&str>>,
    dead: &HashSet<&str>,
) -> Vec<&'static str> {
    // your code here
    vec!["?"]
}
//== solution
use std::collections::{HashMap, HashSet};

fn broken_steps(
    steps: &[&'static str],
    needs: &HashMap<&str, Vec<&str>>,
    dead: &HashSet<&str>,
) -> Vec<&'static str> {
    let hit = |name: &str| {
        let (mut seen, mut todo) = (HashSet::new(), vec![name]);
        while let Some(x) = todo.pop() {
            if dead.contains(x) {
                return true;
            }
            if seen.insert(x) {
                todo.extend(needs.get(x).into_iter().flatten()); // insert says true only the first time
            }
        }
        false
    };
    steps.iter().copied().filter(|step| hit(step)).collect()
}
//== tests
broken_steps(&["login", "promote", "dns"], &HashMap::from([("login", vec!["idp"]), ("idp", vec!["db-a"]), ("dns", vec!["control"])]), &HashSet::from(["db-a"]))
broken_steps(&["login", "promote", "dns"], &HashMap::from([("login", vec!["idp"]), ("idp", vec!["db-a"]), ("dns", vec!["control"])]), &HashSet::from(["db-a", "control"]))
broken_steps(&["a"], &HashMap::from([("a", vec!["b"]), ("b", vec!["a"])]), &HashSet::from(["c"]))
broken_steps(&["a", "b"], &HashMap::new(), &HashSet::from(["b"]))
