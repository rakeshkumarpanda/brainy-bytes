//== starter
use std::collections::BTreeMap;

/// old lists the members with their partitions, for example &[("a", &[0, 1])]. The result maps a member to its partitions.
fn rebalance(old: &[(&str, &[usize])], members: &[&'static str], partitions: usize) -> BTreeMap<&'static str, Vec<usize>> {
    // your code here
    members.iter().map(|&m| (m, vec![])).collect()
}
//== solution
use std::collections::BTreeMap;

/// old lists the members with their partitions, for example &[("a", &[0, 1])]. The result maps a member to its partitions.
fn rebalance(old: &[(&str, &[usize])], members: &[&'static str], partitions: usize) -> BTreeMap<&'static str, Vec<usize>> {
    let (base, extra) = (partitions / members.len(), partitions % members.len());
    let count = |i: usize| base + usize::from(i < extra);
    let mut taken = vec![false; partitions];
    let mut plan = BTreeMap::new();
    for (i, &m) in members.iter().enumerate() {
        // first everybody keeps what fits
        let mut mine = old.iter().find(|(name, _)| *name == m).map_or(vec![], |(_, list)| list.to_vec());
        mine.sort();
        mine.truncate(count(i));
        for &p in &mine {
            taken[p] = true;
        }
        plan.insert(m, mine);
    }
    let mut free = (0..partitions).filter(|&p| !taken[p]);
    for (i, m) in members.iter().enumerate() {
        // and then the free ones are dealt out
        if let Some(mine) = plan.get_mut(m) {
            let missing = count(i) - mine.len();
            mine.extend(free.by_ref().take(missing));
            mine.sort();
        }
    }
    plan
}
//== tests
rebalance(&[], &["a"], 4)
rebalance(&[("a", &[0, 1, 2, 3])], &["a", "b"], 4)
rebalance(&[("a", &[0, 1]), ("b", &[2, 3])], &["b"], 4)
rebalance(&[("a", &[0, 1]), ("b", &[2, 3])], &["a", "b", "c"], 4)
rebalance(&[("a", &[0]), ("b", &[1])], &["a", "b", "c"], 2)
rebalance(&[("a", &[0, 3]), ("b", &[1, 4]), ("c", &[2, 5])], &["a", "c"], 6)
