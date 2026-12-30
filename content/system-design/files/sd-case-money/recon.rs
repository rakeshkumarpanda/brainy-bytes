// 8.7 Design payments, a wallet and a stock exchange
// Program "recon" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 recon.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// In the evening we compare our own book with the file of the bank, line by line.
use std::collections::{BTreeSet, HashMap};

fn main() {
    let ours = HashMap::from([("p1", 45000), ("p2", 12000), ("p3", 8000), ("p4", 30000), ("p5", 2500)]); // payment -> paise
    let bank = [("p1", 45000), ("p2", 12000), ("p4", 3000), ("p5", 2500), ("p5", 2500), ("p9", 7000)];

    let mut seen: HashMap<&str, Vec<i32>> = HashMap::new();
    for (reference, amount) in bank {
        seen.entry(reference).or_default().push(amount);
    }

    // a BTreeSet is always sorted
    let references: BTreeSet<&str> = ours.keys().chain(seen.keys()).copied().collect();
    for reference in references {
        let theirs = seen.get(reference).map_or(&[][..], Vec::as_slice);
        let (mine, what) = match (ours.get(reference), theirs) {
            (Some(mine), [one]) if one == mine => continue, // the normal case, nothing to do
            (None, _) => ("none".to_string(), "the bank has it, we do not"),
            (Some(mine), []) => (mine.to_string(), "we have it, the bank does not"),
            (Some(mine), [_]) => (mine.to_string(), "different amount"),
            (Some(mine), _) => (mine.to_string(), "charged more than once"),
        };
        println!("{reference}: ours {mine}, bank {theirs:?}: {what}");
    }

    let our_total: i32 = ours.values().sum();
    let bank_total: i32 = bank.iter().map(|(_, amount)| amount).sum();
    println!("our total {our_total}  bank total {bank_total}");
}
