//== starter
fn deliveries(job: u32, timeout: u32, crashes: &[Option<u32>]) -> u32 {
    // your code here. None in crashes means that this worker never crashes
    0
}
//== solution
fn deliveries(job: u32, timeout: u32, crashes: &[Option<u32>]) -> u32 {
    let mut first_ack = u32::MAX; // no ack yet
    let mut count = 0;
    while count * timeout < first_ack {
        let start = count * timeout;
        let crash = crashes.get(count as usize).copied().flatten(); // None also after the end of the list
        count += 1;
        if crash.is_none_or(|second| second >= job) {
            first_ack = first_ack.min(start + job);
        }
    }
    count
}
//== tests
deliveries(4, 6, &[])
deliveries(4, 6, &[Some(2)])
deliveries(9, 6, &[])
deliveries(6, 6, &[None])
deliveries(4, 6, &[Some(1), Some(3), Some(0)])
deliveries(13, 6, &[])
