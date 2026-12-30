// 2.7 Search and typeahead
// Assignment: Write BM25 and sort the pages. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-bmtask.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashSet;

fn search(pages: &[&str], question: &str, k1: f64, b: f64) -> Vec<(usize, f64)> {
    let texts: Vec<Vec<&str>> = pages.iter().map(|page| page.split(' ').collect()).collect();
    let total = texts.len() as f64;
    let average = texts.iter().map(Vec::len).sum::<usize>() as f64 / total;
    let mut scores = vec![0.0; texts.len()];
    // a set, so every word counts once
    for word in question.split(' ').collect::<HashSet<_>>() {
        let n = texts.iter().filter(|text| text.contains(&word)).count() as f64;
        let idf = (1.0 + (total - n + 0.5) / (n + 0.5)).ln();
        for (score, text) in scores.iter_mut().zip(&texts) {
            let f = text.iter().filter(|&&w| w == word).count() as f64;
            let size = 1.0 - b + b * text.len() as f64 / average;
            if f > 0.0 {
                *score += idf * f * (k1 + 1.0) / (f + k1 * size);
            }
        }
    }
    let rounded = scores.iter().map(|score| (score * 1000.0).round() / 1000.0);
    let mut hits: Vec<(usize, f64)> = rounded.enumerate().filter(|(_, score)| *score > 0.0).collect();
    hits.sort_by(|x, y| y.1.total_cmp(&x.1).then(x.0.cmp(&y.0)));
    hits
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", search(&["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot", 1.2, 0.75))) {
        Ok(text) => report(r#"search(&["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot", 1.2, 0.75)"#, &text, r#"[(0, 1.32), (1, 0.872), (2, 0.56)]"#),
        Err(_) => report(r#"search(&["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot", 1.2, 0.75)"#, "a panic", r#"[(0, 1.32), (1, 0.872), (2, 0.56)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", search(&["a b", "a b"], "b b", 1.2, 0.75))) {
        Ok(text) => report(r#"search(&["a b", "a b"], "b b", 1.2, 0.75)"#, &text, r#"[(0, 0.182), (1, 0.182)]"#),
        Err(_) => report(r#"search(&["a b", "a b"], "b b", 1.2, 0.75)"#, "a panic", r#"[(0, 0.182), (1, 0.182)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", search(&["a a a", "a b c"], "a", 0.0, 0.75))) {
        Ok(text) => report(r#"search(&["a a a", "a b c"], "a", 0.0, 0.75)"#, &text, r#"[(0, 0.182), (1, 0.182)]"#),
        Err(_) => report(r#"search(&["a a a", "a b c"], "a", 0.0, 0.75)"#, "a panic", r#"[(0, 0.182), (1, 0.182)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", search(&["x y"], "z", 1.2, 0.75))) {
        Ok(text) => report(r#"search(&["x y"], "z", 1.2, 0.75)"#, &text, r#"[]"#),
        Err(_) => report(r#"search(&["x y"], "z", 1.2, 0.75)"#, "a panic", r#"[]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", search(&[], "red", 1.2, 0.75))) {
        Ok(text) => report(r#"search(&[], "red", 1.2, 0.75)"#, &text, r#"[]"#),
        Err(_) => report(r#"search(&[], "red", 1.2, 0.75)"#, "a panic", r#"[]"#),
    }
}
