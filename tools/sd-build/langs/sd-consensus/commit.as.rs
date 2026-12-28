//== starter
fn may_vote(voter: &[u32], candidate: &[u32]) -> bool {
    // your code here
    true
}

fn commit(leader: &[u32], stored: &[usize], term: u32) -> usize {
    // your code here
    0
}
//== solution
fn may_vote(voter: &[u32], candidate: &[u32]) -> bool {
    // a pair is compared by its first value, and by the second one if the first ones are equal
    let key = |log: &[u32]| (log.last().copied().unwrap_or(0), log.len());
    key(candidate) >= key(voter)
}

fn commit(leader: &[u32], stored: &[usize], term: u32) -> usize {
    let need = stored.len() / 2 + 1;
    (1..=leader.len())
        .rev()
        .find(|&position| {
            let copies = stored.iter().filter(|&&s| s >= position).count();
            copies >= need && leader[position - 1] == term
        })
        .unwrap_or(0)
}
//== tests
may_vote(&[1, 1, 2], &[1, 1, 1, 1])
may_vote(&[1, 1, 2], &[1, 1, 2])
may_vote(&[], &[])
commit(&[1, 1, 2, 2], &[4, 3, 3, 1, 1], 2)
commit(&[1, 2], &[2, 2, 2, 1, 1], 3)
commit(&[1, 2, 3], &[3, 3, 3, 1, 1], 3)
commit(&[1, 1], &[2, 2, 1, 1], 1)
