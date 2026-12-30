// 2.2 Caching patterns and failures
// Assignment: Replay a day through LRU. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-lruhits.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::VecDeque;

fn lru_hits(reads: &str, size: usize) -> usize {
    if size == 0 {
        return 0;
    }
    let mut cache: VecDeque<char> = VecDeque::new(); // the oldest key is at the front
    let mut hits = 0;
    for key in reads.chars() {
        if let Some(at) = cache.iter().position(|&k| k == key) {
            hits += 1;
            cache.remove(at);
        } else if cache.len() == size {
            cache.pop_front();
        }
        cache.push_back(key); // used just now, so it stands at the back
    }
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
    match std::panic::catch_unwind(|| format!("{:?}", lru_hits("ABCADEA", 3))) {
        Ok(text) => report(r#"lru_hits("ABCADEA", 3)"#, &text, r#"2"#),
        Err(_) => report(r#"lru_hits("ABCADEA", 3)"#, "a panic", r#"2"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", lru_hits("AABABCDABEFAB", 3))) {
        Ok(text) => report(r#"lru_hits("AABABCDABEFAB", 3)"#, &text, r#"3"#),
        Err(_) => report(r#"lru_hits("AABABCDABEFAB", 3)"#, "a panic", r#"3"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", lru_hits("ABAB", 1))) {
        Ok(text) => report(r#"lru_hits("ABAB", 1)"#, &text, r#"0"#),
        Err(_) => report(r#"lru_hits("ABAB", 1)"#, "a panic", r#"0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", lru_hits("AAAA", 0))) {
        Ok(text) => report(r#"lru_hits("AAAA", 0)"#, &text, r#"0"#),
        Err(_) => report(r#"lru_hits("AAAA", 0)"#, "a panic", r#"0"#),
    }
}
