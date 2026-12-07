// 1.5 Collections: Vec, String and HashMap
// Example "map" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::collections::HashMap;

fn main() {
    let mut scores = HashMap::new();
    scores.insert(String::from("Blue"), 10);
    scores.insert(String::from("Yellow"), 50);

    let team = String::from("Blue");
    let score = scores.get(&team).copied().unwrap_or(0);
    println!("Blue has {score}");

    scores.insert(String::from("Blue"), 25);           // overwrite
    scores.entry(String::from("Red")).or_insert(5);    // insert only if missing
    scores.entry(String::from("Blue")).or_insert(99);  // Blue exists, nothing changes

    let mut teams: Vec<_> = scores.iter().collect();
    teams.sort();                                      // HashMap order is random, so sort to print
    println!("{teams:?}");

    let text = "the cat and the hat and the bat";
    let mut count = HashMap::new();
    for word in text.split_whitespace() {
        *count.entry(word).or_insert(0) += 1;
    }
    let mut words: Vec<_> = count.into_iter().collect();
    words.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    println!("{words:?}");
}
