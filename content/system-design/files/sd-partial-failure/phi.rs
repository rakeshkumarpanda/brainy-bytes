// 4.1 The trouble with distributed systems
// Program "phi" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 phi.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The phi detector does not say dead or alive. It says how surprising the silence is.
use std::f64::consts::SQRT_2;

const FACTORS: [f64; 10] = [
    0.17087277, -0.82215223, 1.48851587, -1.13520398, 0.27886807,
    -0.18628806, 0.09678418, 0.37409196, 1.00002368, -1.26551223,
];

/// Twice the share of a bell curve that lies beyond x.
fn erfc(x: f64) -> f64 {
    if x < 0.0 {
        return 2.0 - erfc(-x);
    }
    let t = 1.0 / (1.0 + x / 2.0);
    t * (FACTORS.iter().fold(0.0, |sum, f| sum * t + f) - x * x).exp()
}

fn phi(silence: f64, gaps: &[f64]) -> f64 {
    let n = gaps.len() as f64;
    let mean = gaps.iter().sum::<f64>() / n;
    let spread = (gaps.iter().map(|g| (g - mean).powi(2)).sum::<f64>() / n).sqrt();
    let spread = spread.max(50.0); // never believe that a line is perfect
    let later = 0.5 * erfc((silence - mean) / (spread * SQRT_2));
    -later.log10() // the logarithm of 0 is -inf, so phi becomes inf
}

fn main() {
    let calm = [1000.0, 990.0, 1010.0, 1005.0, 995.0, 1000.0, 1010.0, 990.0]; // ms between heartbeats, a good line
    let shaky = [700.0, 1500.0, 900.0, 1300.0, 600.0, 1400.0, 1000.0, 1100.0]; // the same average, a bad line

    println!("silence   phi on the calm line   phi on the shaky line");
    for silence in [1000.0, 1100.0, 1200.0, 1300.0, 1500.0, 2000.0, 2500.0] {
        println!("{silence:5} ms   {:20.1}   {:21.1}", phi(silence, &calm), phi(silence, &shaky));
    }
}
