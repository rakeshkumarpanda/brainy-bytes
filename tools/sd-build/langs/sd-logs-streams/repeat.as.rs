//== starter
fn handled(total: usize, every: usize, crashes: &[usize]) -> Vec<u32> {
    // your code here
    vec![0; total]
}
//== solution
fn handled(total: usize, every: usize, crashes: &[usize]) -> Vec<u32> {
    let mut times = vec![0; total];
    let mut saved = 0;
    for &crash in crashes.iter().chain([&usize::MAX]) {
        // the last run never crashes
        let start = saved;
        for place in start..total {
            let done = place - start + 1;
            times[place] += 1;
            if done == crash {
                break; // the work is done, and the place is not saved yet
            }
            if done % every == 0 {
                saved = place + 1;
            }
            if place + 1 == total {
                return times;
            }
        }
    }
    times
}
//== tests
handled(5, 2, &[])
handled(5, 2, &[3])
handled(6, 3, &[2, 2])
handled(6, 1, &[2])
handled(4, 10, &[4, 4])
handled(3, 2, &[9])
