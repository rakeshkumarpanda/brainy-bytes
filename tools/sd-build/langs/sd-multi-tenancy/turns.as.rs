//== starter
/// The jobs are pairs of a tenant and its waiting jobs, and the weights are pairs of a tenant and a number.
fn serve(jobs: &[(&str, &[i32])], weight: &[(&str, usize)], n: usize) -> Vec<i32> {
    // your code here
    vec![-1]
}
//== solution
use std::collections::{BTreeMap, HashMap};

/// The jobs are pairs of a tenant and its waiting jobs, and the weights are pairs of a tenant and a number.
fn serve(jobs: &[(&str, &[i32])], weight: &[(&str, usize)], n: usize) -> Vec<i32> {
    let mut left: BTreeMap<&str, &[i32]> = jobs.iter().copied().collect(); // in alphabetical order
    let weight: HashMap<&str, usize> = weight.iter().copied().collect();
    let mut out = vec![];
    while out.len() < n && left.values().any(|line| !line.is_empty()) {
        for (tenant, line) in &mut left {
            let turns = weight.get(tenant).copied().unwrap_or(1);
            let (now, later) = line.split_at(turns.min(line.len()).min(n - out.len()));
            out.extend(now);
            *line = later;
        }
    }
    out
}
//== tests
serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10]), ("b", &[20, 21])], &[], 99)
serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10, 11])], &[("w", 3)], 99)
serve(&[("w", &[1, 2, 3, 4, 5]), ("a", &[10, 11])], &[("w", 3)], 4)
serve(&[("a", &[]), ("b", &[7])], &[], 5)
serve(&[], &[], 5)
serve(&[("a", &[1, 2])], &[], 0)
