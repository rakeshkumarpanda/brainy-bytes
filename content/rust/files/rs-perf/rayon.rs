// 5.1 Performance
// Example "rayon" from the lesson. It needs these crates in Cargo.toml: rayon = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use rayon::prelude::*;

fn is_prime(n: u64) -> bool {
    n >= 2 && (2..).take_while(|d| d * d <= n).all(|d| n % d != 0)
}

fn main() {
    let one_core = (1..200_000u64).filter(|&n| is_prime(n)).count();
    let all_cores = (1..200_000u64).into_par_iter().filter(|&n| is_prime(n)).count();
    println!("primes below 200000: {one_core}");
    println!("same count with rayon on every core: {}", one_core == all_cores);
}
