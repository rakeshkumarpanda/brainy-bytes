//@note The standard library of Rust has no random numbers, so a small generator called SplitMix64 is written out here. In a project take the crate rand.
//@varies The random numbers are others than those of Python, so the worst seconds differ a little and the conclusion is the same.
// A gateway with 60,000 open lines stops. How many clients knock in each second?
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

const CLIENTS: usize = 60_000;

/// Each client waits a random time before it comes back.
fn worst_second(random: &mut Random, spread: usize) -> usize {
    let mut seconds = vec![0; spread];
    for _ in 0..CLIENTS {
        seconds[(random.next() * spread as f64) as usize] += 1;
    }
    seconds.into_iter().max().unwrap_or(0)
}

/// Writes 10000 as 10,000.
fn thousands(n: usize) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() {
    let mut random = Random(7);
    println!("all at once:       {} in the first second", thousands(CLIENTS));
    for spread in [5, 30, 120] {
        let worst = thousands(worst_second(&mut random, spread));
        println!("spread over {spread:3} s: {worst:>6} in the worst second, on average {}", thousands(CLIENTS / spread));
    }
    let logins = 2_000; // what the login service can take in a second
    println!("time the login service needs in any case: {} s", CLIENTS / logins);
}
