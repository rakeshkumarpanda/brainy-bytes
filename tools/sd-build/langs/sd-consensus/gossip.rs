//@note The Rust standard library has no random numbers, and most programs take the crate rand. The struct Random is a small generator called SplitMix64, so this program needs no crate.
//@varies The random numbers are others than those of Python, so an average can differ by a few tenths of a round and the conclusion is the same.
// A piece of news spreads by gossip: each round, everybody who knows it tells a few others at random.
struct Random(u64);

impl Random {
    /// A number from 0 to n - 1.
    fn below(&mut self, n: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) % n as u64) as usize
    }

    /// Choose some different machines out of n.
    fn sample(&mut self, n: usize, count: usize) -> Vec<usize> {
        let mut chosen = Vec::with_capacity(count);
        while chosen.len() < count {
            let one = self.below(n);
            if !chosen.contains(&one) {
                chosen.push(one);
            }
        }
        chosen
    }
}

fn rounds(n: usize, fanout: usize, lost_percent: usize, random: &mut Random) -> u32 {
    let mut knows = vec![false; n];
    knows[0] = true;
    let mut informed = 1; // how many know it
    let mut count = 0;
    while informed < n {
        //@ Only those who knew it before this round may tell it. The range is made once, so the new ones do not count yet.
        for _ in 0..informed {
            for other in random.sample(n, fanout) {
                if random.below(100) >= lost_percent && !knows[other] {
                    knows[other] = true;
                    informed += 1;
                }
            }
        }
        count += 1;
    }
    count
}

fn main() {
    println!("machines   rounds, 3 each   rounds, half of all messages lost   messages for one machine per round");
    for n in [10, 100, 1000, 10_000] {
        let mut random = Random(3);
        let clean: u32 = (0..20).map(|_| rounds(n, 3, 0, &mut random)).sum();
        let noisy: u32 = (0..20).map(|_| rounds(n, 3, 50, &mut random)).sum();
        println!("{n:8} {:14.1} {:22.1} {:30}", clean as f64 / 20.0, noisy as f64 / 20.0, 3);
    }

    println!("everybody asks everybody, 1000 machines: {} messages per round", 1000 * 999);
}
