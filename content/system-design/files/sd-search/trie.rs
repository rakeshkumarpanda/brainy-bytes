// 2.7 Search and typeahead
// Program "trie" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 trie.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A trie for suggestions. Every node keeps the best three completions below it.
use std::cmp::Reverse;
use std::collections::HashMap;

#[derive(Default)]
struct Node {
    next: HashMap<char, Node>,
    best: Vec<(Reverse<u32>, String)>,
}

/// Adds a word and returns the number of new nodes.
fn add(root: &mut Node, word: &str, count: u32) -> usize {
    let mut node = root;
    let mut created = 0;
    for letter in word.chars() {
        node = node.next.entry(letter).or_insert_with(|| {
            created += 1;
            Node::default()
        });
        node.best.push((Reverse(count), word.to_string()));
        node.best.sort(); // most wanted first, then by name
        node.best.truncate(3);
    }
    created
}

fn suggest<'a>(root: &'a Node, prefix: &str) -> Vec<&'a str> {
    let mut node = root;
    for letter in prefix.chars() {
        match node.next.get(&letter) {
            Some(child) => node = child,
            None => return Vec::new(),
        }
    }
    node.best.iter().map(|(_, word)| word.as_str()).collect()
}

fn main() {
    let words = [("tea", 90), ("teapot", 60), ("teacher", 80), ("team", 95), ("ten", 40), ("toy", 70)];
    let mut root = Node::default();
    let mut nodes = 1;
    for (word, count) in words {
        nodes += add(&mut root, word, count);
    }
    let letters: usize = words.iter().map(|(word, _)| word.len()).sum();
    println!("letters in all words: {letters}  nodes: {nodes}");
    for prefix in ["t", "te", "tea", "teap", "x"] {
        println!("{prefix:5} {:?}", suggest(&root, prefix));
    }
}
