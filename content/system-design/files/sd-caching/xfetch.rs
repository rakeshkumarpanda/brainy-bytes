// 2.2 Caching patterns and failures
// Program "xfetch" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 xfetch.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Renewing early by chance. Each reader throws a die, and the closer the end, the more likely it renews.
struct Random(u64);

impl Random {
    /// A number between 0 and 1.
    fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
}

const DELTA: f64 = 0.5;
const PER_SECOND: f64 = 100.0; // readers per second

fn first_renewal(random: &mut Random, beta: f64) -> f64 {
    let mut t = -10.0; // seconds before the expiry at 0
    while t < 0.0 {
        if t - DELTA * beta * random.next().ln() >= 0.0 {
            return -t;
        }
        t += 1.0 / PER_SECOND;
    }
    0.0
}

fn main() {
    let mut random = Random(4);
    for beta in [0.5, 1.0, 2.0] {
        let early: Vec<f64> = (0..500).map(|_| first_renewal(&mut random, beta)).collect();
        let average = early.iter().sum::<f64>() / 500.0;
        let late = early.iter().filter(|&&e| e < DELTA).count() as f64 / 500.0;
        println!(
            "beta {beta}: first renewal {average:.1} s before the end on average, too late in {:.0}% of the cases",
            late * 100.0
        );
    }
}
