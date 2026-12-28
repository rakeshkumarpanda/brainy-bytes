//== starter
fn suspect_after(gaps: &[f64], k: f64, floor: f64) -> f64 {
    // your code here
    0.0
}

fn alarms(arrivals: &[f64], k: f64, floor: f64, window: usize) -> Vec<f64> {
    // your code here
    vec![]
}
//== solution
fn suspect_after(gaps: &[f64], k: f64, floor: f64) -> f64 {
    let n = gaps.len() as f64;
    let mean = gaps.iter().sum::<f64>() / n;
    let spread = (gaps.iter().map(|g| (g - mean).powi(2)).sum::<f64>() / n).sqrt();
    (mean + k * spread.max(floor)).round()
}

fn alarms(arrivals: &[f64], k: f64, floor: f64, window: usize) -> Vec<f64> {
    let (mut gaps, mut found) = (vec![], vec![]);
    for pair in arrivals.windows(2) {
        let gap = pair[1] - pair[0];
        let last = &gaps[gaps.len().saturating_sub(window)..];
        if gaps.len() >= 3 && gap > suspect_after(last, k, floor) {
            found.push(pair[1]);
        }
        gaps.push(gap);
    }
    found
}
//== tests
suspect_after(&[1000.0, 1000.0, 1000.0], 4.0, 50.0)
suspect_after(&[900.0, 1100.0, 900.0, 1100.0], 3.0, 50.0)
suspect_after(&[500.0], 2.0, 0.0)
alarms(&[0.0, 100.0, 200.0, 300.0, 400.0, 600.0, 700.0], 3.0, 10.0, 10)
alarms(&[0.0, 100.0, 200.0, 300.0, 600.0, 900.0, 1200.0], 3.0, 10.0, 3)
alarms(&[0.0, 100.0, 500.0], 1.0, 1.0, 5)
