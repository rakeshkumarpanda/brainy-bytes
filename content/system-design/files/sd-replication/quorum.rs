// 3.5 Replication
// Program "quorum" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 quorum.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Every possible group of writers against every possible group of readers. How many pairs have no member in common?

/// All groups of this size from the numbers from, from + 1, ... n - 1.
fn combinations(from: usize, n: usize, size: usize) -> Vec<Vec<usize>> {
    if size == 0 {
        return vec![vec![]];
    }
    let mut groups = Vec::new();
    for first in from..n {
        for rest in combinations(first + 1, n, size - 1) {
            groups.push([vec![first], rest].concat());
        }
    }
    groups
}

/// How many pairs of a write group and a read group have no member in common?
fn groups(n: usize, w: usize, r: usize) -> (u32, u32) {
    let (mut apart, mut total) = (0, 0);
    for wrote in combinations(0, n, w) {
        for asked in combinations(0, n, r) {
            total += 1;
            if !asked.iter().any(|copy| wrote.contains(copy)) {
                apart += 1;
            }
        }
    }
    (apart, total)
}

fn main() {
    println!(" N W R   pairs without a common copy   down copies that writing / reading survives");
    for (n, w, r) in [(3, 1, 1), (3, 2, 1), (3, 2, 2), (3, 3, 1), (5, 3, 2), (5, 3, 3)] {
        let (apart, total) = groups(n, w, r);
        let percent = 100.0 * apart as f64 / total as f64;
        println!(" {n} {w} {r}   {apart:3} of {total:3} = {percent:3.0}%                {} / {}", n - w, n - r);
    }

    // a majority read when the write reached only one copy before the writer crashed
    println!();
    let versions = [2, 1, 1];
    for asked in combinations(0, 3, 2) {
        let names: Vec<_> = asked.iter().map(|i| i + 1).collect();
        let newest = asked.iter().map(|&i| versions[i]).max().unwrap_or(0);
        println!("asked copies {names:?} -> version {newest}");
    }
}
