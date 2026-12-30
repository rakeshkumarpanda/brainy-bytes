//== starter
fn budget_left(slo: f64, days: &[(u32, u32)]) -> f64 {
    // your code here. A day is (total, bad), and (x * 1000.0).round() / 1000.0 leaves 3 decimals
    0.0
}
//== solution
fn budget_left(slo: f64, days: &[(u32, u32)]) -> f64 {
    let total: u32 = days.iter().map(|day| day.0).sum();
    let bad: u32 = days.iter().map(|day| day.1).sum();
    if total == 0 {
        return 1.0;
    }
    let budget = (1.0 - slo) * f64::from(total);
    ((budget - f64::from(bad)) / budget * 1000.0).round() / 1000.0
}
//== tests
budget_left(0.999, &[(1000000, 300), (1000000, 200)])
budget_left(0.999, &[(1000, 3)])
budget_left(0.99, &[(500, 0), (500, 5)])
budget_left(0.999, &[])
