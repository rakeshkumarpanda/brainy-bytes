// 5.5 Rust careers and the road ahead
// Example "issues" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug)]
struct Issue {
    number: u32,
    title: &'static str,
    labels: Vec<&'static str>,
    comments: u32,
}

fn main() {
    let issues = vec![
        Issue { number: 4121, title: "Typo in the README", labels: vec!["good first issue", "docs"], comments: 0 },
        Issue { number: 4130, title: "Rewrite the parser", labels: vec!["hard"], comments: 12 },
        Issue { number: 4152, title: "Better error for an empty file", labels: vec!["good first issue", "E-easy"], comments: 1 },
        Issue { number: 4160, title: "Add a --json flag", labels: vec!["good first issue"], comments: 9 },
    ];

    // a good first contribution: labelled for newcomers, and not already crowded
    let mut picks: Vec<&Issue> = issues
        .iter()
        .filter(|i| i.labels.contains(&"good first issue") && i.comments < 5)
        .collect();
    picks.sort_by_key(|i| i.comments);
    for i in picks {
        let word = if i.comments == 1 { "comment" } else { "comments" };
        println!("#{} {} ({} {word})", i.number, i.title, i.comments);
    }
}
