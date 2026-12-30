//== starter
fn plan(keys: u32, error: f64) -> (u32, u32) {
    // your code here
    (0, 0)
}

fn alarms(m: u32, k: u32, keys: u32) -> f64 {
    // your code here
    0.0
}

fn too_full(m: u32, k: u32, keys: u32, limit: f64) -> u32 {
    // your code here
    0
}
//== solution
use std::f64::consts::LN_2;

fn plan(keys: u32, error: f64) -> (u32, u32) {
    let m = (-f64::from(keys) * error.ln() / (LN_2 * LN_2)).ceil();
    (m as u32, ((m / f64::from(keys) * LN_2).round() as u32).max(1))
}

fn alarms(m: u32, k: u32, keys: u32) -> f64 {
    let share = (1.0 - (-f64::from(k * keys) / f64::from(m)).exp()).powf(f64::from(k));
    (share * 10_000.0).round() / 10_000.0
}

fn too_full(m: u32, k: u32, keys: u32, limit: f64) -> u32 {
    let mut n = keys;
    while alarms(m, k, n) <= limit {
        n += keys;
    }
    n
}
//== tests
plan(1000, 0.01)
plan(1000, 0.9).1
alarms(10000, 7, 1000)
alarms(16, 2, 3)
too_full(9586, 7, 1000, 0.1)
too_full(9586, 7, 1000, 0.5)
