//== starter
/// Each piece has a name, its weeks and the pieces that must be finished before.
type Piece = (&'static str, u32, Vec<&'static str>);

/// Returns None if pieces wait for each other in a circle.
fn programme(work: &[Piece]) -> Option<(u32, Vec<&'static str>)> {
    // your code here
    Some((99, vec![]))
}

/// show writes the result as the tests expect it.
fn show(result: Option<(u32, Vec<&'static str>)>) -> String {
    match result {
        Some((end, critical)) => format!("({end}, [{}])", critical.join(", ")),
        None => "(None, [])".to_string(),
    }
}
//== solution
use std::collections::HashMap;

/// Each piece has a name, its weeks and the pieces that must be finished before.
type Piece = (&'static str, u32, Vec<&'static str>);

/// Returns None if pieces wait for each other in a circle.
fn programme(work: &[Piece]) -> Option<(u32, Vec<&'static str>)> {
    let mut end: HashMap<&str, u32> = HashMap::new();
    let mut order: Vec<&Piece> = Vec::new(); // needs always stand before the piece that waits for them
    while order.len() < work.len() {
        let before = order.len();
        for piece in work {
            let (name, weeks, needs) = piece;
            if end.contains_key(name) || !needs.iter().all(|x| end.contains_key(x)) {
                continue;
            }
            let start = needs.iter().map(|x| end[x]).max().unwrap_or(0);
            end.insert(name, start + weeks);
            order.push(piece);
        }
        if order.len() == before {
            return None;
        }
    }
    let last = end.values().copied().max().unwrap_or(0);
    let mut latest: HashMap<&str, u32> = end.keys().map(|name| (*name, last)).collect();
    for (name, weeks, needs) in order.into_iter().rev() {
        let start = latest[name] - weeks;
        for x in needs {
            latest.insert(x, latest[x].min(start));
        }
    }
    let mut critical: Vec<_> = work.iter().map(|(name, _, _)| *name).filter(|name| latest[name] == end[name]).collect();
    critical.sort();
    Some((last, critical))
}

/// show writes the result as the tests expect it.
fn show(result: Option<(u32, Vec<&'static str>)>) -> String {
    match result {
        Some((end, critical)) => format!("({end}, [{}])", critical.join(", ")),
        None => "(None, [])".to_string(),
    }
}
//== tests
show(programme(&[("a", 4, vec![]), ("b", 6, vec!["a"]), ("c", 9, vec!["a"]), ("d", 5, vec!["b"]), ("e", 3, vec!["c", "d"])]))
show(programme(&[("end", 1, vec!["x", "y"]), ("x", 2, vec![]), ("y", 2, vec![])]))
show(programme(&[("a", 1, vec!["b"]), ("b", 1, vec!["a"])]))
show(programme(&[]))
