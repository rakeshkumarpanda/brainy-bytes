//@note Rust has no random numbers in its standard library, so the program has a small generator of its own, SplitMix64. In a project you take the crate rand.
//@varies The random numbers are not those of Python, so the largest crowd in the last line is a little different.
// 1,000 clients fail in the same moment. When do they come back? We count the arrivals in each 100 ms.
use std::collections::BTreeMap;

struct SplitMix64(u64);

impl SplitMix64 {
    /// a number from 0 up to 1
    fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
}

fn arrivals(mut pause: impl FnMut(u32) -> f64) -> BTreeMap<u32, u32> {
    let mut buckets = BTreeMap::new();
    for _ in 0..1000 {
        let mut t = 0.0;
        for attempt in 0..4 {
            t += pause(attempt);
            *buckets.entry((t / 100.0) as u32).or_default() += 1;
        }
    }
    buckets
}

fn show(name: &str, pause: impl FnMut(u32) -> f64) {
    let b = arrivals(pause);
    let crowd = b.values().max().copied().unwrap_or(0);
    let last = b.keys().max().copied().unwrap_or(0) as f64 / 10.0;
    println!("{name:22} largest crowd in 100 ms: {crowd:5}   last arrival after {last:.0} s");
}

fn main() {
    let mut random = SplitMix64(7);
    show("always 1 second", |_| 1000.0);
    show("1, 2, 4, 8 seconds", |a| 1000.0 * f64::from(1 << a));
    show("the same with chance", |a| random.next() * 1000.0 * f64::from(1 << a));
}
