// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Assignment: Join what many servers report. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-join.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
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

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", join(&[Part { count: 900, sum: 36000, max: 90, boxes: [0, 800, 900, 900, 900] }, Part { count: 100, sum: 24000, max: 700, boxes: [0, 0, 0, 90, 100] }]))) {
        Ok(text) => report(r#"join(&[Part { count: 900, sum: 36000, max: 90, boxes: [0, 800, 900, 900, 900] }, Part { count: 100, sum: 24000, max: 700, boxes: [0, 0, 0, 90, 100] }])"#, &text, r#"(60.0, 700, 500)"#),
        Err(_) => report(r#"join(&[Part { count: 900, sum: 36000, max: 90, boxes: [0, 800, 900, 900, 900] }, Part { count: 100, sum: 24000, max: 700, boxes: [0, 0, 0, 90, 100] }])"#, "a panic", r#"(60.0, 700, 500)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", join(&[Part { count: 10, sum: 50, max: 9, boxes: [10, 10, 10, 10, 10] }]))) {
        Ok(text) => report(r#"join(&[Part { count: 10, sum: 50, max: 9, boxes: [10, 10, 10, 10, 10] }])"#, &text, r#"(5.0, 9, 10)"#),
        Err(_) => report(r#"join(&[Part { count: 10, sum: 50, max: 9, boxes: [10, 10, 10, 10, 10] }])"#, "a panic", r#"(5.0, 9, 10)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", join(&[Part { count: 0, sum: 0, max: 0, boxes: [0, 0, 0, 0, 0] }, Part { count: 4, sum: 1000, max: 400, boxes: [0, 1, 2, 4, 4] }]))) {
        Ok(text) => report(r#"join(&[Part { count: 0, sum: 0, max: 0, boxes: [0, 0, 0, 0, 0] }, Part { count: 4, sum: 1000, max: 400, boxes: [0, 1, 2, 4, 4] }])"#, &text, r#"(250.0, 400, 500)"#),
        Err(_) => report(r#"join(&[Part { count: 0, sum: 0, max: 0, boxes: [0, 0, 0, 0, 0] }, Part { count: 4, sum: 1000, max: 400, boxes: [0, 1, 2, 4, 4] }])"#, "a panic", r#"(250.0, 400, 500)"#),
    }
}
