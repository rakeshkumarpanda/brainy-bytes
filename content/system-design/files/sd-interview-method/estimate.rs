// 1.5 The design interview method
// Program "estimate" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 estimate.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Parcel tracking: from parcels a day to the numbers that shape the design.

/// Rounds a number and writes 4166.7 as 4,167.
fn show(x: f64) -> String {
    thousands(x.round() as u64)
}

fn thousands(n: u64) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() {
    let parcels_a_day = 10_000_000.0;
    let scans_per_parcel = 12.0;
    let looks_per_parcel = 4.0;
    let bytes_per_scan = 200.0;
    let keep_days = 90.0;
    let copies = 3.0;
    const DAY: f64 = 86_400.0;

    let scans = parcels_a_day * scans_per_parcel;
    let looks = parcels_a_day * looks_per_parcel;
    let terabytes = scans * bytes_per_scan * keep_days / 1e12;
    println!("scans a day         {:>12}", show(scans));
    println!("writes a second     {:>12} on average", show(scans / DAY));
    println!("writes in the peak  {:>12} when half of them come in 4 hours", show(scans / 2.0 / (4.0 * 3600.0)));
    println!("reads a second      {:>12} on average", show(looks / DAY));
    println!("reads in the peak   {:>12} at five times the average", show(looks / DAY * 5.0));
    println!("new data a day      {:>12} GB", show(scans * bytes_per_scan / 1e9));
    println!("data for {keep_days} days    {terabytes:12.2} TB, with {copies} copies {:.1} TB", terabytes * copies);
}
