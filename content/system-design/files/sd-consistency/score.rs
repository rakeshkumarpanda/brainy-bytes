// 4.3 Consistency: what readers may expect
// Program "score" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 score.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The score of one football match, written goal by goal. Which answers may a reader get, and from which guarantee?
use std::collections::BTreeSet;

type Score = (u32, u32);

fn join(scores: &[Score], between: &str) -> String {
    scores.iter().map(|(home, away)| format!("{home}:{away}")).collect::<Vec<_>>().join(between)
}

fn main() {
    let goals = ["home", "away", "home", "home", "away"];
    let (mut home, mut away) = (0, 0);
    let mut history = vec![(home, away)];
    for team in goals {
        if team == "home" { home += 1 } else { away += 1 }
        history.push((home, away));
    }
    println!("the true history: {}", join(&history, "  "));

    let now = history.len() - 1;
    let seen = 4; // this reader has already seen the state after goal 4
    let homes: BTreeSet<u32> = history.iter().map(|s| s.0).collect();
    let aways: BTreeSet<u32> = history.iter().map(|s| s.1).collect();
    let any_mix: Vec<Score> = homes.iter().flat_map(|&h| aways.iter().map(move |&a| (h, a))).collect();

    let allowed = [
        ("strong", &history[now..]),
        ("at most 2 behind", &history[now - 2..]),
        ("monotonic", &history[seen..]),
        ("prefix", &history[..]),
        ("eventual", &any_mix[..]),
    ];
    for (name, scores) in allowed {
        println!("{name:17} {:2} possible: {}", scores.len(), join(scores, " "));
    }
    let never: Vec<Score> = any_mix.iter().copied().filter(|s| !history.contains(s)).collect();
    println!("scores that never existed: {}", join(&never, " "));
}
