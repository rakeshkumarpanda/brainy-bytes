//== starter
fn chain(parts: &[(f64, i32)]) -> f64 {
    // your code here. (x * 1e6).round() / 1e6 leaves 6 decimals
    0.0
}
//== solution
fn chain(parts: &[(f64, i32)]) -> f64 {
    let total: f64 = parts.iter().map(|&(a, copies)| 1.0 - (1.0 - a).powi(copies)).product();
    (total * 1e6).round() / 1e6
}
//== tests
chain(&[(0.999, 1), (0.999, 1), (0.999, 1)])
chain(&[(0.99, 2)])
chain(&[(0.999, 2), (0.9, 1)])
chain(&[])
