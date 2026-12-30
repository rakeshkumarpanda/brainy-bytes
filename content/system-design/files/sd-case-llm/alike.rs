// 8.12 Design an LLM gateway and the path to the GPU
// Program "alike" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 alike.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A cache that also answers questions which only look alike. The vectors are word counts, a real one uses a model for them.
use std::collections::HashMap;

fn count(text: &str) -> HashMap<String, u32> {
    let mut words = HashMap::new();
    for word in text.to_lowercase().split_whitespace() {
        *words.entry(word.to_string()).or_insert(0) += 1;
    }
    words
}

fn size(words: &HashMap<String, u32>) -> f64 {
    let sum: u32 = words.values().map(|n| n * n).sum();
    f64::from(sum).sqrt()
}

/// Gives 1 for the same words and 0 for nothing in common.
fn alike(a: &str, b: &str) -> f64 {
    let (x, y) = (count(a), count(b));
    let both: u32 = x.iter().map(|(word, n)| n * y.get(word).unwrap_or(&0)).sum();
    f64::from(both) / (size(&x) * size(&y))
}

fn main() {
    let stored = "how can i cancel my order from monday";
    for asked in [
        "how can i cancel my order from monday",
        "how can i cancel the order from monday",
        "how can i cancel my order from friday",
        "how can i change my order from monday",
        "i want to stop a delivery that i bought",
    ] {
        println!("{:.2}  {asked}", alike(stored, asked));
    }
}
