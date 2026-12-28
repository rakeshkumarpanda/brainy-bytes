//== starter
fn search(pages: &[&str], question: &str, k1: f64, b: f64) -> Vec<(usize, f64)> {
    // your code here. (score * 1000.0).round() / 1000.0 leaves 3 digits, and total_cmp compares two floats
    vec![(99, 0.0)]
}
//== solution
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
//== tests
search(&["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot", 1.2, 0.75)
search(&["a b", "a b"], "b b", 1.2, 0.75)
search(&["a a a", "a b c"], "a", 0.0, 0.75)
search(&["x y"], "z", 1.2, 0.75)
search(&[], "red", 1.2, 0.75)
