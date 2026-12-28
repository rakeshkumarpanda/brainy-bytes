//== starter
use std::collections::BTreeMap;

type Window = (i64, i64, i64, i64); // count, low, high, total

/// Every point is a pair of time and value.
fn rollup(points: &[(i64, i64)], seconds: i64) -> BTreeMap<i64, Window> {
    // your code here
    BTreeMap::new()
}

fn average(windows: &BTreeMap<i64, Window>) -> Option<f64> {
    // your code here
    None
}

/// Writes the average as text for the tests.
fn show(value: Option<f64>) -> String {
    value.map_or("None".to_string(), |v| v.to_string())
}
//== solution
use std::collections::BTreeMap;

type Window = (i64, i64, i64, i64); // count, low, high, total

/// Every point is a pair of time and value.
fn rollup(points: &[(i64, i64)], seconds: i64) -> BTreeMap<i64, Window> {
    let mut windows = BTreeMap::new();
    for &(time, value) in points {
        let window = windows.entry(time / seconds * seconds).or_insert((0, value, value, 0));
        let (count, low, high, total) = *window;
        *window = (count + 1, value.min(low), value.max(high), total + value);
    }
    windows
}

fn average(windows: &BTreeMap<i64, Window>) -> Option<f64> {
    if windows.is_empty() {
        return None;
    }
    let count: i64 = windows.values().map(|w| w.0).sum();
    let total: i64 = windows.values().map(|w| w.3).sum();
    Some((total as f64 / count as f64 * 100.0).round() / 100.0)
}

/// Writes the average as text for the tests.
fn show(value: Option<f64>) -> String {
    value.map_or("None".to_string(), |v| v.to_string())
}
//== tests
rollup(&[(0, 10), (30, 20), (75, 60)], 60)
show(average(&rollup(&[(0, 10), (30, 20), (75, 60)], 60)))
show(average(&rollup(&[(5, 1), (6, 2), (7, 3), (100, 10)], 10)))
show(average(&BTreeMap::new()))
