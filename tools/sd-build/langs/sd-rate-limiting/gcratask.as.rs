//== starter
fn gcra(times: &[u64], step: u64, size: u64) -> Vec<u64> {
    // your code here
    vec![1]
}
//== solution
fn gcra(times: &[u64], step: u64, size: u64) -> Vec<u64> {
    let mut due = 0;
    let tolerance = (size - 1) * step;
    let mut waits = Vec::new();
    for &now in times {
        let start = now.max(due);
        let ahead = start - now;
        if ahead <= tolerance {
            due = start + step;
            waits.push(0);
        } else {
            waits.push(ahead - tolerance);
        }
    }
    waits
}
//== tests
gcra(&[0, 0, 0, 0, 0, 1000, 2000], 2000, 4)
gcra(&[0, 100, 200], 200, 1)
gcra(&[0, 0, 0], 200, 2)
gcra(&[], 200, 2)
gcra(&[5000, 5000, 9000], 1000, 1)
