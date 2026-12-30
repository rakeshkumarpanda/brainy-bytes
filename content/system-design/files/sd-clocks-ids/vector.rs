// 4.2 Time, order and unique ids
// Program "vector" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 vector.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Vector clocks: one counter for each participant. Now "neither knew of the other" becomes visible.
use std::collections::BTreeMap;

type Clock = BTreeMap<&'static str, u32>;

fn merge(a: &Clock, b: &Clock) -> Clock {
    let mut all = a.clone();
    for (k, n) in b {
        let place = all.entry(k).or_default();
        *place = (*place).max(*n);
    }
    all
}

/// No counter of a is larger than the one of b.
fn not_after(a: &Clock, b: &Clock) -> bool {
    a.iter().all(|(k, n)| n <= b.get(k).unwrap_or(&0))
}

fn compare(a: &Clock, b: &Clock) -> &'static str {
    match (not_after(a, b), not_after(b, a)) {
        (true, true) => "the same",
        (true, false) => "before",
        (false, true) => "after",
        (false, false) => "concurrent",
    }
}

/// One key in a store that keeps every version it cannot put in order.
#[derive(Default)]
struct Basket {
    versions: Vec<(Clock, &'static str)>,
}

impl Basket {
    /// The merged clock of all versions. The values are in the list of versions.
    fn read(&self) -> Clock {
        self.versions.iter().fold(Clock::new(), |seen, (clock, _)| merge(&seen, clock))
    }

    fn write(&mut self, me: &'static str, seen: &Clock, value: &'static str) {
        let mut clock = seen.clone();
        *clock.entry(me).or_default() += 1;
        self.versions.retain(|(old, _)| compare(old, &clock) != "before");
        self.versions.push((clock, value));
    }
}

fn main() {
    let mut b = Basket::default();
    b.write("phone", &Clock::new(), "milk");
    println!("phone writes milk:             {:?}", b.versions);
    let seen = b.read(); // both devices read this version
    b.write("phone", &seen, "milk, tea");
    println!("phone adds tea:                {:?}", b.versions);
    b.write("laptop", &seen, "milk, rice"); // the laptop did not know of the tea
    println!("laptop adds rice, unaware:");
    for (clock, value) in &b.versions {
        println!("     {clock:?} {value}");
    }
    println!("the two are {}", compare(&b.versions[0].0, &b.versions[1].0));
    let seen = b.read();
    b.write("phone", &seen, "milk, tea, rice"); // a person or a program has put them together
    println!("after merging:                 {:?}", b.versions);
}
