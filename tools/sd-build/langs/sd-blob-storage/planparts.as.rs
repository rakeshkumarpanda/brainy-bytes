//== starter
fn plan(size: u32, wanted: u32, done: &[u32]) -> Vec<(u32, u32, u32)> {
    // your code here. One missing part is (number, start, length)
    vec![(0, 0, 0)]
}
//== solution
use std::collections::HashSet;

fn plan(size: u32, wanted: u32, done: &[u32]) -> Vec<(u32, u32, u32)> {
    let part = wanted.max(5).max(size.div_ceil(10_000));
    let have: HashSet<u32> = done.iter().copied().collect();
    let starts = (0..size).step_by(part as usize);
    (1..)
        .zip(starts)
        .filter(|(number, _)| !have.contains(number))
        .map(|(number, start)| (number, start, part.min(size - start)))
        .collect()
}
//== tests
plan(22, 10, &[])
plan(22, 10, &[1, 3])
plan(12, 1, &[])
plan(200000, 5, &(2..=10000).collect::<Vec<_>>())
plan(10, 5, &[1, 2])
