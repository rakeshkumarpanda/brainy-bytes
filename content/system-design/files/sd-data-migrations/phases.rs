// 7.4 Changing data while the system runs
// Program "phases" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 phases.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Four versions of a program share one table. Which of them may run side by side, and how far back can we go?
use std::collections::HashMap;

struct Version {
    name: &'static str,
    reads: &'static str,
    writes: &'static [&'static str],
}

impl Version {
    fn short(&self) -> &str {
        &self.name[..2]
    }
}

/// A row is written by one version and read by another: is the value missing?
fn missing(writer: &Version, reader: &Version) -> bool {
    let row: HashMap<_, _> = writer.writes.iter().map(|column| (*column, "Asha")).collect();
    !row.contains_key(reader.reads)
}

fn main() {
    let versions = [
        Version { name: "v1 knows only name     ", reads: "name", writes: &["name"] },
        Version { name: "v2 writes both         ", reads: "name", writes: &["name", "full"] },
        Version { name: "v3 reads the new one   ", reads: "full", writes: &["name", "full"] },
        Version { name: "v4 forgets the old one ", reads: "full", writes: &["full"] },
    ];

    println!("may both run at the same time?");
    for (i, j) in [(0, 1), (1, 2), (2, 3), (0, 2), (0, 3), (1, 3)] {
        let (a, b) = (&versions[i], &versions[j]);
        let bad = missing(a, b) || missing(b, a);
        println!("  {} with {}: {}", a.short(), b.short(), if bad { "no, a value would be missing" } else { "yes" });
    }

    println!("the version on the left has written rows. Who can still read them?");
    for w in &versions {
        let words = versions.each_ref().map(|r| format!("{} {}", r.short(), if missing(w, r) { "no " } else { "yes" }));
        println!("  {} {}", w.name, words.join(" "));
    }
}
