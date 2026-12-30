//@note The Rust standard library has no random numbers, and most programs take the crate rand. The struct Random is a small generator called SplitMix64, so this program needs no crate. A pair of a colour and a year is the key of the index. The seed was chosen so that there are as many red cars of 2020 as in the lesson text.
// 100,000 cars on 10 machines, divided by the number of the car. The question: all red cars of the year 2020.
use std::collections::{HashMap, HashSet};

struct Random(u64);

impl Random {
    /// A whole number from 0 to n - 1.
    fn below(&mut self, n: u64) -> usize {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) % n) as usize
    }
}

const MACHINES: usize = 10;
const COLOURS: [&str; 5] = ["red", "blue", "white", "black", "green"];

type Term = (&'static str, usize); // colour and year
type Index = HashMap<Term, Vec<usize>>; // the numbers of the cars

fn home((colour, year): Term) -> usize {
    format!("{colour}{year}").bytes().map(usize::from).sum::<usize>() % MACHINES
}

fn main() {
    let mut random = Random(73);
    let cars: Vec<Term> = (0..100_000).map(|_| (COLOURS[random.below(5)], 2001 + random.below(25))).collect();

    let mut local = vec![Index::new(); MACHINES]; // each machine indexes only its own cars
    let mut for_all = vec![Index::new(); MACHINES]; // one index for all, divided by its own key
    for (n, &term) in cars.iter().enumerate() {
        local[n % MACHINES].entry(term).or_default().push(n);
        for_all[home(term)].entry(term).or_default().push(n);
    }

    let want = ("red", 2020);
    let mut a: Vec<usize> = local.iter().filter_map(|index| index.get(&want)).flatten().copied().collect();
    a.sort();
    let b = for_all[home(want)].get(&want).cloned().unwrap_or_default();
    println!("same answer: {} {} cars", a == b, a.len());
    println!(
        "asked with a local index: {MACHINES} machines, with a global one: 1 for the list, then {} for the cars",
        b.iter().map(|n| n % MACHINES).collect::<HashSet<_>>().len()
    );

    println!("chance that at least one machine is slow, if each is slow in 1 of 100 cases");
    for asked in [1, 10, 100] {
        println!("  {asked:3} machines: {:.0}%", 100.0 * (1.0 - 0.99_f64.powi(asked)));
    }

    let n = 4711; // one car is painted, from its colour to another one
    let (colour, year) = cars[n];
    let new = if colour != "blue" { "blue" } else { "red" };
    let machines_local = HashSet::from([n % MACHINES]);
    let machines_global = HashSet::from([n % MACHINES, home((colour, year)), home((new, year))]);
    println!(
        "painting one car writes on {} machine with a local index and on {} with a global one",
        machines_local.len(),
        machines_global.len()
    );
}
