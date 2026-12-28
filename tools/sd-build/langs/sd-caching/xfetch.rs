//@note The Rust standard library has no random numbers, and most programs take the crate rand. The struct Random is a small generator called SplitMix64, so this program needs no crate.
//@varies The random numbers are others than those of Python, so an average can differ by 0.1 s and the share that is too late by one or two percent. The conclusion is the same.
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

//@ The page takes half a second to build.
const DELTA: f64 = 0.5;
const PER_SECOND: f64 = 100.0; // readers per second

fn first_renewal(random: &mut Random, beta: f64) -> f64 {
    let mut t = -10.0; // seconds before the expiry at 0
    while t < 0.0 {
        //@ The rule of XFetch. The logarithm of a number below 1 is negative, so the clock seems to run ahead.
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
        //@ Too late means: the renewal began, but there was less than half a second left to finish it.
        let late = early.iter().filter(|&&e| e < DELTA).count() as f64 / 500.0;
        println!(
            "beta {beta}: first renewal {average:.1} s before the end on average, too late in {:.0}% of the cases",
            late * 100.0
        );
    }
}
