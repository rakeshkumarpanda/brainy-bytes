// 7.1 Observability: seeing inside a running system
// Assignment: A percentile from buckets. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-quantile.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn quantile(q: f64, bounds: &[f64], counts: &[f64]) -> Option<f64> {
    let rank = q * counts.last()?;
    let (mut low, mut below) = (0.0, 0.0);
    for (bound, n) in bounds.iter().zip(counts) {
        if *n >= rank && *n > 0.0 {
            let value = low + (bound - low) * (rank - below) / (n - below);
            return Some((value * 10.0).round() / 10.0);
        }
        (low, below) = (*bound, *n);
    }
    None
}

/// Writes the result for the tests.
fn show(value: Option<f64>) -> String {
    value.map_or("None".to_string(), |value| value.to_string())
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
    match std::panic::catch_unwind(|| format!("{:?}", show(quantile(0.99, &[25.0, 50.0, 100.0, 500.0, 1000.0], &[1178.0, 1180.0, 1180.0, 1180.0, 1200.0])))) {
        Ok(text) => report(r#"show(quantile(0.99, &[25.0, 50.0, 100.0, 500.0, 1000.0], &[1178.0, 1180.0, 1180.0, 1180.0, 1200.0]))"#, &text, r#""700""#),
        Err(_) => report(r#"show(quantile(0.99, &[25.0, 50.0, 100.0, 500.0, 1000.0], &[1178.0, 1180.0, 1180.0, 1180.0, 1200.0]))"#, "a panic", r#""700""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(quantile(0.5, &[100.0, 200.0], &[50.0, 100.0])))) {
        Ok(text) => report(r#"show(quantile(0.5, &[100.0, 200.0], &[50.0, 100.0]))"#, &text, r#""100""#),
        Err(_) => report(r#"show(quantile(0.5, &[100.0, 200.0], &[50.0, 100.0]))"#, "a panic", r#""100""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(quantile(0.75, &[100.0, 200.0], &[50.0, 100.0])))) {
        Ok(text) => report(r#"show(quantile(0.75, &[100.0, 200.0], &[50.0, 100.0]))"#, &text, r#""150""#),
        Err(_) => report(r#"show(quantile(0.75, &[100.0, 200.0], &[50.0, 100.0]))"#, "a panic", r#""150""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(quantile(0.5, &[100.0], &[0.0])))) {
        Ok(text) => report(r#"show(quantile(0.5, &[100.0], &[0.0]))"#, &text, r#""None""#),
        Err(_) => report(r#"show(quantile(0.5, &[100.0], &[0.0]))"#, "a panic", r#""None""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(quantile(0.1, &[10.0, 20.0], &[100.0, 100.0])))) {
        Ok(text) => report(r#"show(quantile(0.1, &[10.0, 20.0], &[100.0, 100.0]))"#, &text, r#""1""#),
        Err(_) => report(r#"show(quantile(0.1, &[10.0, 20.0], &[100.0, 100.0]))"#, "a panic", r#""1""#),
    }
}
