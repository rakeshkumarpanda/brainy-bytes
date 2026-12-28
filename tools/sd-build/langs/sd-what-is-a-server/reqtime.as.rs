//== starter
fn request_time(rtt: f64, dns_cached: bool, reuse: bool, cache_hit: bool) -> f64 {
    // your code here
    0.0
}
//== solution
fn request_time(rtt: f64, dns_cached: bool, reuse: bool, cache_hit: bool) -> f64 {
    let mut total = 0.0;
    if !dns_cached {
        total += rtt + 20.0;
    }
    if !reuse {
        total += 2.0 * rtt;
    }
    total += rtt / 2.0 + 6.0 + 1.0;
    if !cache_hit {
        total += 10.0;
    }
    total += rtt / 2.0;
    total
}
//== tests
request_time(40.0, false, false, false)
request_time(40.0, true, true, true)
request_time(100.0, true, false, true)
request_time(10.0, false, true, false)
