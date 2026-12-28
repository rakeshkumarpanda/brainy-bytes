//@note The hash of 64 bits is a few lines of its own, so the program needs no crate. The struct Random is a small generator called SplitMix64, because the standard library has no random numbers. Random numbers with weights are made with the sums of all weights and partition_point.
//@varies The hash function and the random numbers are others than those of Python, so the counts differ a little and the conclusions are the same.
use std::cmp::Reverse;
use std::collections::HashMap;
use std::f64::consts::E;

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

struct CountMin {
    w: u64,
    rows: Vec<Vec<u32>>,
}

impl CountMin {
    fn new(share: f64, chance: f64) -> Self {
        let w = (E / share).ceil() as usize;
        let d = (1.0 / chance).ln().ceil() as usize;
        CountMin { w: w as u64, rows: vec![vec![0; w]; d] }
    }

    fn place(&self, hash: u64, row: usize) -> usize {
        let (a, b) = (hash >> 32, hash & 0xffff_ffff | 1);
        ((a + row as u64 * b) % self.w) as usize
    }

    /// Count the key and return the new estimate.
    fn add(&mut self, key: &str) -> u32 {
        let h = hash(key);
        for i in 0..self.rows.len() {
            let p = self.place(h, i);
            self.rows[i][p] += 1;
        }
        self.count(key)
    }

    fn count(&self, key: &str) -> u32 {
        let h = hash(key);
        self.rows.iter().enumerate().map(|(i, row)| row[self.place(h, i)]).min().unwrap_or(0)
    }
}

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

/// The names with the largest counts.
fn largest(counts: &HashMap<String, u32>, n: usize) -> Vec<&String> {
    let mut names: Vec<&String> = counts.keys().collect();
    names.sort_by_key(|name| Reverse(counts[*name]));
    names.truncate(n);
    names
}

fn comma(n: usize) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", n / 1000, n % 1000) }
}

fn main() {
    // 200,000 views of 50,000 videos. Video number i is chosen with the weight 1 / (i + 1).
    let mut random = Random(1);
    let mut sum = 0.0;
    let sums: Vec<f64> = (1..=50_000) // the sum of all weights up to each video
        .map(|i| {
            sum += 1.0 / f64::from(i);
            sum
        })
        .collect();

    let mut sketch = CountMin::new(0.001, 0.01);
    let (mut truth, mut top) = (HashMap::new(), HashMap::new());
    let mut order = Vec::new(); // the videos in the order in which they were seen first
    for _ in 0..200_000 {
        let x = random.next() * sum;
        let key = format!("video{}", sums.partition_point(|&s| s <= x));
        let seen = truth.entry(key.clone()).or_insert(0);
        *seen += 1;
        if *seen == 1 {
            order.push(key.clone());
        }
        let n = sketch.add(&key);
        if top.contains_key(&key) || top.len() < 10 {
            top.insert(key, n);
        } else if let Some((name, &least)) = top.iter().min_by_key(|(_, n)| **n)
            && n > least
        {
            let smallest = name.clone();
            top.remove(&smallest); // push out the smallest of the ten
            top.insert(key, n);
        }
    }

    let (d, w) = (sketch.rows.len(), sketch.w);
    println!("{d} rows of {w}: {} counters for {} different videos", comma(d * w as usize), comma(truth.len()));
    for key in largest(&top, 5) {
        println!("  {key:8} sketch {:>6}  truth {:>6}", comma(top[key] as usize), comma(truth[key] as usize));
    }
    println!("of the ten real favourites it found {}", largest(&truth, 10).iter().filter(|key| top.contains_key(**key)).count());
    let errors: Vec<i64> = order.iter().map(|key| i64::from(sketch.count(key)) - i64::from(truth[key])).collect();
    let videos = errors.len() as f64;
    println!(
        "never too low: {}, average surplus {:.1}, largest {}",
        errors.iter().all(|&e| e >= 0),
        errors.iter().sum::<i64>() as f64 / videos,
        errors.iter().max().unwrap_or(&0)
    );
    let kept = errors.iter().filter(|&&e| e <= 200).count() as f64 / videos;
    println!("promised: at most 200 too much in 99% of the cases. kept for {:.3}%", 100.0 * kept);
    let rare = order.iter().find(|key| truth[*key] == 1).map_or(0, |key| sketch.count(key));
    println!("a video that was seen once: the sketch says {rare}");
}
