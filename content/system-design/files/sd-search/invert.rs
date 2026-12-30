// 2.7 Search and typeahead
// Program "invert" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 invert.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Build an inverted index from five tiny pages, then answer a question with two words.
use std::cmp::Ordering;
use std::collections::{BTreeMap, BTreeSet};

const STOP: [&str; 4] = ["the", "and", "a", "with"];

fn words(text: &str) -> Vec<String> {
    let text = text.to_lowercase();
    text.split(|c: char| !c.is_ascii_lowercase()) // small letters, no commas
        .filter(|word| !word.is_empty() && !STOP.contains(word))
        .map(|word| word.strip_suffix('s').unwrap_or(word).to_string())
        .collect()
}

fn both(a: &[u32], b: &[u32]) -> (Vec<u32>, u32) {
    let (mut i, mut j, mut steps) = (0, 0, 0);
    let mut found = Vec::new();
    while i < a.len() && j < b.len() {
        steps += 1;
        match a[i].cmp(&b[j]) {
            Ordering::Equal => {
                found.push(a[i]);
                i += 1;
                j += 1;
            }
            Ordering::Less => i += 1, // the smaller number cannot be in the other list
            Ordering::Greater => j += 1,
        }
    }
    (found, steps)
}

fn main() {
    let pages = [
        (1, "The red teapot"),
        (2, "Teapots and cups"),
        (3, "A red scarf, very red"),
        (4, "Cup with a red lid"),
        (5, "Two small red teapots"),
    ];
    let mut index: BTreeMap<String, Vec<u32>> = BTreeMap::new();
    for (number, text) in pages {
        for word in words(text).into_iter().collect::<BTreeSet<_>>() {
            index.entry(word).or_default().push(number); // pages come in order, so every list is sorted
        }
    }
    for (word, list) in &index {
        println!("{word:7} {list:?}");
    }

    let question = words("Red Teapots");
    let (first, second) = (&question[0], &question[1]);
    let (found, steps) = both(&index[first], &index[second]);
    println!("question: {first} + {second} -> pages, steps: {found:?} {steps}");
}
