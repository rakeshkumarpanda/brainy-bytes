//@note The standard library of Rust has no random numbers, so the program brings a small generator of its own. Real tests use the crate proptest, which also looks for the shortest list of steps that shows the fault. The missing check is a field that switches it off.
//@varies The random numbers are others than those of Python, so the forgetful lot loses its spot in another step. The conclusion is the same.
// Random cars come and go. After every step we check the rule that must always be true.
use std::collections::{HashMap, HashSet};

/// A small generator of random numbers. The same seed gives the same numbers again.
struct Dice(u64);
impl Dice {
    fn below(&mut self, limit: u64) -> u64 {
        self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        (self.0 >> 33) % limit
    }
}

struct Lot {
    all: HashSet<&'static str>,
    free: Vec<&'static str>,
    used: HashMap<char, &'static str>,
    forgetful: bool, // one check is missing
}

impl Lot {
    fn new(names: &[&'static str], forgetful: bool) -> Self {
        Lot { all: names.iter().copied().collect(), free: names.to_vec(), used: HashMap::new(), forgetful }
    }

    fn enter(&mut self, plate: char) -> bool {
        if self.used.contains_key(&plate) && !self.forgetful {
            return false;
        }
        let Some(spot) = self.free.pop() else { return false };
        self.used.insert(plate, spot);
        true
    }

    fn leave(&mut self, plate: char) -> bool {
        let Some(spot) = self.used.remove(&plate) else { return false };
        self.free.push(spot);
        true
    }

    fn broken(&self) -> Option<&'static str> {
        let places = self.free.iter().chain(self.used.values());
        let different: HashSet<_> = places.copied().collect();
        if self.free.len() + self.used.len() != different.len() {
            return Some("a spot is there twice");
        }
        if different != self.all { Some("a spot is lost") } else { None }
    }
}

fn first_fault(mut lot: Lot, seed: u64, steps: u32) -> String {
    let mut dice = Dice(seed);
    for n in 1..=steps {
        let plate = ['A', 'B', 'C', 'D'][dice.below(4) as usize];
        let what = if dice.below(2) == 0 { "enter" } else { "leave" };
        if what == "enter" { lot.enter(plate) } else { lot.leave(plate) };
        if let Some(fault) = lot.broken() {
            return format!("step {n}, {what} {plate}: {fault}");
        }
    }
    format!("{steps} steps without a fault")
}

fn main() {
    let names = ["S1", "M1", "L1"];
    println!("Lot           {}", first_fault(Lot::new(&names, false), 7, 1000));
    println!("ForgetfulLot  {}", first_fault(Lot::new(&names, true), 7, 1000));
}
