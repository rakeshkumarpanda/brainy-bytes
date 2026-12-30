// 1.3 Latency numbers, percentiles and estimation
// Program "pct" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 pct.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Twenty response times in ms from one minute of a service. Compare the mean with the percentiles.
fn percentile(values: &[u32], p: usize) -> u32 {
    // nearest rank: the smallest value that at least p percent of the values are at or below
    let mut ordered = values.to_vec();
    ordered.sort();
    let rank = (p * ordered.len()).div_ceil(100).max(1);
    ordered[rank - 1]
}

fn main() {
    let times = [12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950];

    let mean = times.iter().sum::<u32>() as f64 / times.len() as f64;
    println!("mean {mean:.1} ms");
    for p in [50, 90, 95, 99] {
        println!("p{p:<3} {} ms", percentile(&times, p));
    }
    println!("2 of 20 requests were slow, and the mean hides them: it is neither typical nor worst");
}
