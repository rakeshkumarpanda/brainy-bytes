// 4.1 Command line tools
// Example "minigrep" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::env;
use std::io::{self, BufRead};

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let ignore_case = args.iter().any(|a| a == "-i");
    let query = args.iter().find(|a| !a.starts_with('-')).expect("give a word to search for");
    let needle = if ignore_case { query.to_lowercase() } else { query.clone() };
    let mut found = 0;
    for line in io::stdin().lock().lines() {     // read whatever is piped in
        let line = line.unwrap();
        let hay = if ignore_case { line.to_lowercase() } else { line.clone() };
        if hay.contains(&needle) {
            println!("{line}");
            found += 1;
        }
    }
    eprintln!("{found} matching lines");         // counts go to stderr, results to stdout
}
