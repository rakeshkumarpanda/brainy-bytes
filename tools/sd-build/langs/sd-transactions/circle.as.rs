//== starter
// Every letter of reads and writes is the name of a row.
fn order(transactions: &[(&str, &str)]) -> Option<Vec<usize>> {
    // your code here. None means that there is no order
    Some((0..transactions.len()).collect())
}

/// Prints Some([0, 1]) as [0, 1].
fn show(answer: Option<Vec<usize>>) -> String {
    answer.map_or("None".to_string(), |list| format!("{list:?}"))
}
//== solution
// Every letter of reads and writes is the name of a row.
fn order(transactions: &[(&str, &str)]) -> Option<Vec<usize>> {
    let share = |a: &str, b: &str| a.chars().any(|row| b.contains(row));
    let mut before = vec![vec![]; transactions.len()]; // who must run before each one
    for (a, (reads, mine)) in transactions.iter().enumerate() {
        for (b, (_, writes)) in transactions.iter().enumerate() {
            if a == b {
                continue;
            }
            if share(mine, writes) {
                return None;
            }
            if share(reads, writes) {
                before[b].push(a);
            }
        }
    }
    let mut result = vec![];
    while result.len() < transactions.len() {
        // if nobody is free, everybody waits for somebody else: a circle, and the ? returns None
        let next = (0..before.len()).find(|i| !result.contains(i) && before[*i].iter().all(|a| result.contains(a)))?;
        result.push(next);
    }
    Some(result)
}

/// Prints Some([0, 1]) as [0, 1].
fn show(answer: Option<Vec<usize>>) -> String {
    answer.map_or("None".to_string(), |list| format!("{list:?}"))
}
//== tests
show(order(&[("xy", "x"), ("xy", "y")]))
show(order(&[("y", "a"), ("z", "y"), ("", "z")]))
show(order(&[("", "z"), ("z", "y"), ("y", "a")]))
show(order(&[("a", "a"), ("b", "b")]))
show(order(&[("", "x"), ("", "x")]))
show(order(&[("b", "a"), ("c", "b"), ("a", "c")]))
