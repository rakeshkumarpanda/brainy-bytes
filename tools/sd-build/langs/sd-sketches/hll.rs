//@note The hash of 64 bits is a few lines of its own, so the program needs no crate. The method leading_zeros counts the zeros before the first 1.
//@varies The hash function is another one than in Python, so the errors are other ones. The seed is chosen so that they are of a similar size.
const SEED: u64 = 762;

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

struct HyperLogLog {
    b: u32,
    reg: Vec<u32>,
}

impl HyperLogLog {
    fn new(bits: u32) -> Self {
        HyperLogLog { b: bits, reg: vec![0; 1 << bits] }
    }

    fn add(&mut self, item: &str) {
        let h = hash(item);
        let i = (h >> (64 - self.b)) as usize; // the first b bits choose the register
        let rank = (h << self.b).leading_zeros().min(64 - self.b) + 1; // place of the first 1 in the rest
        self.reg[i] = self.reg[i].max(rank);
    }

    fn count(&self) -> i64 {
        let m = self.reg.len() as f64;
        let empty = self.reg.iter().filter(|&&r| r == 0).count() as f64;
        let sum: f64 = self.reg.iter().map(|&r| 2_f64.powi(-(r as i32))).sum();
        let e = 0.7213 / (1.0 + 1.079 / m) * m * m / sum;
        let answer = if e <= 2.5 * m && empty > 0.0 { m * (m / empty).ln() } else { e };
        answer.round() as i64
    }

    fn merge(&self, other: &HyperLogLog) -> HyperLogLog {
        let reg = self.reg.iter().zip(&other.reg).map(|(&x, &y)| x.max(y)).collect();
        HyperLogLog { b: self.b, reg }
    }
}

fn comma(n: usize) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", n / 1000, n % 1000) }
}

fn main() {
    for bits in [7, 11, 14] {
        let (mut h, mut line, mut done) = (HyperLogLog::new(bits), vec![], 0);
        for n in [100, 1_000, 10_000, 100_000] {
            (done..n).for_each(|i| h.add(&format!("visitor{i}")));
            done = n;
            line.push(format!("{:+6.2}%", 100.0 * (h.count() - n) as f64 / n as f64));
        }
        let m = h.reg.len();
        println!("{:>6} registers, normal error {:.2}%:  off by {}", comma(m), 104.0 / (m as f64).sqrt(), line.join(" "));
    }

    let (mut monday, mut tuesday) = (HyperLogLog::new(11), HyperLogLog::new(11));
    for i in 0..30_000 {
        monday.add(&format!("visitor{i}"));
        tuesday.add(&format!("visitor{}", i + 20_000)); // 10,000 came on both days
    }
    let both = monday.merge(&tuesday).count();
    println!("monday {}  tuesday {}  both days together {both} (truth 50000)", monday.count(), tuesday.count());
    (0..30_000).for_each(|i| monday.add(&format!("visitor{i}")));
    println!("all of monday's visitors once more: {}", monday.count());
}
