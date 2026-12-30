//== starter
fn pick(a: usize, b: usize, open_now: &[u32], errors: &[u32], penalty: u32) -> usize {
    // your code here
    b
}
//== solution
fn pick(a: usize, b: usize, open_now: &[u32], errors: &[u32], penalty: u32) -> usize {
    let score = |s: usize| open_now[s] + errors[s] * penalty;
    if score(a) <= score(b) { a } else { b }
}
//== tests
pick(0, 1, &[3, 5], &[0, 0], 10)
pick(0, 1, &[0, 5], &[2, 0], 10)
pick(1, 0, &[4, 4], &[0, 0], 10)
pick(2, 0, &[1, 9, 0], &[0, 0, 1], 0)
