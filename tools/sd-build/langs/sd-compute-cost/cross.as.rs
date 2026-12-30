//== starter
/// Rust has no default values, so the tests always pass minimum.
fn crossing(cost_per_million: f64, container_month: f64, at_once: f64, seconds: f64, minimum: u32) -> Option<u32> {
    // your code here
    None
}

/// show writes the result as the tests expect it.
fn show(rate: Option<u32>) -> String {
    rate.map_or("None".to_string(), |r| r.to_string())
}
//== solution
/// Rust has no default values, so the tests always pass minimum.
fn crossing(cost_per_million: f64, container_month: f64, at_once: f64, seconds: f64, minimum: u32) -> Option<u32> {
    (1..=10_000).find(|&rate| {
        let rate = f64::from(rate);
        let function = rate * 3600.0 * 730.0 / 1e6 * cost_per_million;
        let count = minimum.max((rate * seconds / at_once).ceil() as u32);
        f64::from(count) * container_month < function
    })
}

/// show writes the result as the tests expect it.
fn show(rate: Option<u32>) -> String {
    rate.map_or("None".to_string(), |r| r.to_string())
}
//== tests
show(crossing(1.87, 36.04, 20.0, 0.1, 2))
show(crossing(16.87, 36.04, 20.0, 1.0, 2))
show(crossing(1.87, 36.04, 20.0, 0.1, 6))
show(crossing(0.10, 36.04, 1.0, 0.1, 2))
