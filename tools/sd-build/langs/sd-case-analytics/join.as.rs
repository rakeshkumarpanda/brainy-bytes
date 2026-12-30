//== starter
struct Part {
    count: u32,
    sum: u32,
    max: u32,
    boxes: [u32; 5],
}

/// Returns the average, the largest value and the p95.
fn join(parts: &[Part]) -> (f64, u32, u32) {
    // your code here
    (0.0, 0, 0)
}
//== solution
struct Part {
    count: u32,
    sum: u32,
    max: u32,
    boxes: [u32; 5],
}

/// Returns the average, the largest value and the p95.
fn join(parts: &[Part]) -> (f64, u32, u32) {
    let edges = [10, 50, 100, 500, 1000];
    let count: u32 = parts.iter().map(|part| part.count).sum();
    let sum: u32 = parts.iter().map(|part| part.sum).sum();
    let largest = parts.iter().map(|part| part.max).max().unwrap_or(0);
    let in_box = |i: usize| parts.iter().map(|part| part.boxes[i]).sum::<u32>();
    let p95 = (0..5).find(|i| in_box(*i) * 100 >= 95 * count).map_or(0, |i| edges[i]);
    let average = f64::from(sum) / f64::from(count);
    ((average * 10.0).round() / 10.0, largest, p95)
}
//== tests
join(&[Part { count: 900, sum: 36000, max: 90, boxes: [0, 800, 900, 900, 900] }, Part { count: 100, sum: 24000, max: 700, boxes: [0, 0, 0, 90, 100] }])
join(&[Part { count: 10, sum: 50, max: 9, boxes: [10, 10, 10, 10, 10] }])
join(&[Part { count: 0, sum: 0, max: 0, boxes: [0, 0, 0, 0, 0] }, Part { count: 4, sum: 1000, max: 400, boxes: [0, 1, 2, 4, 4] }])
