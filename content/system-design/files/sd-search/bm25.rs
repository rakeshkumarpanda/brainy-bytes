// 2.7 Search and typeahead
// Program "bm25" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 bm25.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// BM25 by hand: four tiny pages and the question "red teapot".
use std::collections::HashMap;

fn main() {
    let pages = [
        ("A", "red teapot"),
        ("B", "teapot with red lid and cup"),
        ("C", "red red red scarf"),
        ("D", "green tea for two"),
    ];
    let question = ["red", "teapot"];
    let (k1, b) = (1.2, 0.75);

    let texts = pages.map(|(name, text)| (name, text.split(' ').collect::<Vec<_>>()));
    let total = texts.len();
    let average = texts.iter().map(|(_, words)| words.len()).sum::<usize>() as f64 / total as f64;

    let mut idf: HashMap<&str, f64> = HashMap::new();
    for word in question {
        let n = texts.iter().filter(|(_, words)| words.contains(&word)).count(); // pages that contain the word
        let weight = (1.0 + ((total - n) as f64 + 0.5) / (n as f64 + 0.5)).ln();
        idf.insert(word, weight);
        println!("{word:7} in {n} of {total} pages, weight {weight:.4}");
    }

    for (name, words) in &texts {
        let size = 1.0 - b + b * words.len() as f64 / average; // 1 for a page of average length
        let mut score = 0.0;
        let mut parts = Vec::new();
        for word in question {
            let f = words.iter().filter(|&&w| w == word).count() as f64;
            let part = idf[word] * f * (k1 + 1.0) / (f + k1 * size);
            parts.push((part * 1000.0).round() / 1000.0);
            score += part;
        }
        println!("{name}: length {}, size factor {size:.3}, parts {parts:?}, score {score:.3}", words.len());
    }
}
