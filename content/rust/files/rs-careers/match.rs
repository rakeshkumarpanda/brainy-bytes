// 5.5 Rust careers and the road ahead
// Example "match" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::collections::{BTreeSet, HashMap};

fn main() {
    // skills asked for in three typical job posts
    let roles: HashMap<&str, Vec<&str>> = HashMap::from([
        ("Backend", vec!["ownership", "traits", "async", "tokio", "axum", "sql", "testing"]),
        ("Embedded", vec!["ownership", "traits", "no_std", "unsafe", "embassy", "testing"]),
        ("CLI tools", vec!["ownership", "traits", "clap", "serde", "testing"]),
    ]);
    let mine: BTreeSet<&str> = ["ownership", "traits", "testing", "serde", "clap", "async"].into();

    let mut names: Vec<&&str> = roles.keys().collect();
    names.sort();
    for name in names {
        let need = &roles[*name];
        let have = need.iter().filter(|s| mine.contains(*s)).count();
        let missing: Vec<&str> = need.iter().copied().filter(|s| !mine.contains(s)).collect();
        println!("{name:<10} {:>3}% ready, still to learn: {missing:?}", have * 100 / need.len());
    }
}
