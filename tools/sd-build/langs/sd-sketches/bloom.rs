//@note The hash of 64 bits is a few lines of its own, so the program needs no package. The method places cuts it into two numbers of 32 bits.
//@varies The hash function is another one than in Python, so the false alarms differ a little. The sizes and the conclusions are the same.
const SEED: u64 = 1;

/// A hash of 64 bits: FNV-1a, and then the bits are mixed once more. Every seed gives another hash function.
fn hash(text: &str) -> u64 {
    let mut h = 0xcbf2_9ce4_8422_2325 ^ SEED;
    for byte in text.bytes() {
        h = (h ^ u64::from(byte)).wrapping_mul(0x100_0000_01b3);
    }
    h = (h ^ (h >> 33)).wrapping_mul(0xff51_afd7_ed55_8ccd);
    h = (h ^ (h >> 33)).wrapping_mul(0xc4ce_b9fe_1a85_ec53);
    h ^ (h >> 33)
}

struct Bloom {
    m: u64, // bits
    k: u64, // hash functions
    bits: Vec<u8>,
}

impl Bloom {
    fn new(keys: u32, error: f64) -> Self {
        let m = (-f64::from(keys) * error.ln() / 2_f64.ln().powi(2)).ceil();
        let k = (m / f64::from(keys) * 2_f64.ln()).round().max(1.0);
        Bloom { m: m as u64, k: k as u64, bits: vec![0; m as usize / 8 + 1] }
    }

    fn places(&self, key: &str) -> impl Iterator<Item = usize> + use<> {
        let (h, m) = (hash(key), self.m);
        let (a, b) = (h >> 32, h & 0xffff_ffff | 1);
        (0..self.k).map(move |i| ((a + i * b) % m) as usize) // two hashes make as many as we need
    }

    fn add(&mut self, key: &str) {
        for p in self.places(key) {
            self.bits[p >> 3] |= 1 << (p & 7);
        }
    }

    fn contains(&self, key: &str) -> bool {
        self.places(key).all(|p| self.bits[p >> 3] >> (p & 7) & 1 == 1)
    }

    /// The share of the bits that are on.
    fn full(&self) -> f64 {
        f64::from(self.bits.iter().map(|b| b.count_ones()).sum::<u32>()) / self.m as f64
    }
}

fn main() {
    let n = 20_000;
    let user = |i: u32| format!("user{i}@example.com");
    let stranger = |i: u32| format!("stranger{i}@example.com");
    for error in [0.1, 0.01, 0.001] {
        let mut f = Bloom::new(n, error);
        (0..n).for_each(|i| f.add(&user(i)));
        let forgotten = (0..n).filter(|&i| !f.contains(&user(i))).count();
        let wrong = (0..n).filter(|&i| f.contains(&stranger(i))).count();
        println!(
            "wanted {:5.1}%: {:4.1} bits a key, {:2} hashes, {:4.1} KB, {:.0}% full, forgotten {forgotten}, false alarms {:.2}%",
            100.0 * error,
            f.m as f64 / f64::from(n),
            f.k,
            f.bits.len() as f64 / 1000.0,
            100.0 * f.full(),
            100.0 * wrong as f64 / f64::from(n)
        );
    }

    let mut f = Bloom::new(n, 0.01); // the same filter, and far more keys than planned
    for i in 1..=4 * n {
        f.add(&user(i));
        if i % n == 0 {
            let wrong = (0..5000).filter(|&s| f.contains(&stranger(s))).count();
            println!("{},000 keys in a filter for 20,000: false alarms {:.1}%", i / 1000, 100.0 * wrong as f64 / 5000.0);
        }
    }
}
