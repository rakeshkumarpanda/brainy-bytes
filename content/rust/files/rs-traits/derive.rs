// 2.3 Traits: shared behaviour
// Example "derive" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::collections::HashSet;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord, Default)]
struct Version {
    major: u32,
    minor: u32,
    patch: u32,
}

fn main() {
    let a = Version { major: 1, minor: 99, patch: 0 };
    let b = Version { major: 1, minor: 100, patch: 1 };
    let c = a;                                    // Copy: a is still usable
    println!("{a:?} == {c:?}? {}", a == c);       // PartialEq
    println!("a < b? {}", a < b);                 // PartialOrd compares fields in order
    let mut all = vec![b, a, Version::default()];
    all.sort();                                   // Ord
    println!("{all:?}");
    let set: HashSet<Version> = all.into_iter().collect();   // Hash + Eq
    println!("{} unique versions", set.len());
}
