//@note The random numbers come from a small generator with a seed, because Rust has none in its standard library. The finished tool for this language is the crate proptest.
//@varies The random bills are others than those of Python. Here the first bill that fails has 66,617 cents for 14 people, and after 19 steps the simplest case is the same. The seed with which the tester gets stuck is 7 here, and it stops at 65 cents for two people.
// A small tester for properties. It invents inputs, and when one fails it looks for the simplest one that still fails.
struct Random(u64);

impl Random {
    /// A number between low and high, both included. The generator is called SplitMix64.
    fn between(&mut self, low: u64, high: u64) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        low + (z ^ (z >> 31)) % (high - low + 1)
    }
}

type Bill = (u64, u64); // cents and people

fn split((cents, people): Bill) -> Vec<u64> {
    // the code under test: share a bill
    (0..people).map(|_| cents / people).collect()
}

fn split_fair((cents, people): Bill) -> Vec<u64> {
    let (part, rest) = (cents / people, cents % people);
    (0..people).map(|i| if i < rest { part + 1 } else { part }).collect()
}

/// The property, true for every bill.
fn nothing_lost(f: fn(Bill) -> Vec<u64>, bill: Bill) -> bool {
    let parts = f(bill);
    let (most, least) = (parts.iter().max(), parts.iter().min());
    parts.iter().sum::<u64>() == bill.0 && most.zip(least).is_some_and(|(most, least)| most - least <= 1)
}

fn simpler((cents, people): Bill) -> impl Iterator<Item = Bill> {
    let bills = [0, cents / 2, cents.saturating_sub(1)].into_iter().filter(move |c| *c < cents);
    let groups = [people / 2, people - 1].into_iter().filter(|p| *p >= 1);
    bills.map(move |c| (c, people)).chain(groups.map(move |p| (cents, p)))
}

fn hunt(f: fn(Bill) -> Vec<u64>, runs: u32, seed: u64) -> String {
    let mut rng = Random(seed);
    for i in 1..=runs {
        let mut bill = (rng.between(0, 100_000), rng.between(1, 20));
        if nothing_lost(f, bill) {
            continue;
        }
        println!("  try {i}: fails for {bill:?}");
        let mut steps = 0;
        while let Some(next) = simpler(bill).find(|s| !nothing_lost(f, *s)) {
            bill = next;
            steps += 1;
        }
        return format!("simplest case after {steps} steps: {bill:?} gives {:?}", f(bill));
    }
    format!("{runs} bills, no failure")
}

fn main() {
    println!("two examples by hand: {:?} {:?}", split((100, 4)), split((90, 3)));
    println!("split:");
    println!("  {}", hunt(split, 100, 6));
    println!("split_fair:");
    println!("  {}", hunt(split_fair, 100, 6));
}
