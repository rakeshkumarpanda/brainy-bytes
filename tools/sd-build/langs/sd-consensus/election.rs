//@note The Rust standard library has no random numbers, and most programs take the crate rand. The struct Random is a small generator called SplitMix64, so this program needs no crate.
//@varies The random numbers are others than those of Python, so the shares differ by about one percent and the conclusion is the same.
// Five servers, no leader. How often does the first try elect one, and how long is the gap?
struct Random(u64);

impl Random {
    /// A number between low and high.
    fn uniform(&mut self, low: f64, high: f64) -> f64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        low + ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64 * (high - low)
    }
}

const SERVERS: usize = 5;

/// Timers run out at random moments. Whoever is first asks for votes. Returns (elected, time).
fn first_try(low: f64, high: f64, travel: f64, random: &mut Random) -> (bool, f64) {
    let timers = [(); SERVERS].map(|_| random.uniform(low, high));
    let first = timers.iter().copied().fold(f64::INFINITY, f64::min);
    // the candidates had not heard of the first one yet, and each of them votes for itself
    let mut candidates: Vec<(f64, u32)> = timers.iter().filter(|&&t| t <= first + travel).map(|&t| (t, 1)).collect();
    for _ in candidates.len()..SERVERS {
        //@ The question of every candidate travels for a random time. The one that arrives first gets the vote.
        let arrives: Vec<f64> = candidates.iter().map(|(t, _)| t + random.uniform(0.5, 1.5) * travel).collect();
        let earliest = (0..arrives.len()).min_by(|&a, &b| arrives[a].total_cmp(&arrives[b]));
        if let Some(choice) = earliest {
            candidates[choice].1 += 1;
        }
    }
    (candidates.iter().any(|&(_, votes)| votes >= 3), first + 2.0 * travel)
}

fn main() {
    println!("timer range     elected at the first try   average time");
    let (low, tries) = (150.0, 10_000);
    for high in [150.0, 155.0, 175.0, 200.0, 300.0] {
        let mut random = Random(7);
        let runs: Vec<(bool, f64)> = (0..tries).map(|_| first_try(low, high, 10.0, &mut random)).collect();
        let good = runs.iter().filter(|(elected, _)| *elected).count() as f64 / tries as f64;
        let time = runs.iter().map(|(_, t)| t).sum::<f64>() / tries as f64;
        println!("{low} to {high} ms   {:21.1}%   {time:9.0} ms", good * 100.0);
    }
}
