// 2.7 Search and typeahead
// Program "quality" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 quality.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two versions of a search, one question, and pages that people have judged: 2 = just right, 1 = fine, 0 = wrong.
use std::collections::HashMap;

fn good(grades: &[u32]) -> f64 {
    grades.iter().filter(|&&g| g > 0).count() as f64
}

fn dcg(grades: &[u32]) -> f64 {
    // i starts at 0, and lower places count less
    grades.iter().enumerate().map(|(i, &g)| f64::from(g) / (i as f64 + 2.0).log2()).sum()
}

struct Judge {
    judged: HashMap<&'static str, u32>,
}

impl Judge {
    fn grades(&self, hits: &[&str]) -> Vec<u32> {
        hits.iter().map(|page| self.judged[page]).collect()
    }

    fn all(&self) -> Vec<u32> {
        self.judged.values().copied().collect()
    }

    fn precision(&self, hits: &[&str], k: usize) -> f64 {
        good(&self.grades(&hits[..k])) / k as f64
    }

    fn recall(&self, hits: &[&str], k: usize) -> f64 {
        good(&self.grades(&hits[..k])) / good(&self.all())
    }

    fn ndcg(&self, hits: &[&str], k: usize) -> f64 {
        let mut best = self.all();
        best.sort_by(|a, b| b.cmp(a));
        dcg(&self.grades(&hits[..k])) / dcg(&best[..k]) // 1 is a perfect order
    }
}

fn main() {
    let judge = Judge { judged: HashMap::from([("A", 2), ("B", 1), ("C", 0), ("D", 0), ("E", 2), ("F", 0)]) };
    for (name, hits) in [("old", ["C", "A", "D", "B", "F"]), ("new", ["A", "E", "C", "B", "D"])] {
        let (precision, recall, ndcg) = (judge.precision(&hits, 5), judge.recall(&hits, 5), judge.ndcg(&hits, 5));
        println!("{name} {hits:?} precision {precision:.2}  recall {recall:.2}  nDCG {ndcg:.3}");
    }
}
