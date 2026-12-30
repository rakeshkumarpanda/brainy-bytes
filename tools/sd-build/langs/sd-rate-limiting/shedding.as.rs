//== starter
fn shed(requests: &[(u32, u32)], capacity: u32) -> Vec<usize> {
    // your code here. A request is (class, cost), and sort_by_key keeps the order of equal elements
    vec![99]
}
//== solution
fn shed(requests: &[(u32, u32)], capacity: u32) -> Vec<usize> {
    let mut order: Vec<usize> = (0..requests.len()).collect();
    order.sort_by_key(|&i| requests[i].0);
    let mut left = capacity;
    let mut taken = Vec::new();
    for i in order {
        let cost = requests[i].1;
        if cost <= left {
            left -= cost;
            taken.push(i);
        }
    }
    taken.sort();
    taken
}
//== tests
shed(&[(1, 1), (0, 1), (2, 1), (0, 1)], 3)
shed(&[(2, 5), (1, 5), (0, 5)], 10)
shed(&[(0, 8), (0, 5), (1, 2)], 10)
shed(&[(0, 1)], 0)
shed(&[], 5)
