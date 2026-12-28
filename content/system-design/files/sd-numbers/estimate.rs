// 1.3 Latency numbers, percentiles and estimation
// Program "estimate" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 estimate.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Back of the envelope for a photo sharing app. Round hard, write every input next to the answer.

/// Rounds a number and writes 10000 as 10,000.
fn thousands(n: f64) -> String {
    let whole = n.round() as u64;
    if whole < 1000 {
        return whole.to_string();
    }
    format!("{},{:03}", thousands((whole / 1000) as f64), whole % 1000)
}

fn main() {
    let dau = 50_000_000.0; // daily active users
    let uploads_each = 2.0; // photos uploaded per user per day
    let views_per_upload = 20.0; // each photo is viewed this many times
    let photo_kb = 200.0; // average stored size
    let peak = 3.0; // the busiest hour is about 3 times the average
    let years = 5.0;
    let copies = 3.0; // stored three times for safety

    let uploads_day = dau * uploads_each;
    let write_qps = uploads_day / 86_400.0;
    let read_qps = write_qps * views_per_upload;
    let storage_year = uploads_day * photo_kb * 1_000.0 * 365.0 * copies;
    let egress = read_qps * peak * photo_kb * 1_000.0;

    println!("uploads a day      {}", thousands(uploads_day));
    println!("writes per second  {} average, {} at peak", thousands(write_qps), thousands(write_qps * peak));
    println!("reads per second   {} average, {} at peak", thousands(read_qps), thousands(read_qps * peak));
    println!("storage a year     {:.1} PB with {copies} copies", storage_year / 1e15);
    println!("storage in {years} years {:.0} PB", storage_year * years / 1e15);
    println!("peak egress        {:.0} Gbit/s", egress * 8.0 / 1e9);
}
