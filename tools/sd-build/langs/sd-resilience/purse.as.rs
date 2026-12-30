//== starter
fn retries(results: &str, most: f64, ratio: f64) -> i32 {
    // your code here
    -1
}
//== solution
fn retries(results: &str, most: f64, ratio: f64) -> i32 {
    let (mut tokens, mut allowed) = (most, 0);
    for r in results.chars() {
        if r == 's' {
            tokens = most.min(tokens + ratio);
        } else {
            tokens = (tokens - 1.0).max(0.0);
            if tokens > most / 2.0 {
                allowed += 1;
            }
        }
    }
    allowed
}
//== tests
retries("ssfss", 10.0, 0.1)
retries("ffffffff", 10.0, 0.1)
retries("sfsfsfsf", 4.0, 1.0)
retries(&"ffss".repeat(3), 4.0, 0.5)
retries("", 10.0, 0.1)
