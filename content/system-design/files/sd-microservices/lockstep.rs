// 6.8 Monolith to microservices and back
// Program "lockstep" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 lockstep.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Who has to be released together? The history of releases knows it better than any drawing.
use std::cmp::Reverse;
use std::collections::BTreeMap;

const RELEASES: [&[&str]; 10] = [
    // the services that went out on the same day for the same wish
    &["orders", "customers", "mail"],
    &["orders", "customers"],
    &["catalogue"],
    &["orders", "customers", "stock"],
    &["catalogue"],
    &["stock"],
    &["orders", "customers"],
    &["catalogue"],
    &["mail"],
    &["orders", "customers"],
];

fn main() {
    let mut alone = BTreeMap::new();
    let mut times = BTreeMap::new();
    let mut pairs: Vec<((&str, &str), u32)> = Vec::new(); // in the order in which they appear
    for release in RELEASES {
        for s in release {
            *times.entry(*s).or_insert(0) += 1;
            *alone.entry(*s).or_insert(0) += u32::from(release.len() == 1);
        }
        let mut names = release.to_vec();
        names.sort();
        for (i, a) in names.iter().enumerate() {
            for b in &names[i + 1..] {
                match pairs.iter_mut().find(|(pair, _)| *pair == (*a, *b)) {
                    Some((_, n)) => *n += 1,
                    None => pairs.push(((*a, *b), 1)),
                }
            }
        }
    }

    for (s, n) in &times {
        println!("{s:10} released {n} times, alone {} times", alone[s]);
    }
    pairs.sort_by_key(|(_, n)| Reverse(*n));
    for ((a, b), n) in pairs.iter().take(3) {
        let share = f64::from(*n) / f64::from(times[a] + times[b] - n);
        println!("{a} + {b}: together {n} times, {:.0}% of all releases of either", 100.0 * share);
    }
}
