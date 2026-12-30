// 7.3 Changing code and settings safely
// Program "flags" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// Who gets the new checkout? The same person must get the same answer each time, on every server.
use sha2::{Digest, Sha256};
use std::collections::HashSet;

/// A number from 0 to 99 that never changes.
fn bucket(flag: &str, user: &str) -> u32 {
    let hash = Sha256::digest(format!("{flag}:{user}"));
    hash.iter().fold(0, |rest, &digit| (rest * 256 + u32::from(digit)) % 100)
}

fn is_on(flag: &str, user: &str, percent: u32) -> bool {
    bucket(flag, user) < percent
}

fn main() {
    let users: Vec<String> = (1..=2000).map(|i| format!("u{i}")).collect();
    let few: Vec<String> = users[..5].iter().map(|u| format!("{u}: {}", bucket("new-checkout", u))).collect();
    println!("buckets for new-checkout: {{{}}}", few.join(", "));

    let group = |flag, percent| -> HashSet<&String> { users.iter().filter(|u| is_on(flag, u, percent)).collect() };
    let mut before = HashSet::new();
    for percent in [1, 5, 25, 100, 0] {
        let now = group("new-checkout", percent);
        let lost = before.difference(&now).count();
        println!("{percent:3} percent: {:4} users on, {lost:4} of the earlier ones lost it", now.len());
        before = now;
    }

    let a = group("new-checkout", 5);
    let b = group("new-search", 5);
    println!("in both 5 percent groups, name of the flag in the hash: {}", a.intersection(&b).count());
    let c = group("", 5);
    let d = group("", 5);
    println!("in both 5 percent groups, only the user in the hash   : {}", c.intersection(&d).count());
}
