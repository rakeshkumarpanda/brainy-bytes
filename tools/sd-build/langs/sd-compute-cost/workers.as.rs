//== starter
fn workers(waiting: u32, job_seconds: f64, max_wait: f64, now: u32, lowest: u32, highest: u32) -> u32 {
    // your code here
    now
}
//== solution
fn workers(waiting: u32, job_seconds: f64, max_wait: f64, now: u32, lowest: u32, highest: u32) -> u32 {
    let mut wanted = (f64::from(waiting) * job_seconds / max_wait).ceil() as u32;
    if wanted < now {
        wanted = now - 1;
    }
    wanted.clamp(lowest, highest)
}
//== tests
workers(1500, 0.1, 10.0, 10, 2, 50)
workers(0, 0.1, 10.0, 10, 2, 50)
workers(90000, 0.1, 10.0, 10, 2, 50)
workers(0, 0.1, 10.0, 2, 2, 50)
workers(101, 1.0, 10.0, 3, 2, 50)
