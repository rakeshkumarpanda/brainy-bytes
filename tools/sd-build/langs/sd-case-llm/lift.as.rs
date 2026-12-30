//== starter
// a request is (prompt, answer) in blocks
fn serve(requests: &[(usize, usize)], blocks: usize) -> Vec<usize> {
    // your code here
    vec![0]
}
//== solution
// a request is (prompt, answer) in blocks
fn serve(requests: &[(usize, usize)], blocks: usize) -> Vec<usize> {
    let mut ready = vec![0; requests.len()];
    let mut running: Vec<(usize, usize)> = vec![]; // (number of the request, blocks it holds)
    let (mut next, mut step) = (0, 0);
    while next < requests.len() || !running.is_empty() {
        step += 1;
        // every running request takes one more block in this step
        let mut taken: usize = running.iter().map(|(_, held)| held + 1).sum();
        while next < requests.len() && taken + requests[next].0 + 1 <= blocks {
            running.push((next, requests[next].0));
            taken += requests[next].0 + 1;
            next += 1;
        }
        running.retain_mut(|(i, held)| {
            *held += 1;
            let (prompt, answer) = requests[*i];
            let complete = *held == prompt + answer;
            if complete {
                ready[*i] = step;
            }
            !complete // a complete answer gives its blocks back
        });
    }
    ready
}
//== tests
serve(&[(2, 1), (2, 2), (2, 1)], 6)
serve(&[(4, 2), (4, 1), (1, 1)], 6)
serve(&[(1, 1), (1, 1), (1, 1)], 100)
serve(&[], 5)
