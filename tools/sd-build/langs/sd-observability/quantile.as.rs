//== starter
fn quantile(q: f64, bounds: &[f64], counts: &[f64]) -> Option<f64> {
    // (x * 10.0).round() / 10.0 rounds to one decimal.
    None
}

/// Writes the result for the tests.
fn show(value: Option<f64>) -> String {
    value.map_or("None".to_string(), |value| value.to_string())
}
//== solution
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
//== tests
show(quantile(0.99, &[25.0, 50.0, 100.0, 500.0, 1000.0], &[1178.0, 1180.0, 1180.0, 1180.0, 1200.0]))
show(quantile(0.5, &[100.0, 200.0], &[50.0, 100.0]))
show(quantile(0.75, &[100.0, 200.0], &[50.0, 100.0]))
show(quantile(0.5, &[100.0], &[0.0]))
show(quantile(0.1, &[10.0, 20.0], &[100.0, 100.0]))
