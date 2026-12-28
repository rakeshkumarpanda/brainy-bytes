//@note A HashMap with a number for each word does the job of the Counter in the Python version.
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
    //@ A word that is missing on the other side counts as 0.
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
