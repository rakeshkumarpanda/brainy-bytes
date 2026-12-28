//@note A BTreeMap is a sorted map, so it is the ring: range gives everything clockwise from a place, and chain goes on from the beginning. No list and no bisect is needed. The last four bytes of the md5 are the remainder of the division by 2 to the power of 32.
use md5::{Digest, Md5};
use std::collections::{BTreeMap, HashSet};
use std::ops::Bound::{Excluded, Unbounded};

fn h(text: &str) -> u32 {
    //@ The hash must be the same on every machine and after every restart. The HashMap of Rust uses one that is not.
    let sum = Md5::digest(text);
    u32::from_be_bytes([sum[12], sum[13], sum[14], sum[15]])
}

struct Ring(BTreeMap<u32, &'static str>);

impl Ring {
    fn new(nodes: &[&'static str], points: u32) -> Self {
        //@ Each machine appears as often as it has points.
        let places = nodes.iter().flat_map(|node| (0..points).map(move |i| (h(&format!("{node}/{i}")), *node)));
        Ring(places.collect())
    }

    /// Walk clockwise from the key and take the first different machines.
    fn owners(&self, key: &str, copies: usize) -> Vec<&'static str> {
        let mut found = Vec::new();
        //@ First the part behind the key, then over the top of the circle and on from the beginning.
        let clockwise = self.0.range((Excluded(h(key)), Unbounded)).chain(&self.0);
        for (_, node) in clockwise {
            if found.len() == copies {
                break;
            }
            //@ Copies must be on different machines, so further places of the same one are skipped.
            if !found.contains(node) {
                found.push(*node);
            }
        }
        found
    }

    fn owner(&self, key: &str) -> &'static str {
        self.owners(key, 1)[0]
    }
}

fn main() {
    let keys: Vec<String> = (0..20_000).map(|i| format!("user:{i}")).collect();
    let (old, new) = (["n1", "n2", "n3", "n4", "n5"], ["n1", "n2", "n3", "n4", "n5", "n6"]);
    let percent = |part: usize| 100.0 * part as f64 / keys.len() as f64;
    let moved = keys.iter().filter(|k| h(k) % 5 != h(k) % 6).count();
    println!("hash modulo:      {:5.1}% of the keys move", percent(moved));
    for points in [1, 16, 256] {
        let (a, b) = (Ring::new(&old, points), Ring::new(&new, points));
        let mut load: BTreeMap<&str, u32> = BTreeMap::new();
        let mut gone = Vec::new();
        for key in &keys {
            let (before, after) = (a.owner(key), b.owner(key));
            *load.entry(before).or_default() += 1;
            if before != after {
                gone.push((before, after));
            }
        }
        let fullest = load.values().copied().max().unwrap_or(0) as f64;
        let givers: HashSet<&str> = gone.iter().map(|(before, _)| *before).collect();
        println!(
            "{points:3} points each:  {:5.1}% move, all of them to n6: {}, fullest / average = {:.2}, given by {} machines",
            percent(gone.len()),
            gone.iter().all(|(_, after)| *after == "n6"),
            fullest / (keys.len() as f64 / 5.0),
            givers.len()
        );
    }

    let ring = Ring::new(&old, 256);
    println!("three copies of user:7 are on {:?}", ring.owners("user:7", 3));
    let without = Ring::new(&["n1", "n3", "n4", "n5"], 256);
    let mut heirs: BTreeMap<&str, u32> = BTreeMap::new();
    for key in keys.iter().filter(|key| ring.owner(key) == "n2") {
        *heirs.entry(without.owner(key)).or_default() += 1;
    }
    println!("n2 fails, its keys go to {heirs:?}");
}
