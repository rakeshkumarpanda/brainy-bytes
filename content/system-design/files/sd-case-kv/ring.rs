// 8.11 Design a distributed key value store
// Program "ring" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add md-5 in it.
// Save the file as src/main.rs and run it with cargo run.

// Six machines share 96 equal pieces of the ring. Who holds which key, and what moves when a seventh machine comes?
use md5::{Digest, Md5};
use std::collections::BTreeMap;

const PIECES: usize = 96;
const N: usize = 3;
const NAMES: [char; 6] = ['A', 'B', 'C', 'D', 'E', 'F'];

fn piece(key: &str) -> usize {
    (u128::from_be_bytes(Md5::digest(key).into()) % PIECES as u128) as usize
}

// walk clockwise until three DIFFERENT machines are found
fn homes(owner: &[char], start: usize) -> Vec<char> {
    let mut found = Vec::new();
    for name in owner.iter().cycle().skip(start) {
        if !found.contains(name) {
            found.push(*name);
        }
        if found.len() == N {
            break;
        }
    }
    found
}

fn main() {
    let mut owner: Vec<char> = (0..PIECES).map(|p| NAMES[p % 6]).collect(); // every machine starts with 16 pieces

    for key in ["cart:mia", "cart:tom", "cart:ana"] {
        println!("{key} is in piece {} with copies on {:?}", piece(key), homes(&owner, piece(key)));
    }

    // G takes one piece in turn from each of the others
    for i in 0..PIECES / 7 {
        let giver = NAMES[i % 6];
        let mut p = i * 7;
        while owner[p % PIECES] != giver {
            p += 1;
        }
        owner[p % PIECES] = 'G';
    }
    let mut counts = BTreeMap::new();
    for name in owner {
        *counts.entry(name).or_insert(0) += 1;
    }
    println!("pieces now: {counts:?}");
    println!("the first copy moved for {:.0} percent of the keys", 100.0 * f64::from(counts[&'G']) / PIECES as f64);
}
