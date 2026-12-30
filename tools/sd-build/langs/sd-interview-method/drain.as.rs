//== starter
fn drain(burst_rate: i32, burst_seconds: i32, normal_rate: i32, worker_rate: i32) -> Option<f64> {
    // your code here. Return Some(seconds), or None when the queue never gets empty
    Some(-1.0)
}
//== solution
fn drain(burst_rate: i32, burst_seconds: i32, normal_rate: i32, worker_rate: i32) -> Option<f64> {
    let backlog = ((burst_rate - worker_rate) * burst_seconds).max(0);
    if backlog == 0 {
        return Some(0.0);
    }
    let spare = worker_rate - normal_rate; // what is left to empty the queue
    if spare <= 0 {
        return None;
    }
    Some((10.0 * f64::from(backlog) / f64::from(spare)).round() / 10.0)
}
//== tests
drain(20000, 60, 4000, 6000).map_or("None".to_string(), |s| s.to_string())
drain(20000, 60, 4000, 4000).map_or("None".to_string(), |s| s.to_string())
drain(3000, 60, 1000, 5000).map_or("None".to_string(), |s| s.to_string())
drain(20000, 60, 4000, 10000).map_or("None".to_string(), |s| s.to_string())
