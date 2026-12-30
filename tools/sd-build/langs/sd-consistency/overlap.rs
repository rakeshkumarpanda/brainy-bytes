//@note The Rust standard library has no random numbers, and most programs take the crate rand. The struct Random is a small generator called SplitMix64, so this program needs no crate.
//@varies The random numbers are others than those of Python, so the counts differ a little and the conclusion is the same.
// Three copies, W = 2, R = 2. Quorums overlap, and still a later reader can see an older value.
use std::collections::BTreeMap;

struct Random(u64);

impl Random {
    /// A number from 0 to n - 1.
    fn below(&mut self, n: u64) -> usize {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) % n) as usize
    }
}

/// A read asks two of the three copies and takes the newest answer.
fn read(arrives: &[usize; 3], at: usize, repaired: &[usize], random: &mut Random) -> (Vec<usize>, u8) {
    //@ To ask two of three copies is the same as to leave one out.
    let left_out = random.below(3);
    let asked: Vec<usize> = (0..3).filter(|&c| c != left_out).collect();
    let newest = asked.iter().any(|&c| arrives[c] <= at || repaired.contains(&c));
    (asked, newest as u8)
}

/// The writer sends version 1 to all copies, and the messages arrive one by one. A reads, and then B reads.
fn trial(repair: bool, random: &mut Random) -> (u8, u8) {
    let arrives = [(); 3].map(|_| 1 + random.below(100)); // 1 to 100 ms
    let start = 1 + random.below(100);
    let (asked, a) = read(&arrives, start, &[], random);
    let fixed = if repair && a == 1 { asked } else { vec![] }; // A writes the newest value back before it answers
    let (_, b) = read(&arrives, start + 5, &fixed, random);
    (a, b)
}

fn main() {
    for repair in [false, true] {
        let mut random = Random(1);
        let mut seen: BTreeMap<(u8, u8), u32> = BTreeMap::new();
        for _ in 0..20_000 {
            *seen.entry(trial(repair, &mut random)).or_default() += 1;
        }
        let counts: Vec<String> = seen.iter().map(|((a, b), n)| format!("A {a} then B {b}: {n}")).collect();
        println!("{} {}", if repair { "with repair:" } else { "plain quorum:" }, counts.join(", "));
    }
}
