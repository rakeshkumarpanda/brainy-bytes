// 2.3 CDNs and the edge
// Assignment: Read the label like an edge server. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-cachecontrol.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

fn edge_ttl(header: &str) -> i32 {
    let header = header.to_lowercase();
    let words: HashMap<&str, &str> = header.split(',').map(|part| part.trim().split_once('=').unwrap_or((part.trim(), ""))).collect();
    if ["private", "no-store", "no-cache"].iter().any(|word| words.contains_key(word)) {
        return 0;
    }
    let seconds = words.get("s-maxage").or(words.get("max-age"));
    seconds.and_then(|text| text.parse().ok()).unwrap_or(0)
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
    match std::panic::catch_unwind(|| format!("{:?}", edge_ttl("public, max-age=10, s-maxage=60"))) {
        Ok(text) => report(r#"edge_ttl("public, max-age=10, s-maxage=60")"#, &text, r#"60"#),
        Err(_) => report(r#"edge_ttl("public, max-age=10, s-maxage=60")"#, "a panic", r#"60"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", edge_ttl("Max-Age=300"))) {
        Ok(text) => report(r#"edge_ttl("Max-Age=300")"#, &text, r#"300"#),
        Err(_) => report(r#"edge_ttl("Max-Age=300")"#, "a panic", r#"300"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", edge_ttl("private, max-age=600"))) {
        Ok(text) => report(r#"edge_ttl("private, max-age=600")"#, &text, r#"0"#),
        Err(_) => report(r#"edge_ttl("private, max-age=600")"#, "a panic", r#"0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", edge_ttl("max-age=60, no-cache"))) {
        Ok(text) => report(r#"edge_ttl("max-age=60, no-cache")"#, &text, r#"0"#),
        Err(_) => report(r#"edge_ttl("max-age=60, no-cache")"#, "a panic", r#"0"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", edge_ttl(""))) {
        Ok(text) => report(r#"edge_ttl("")"#, &text, r#"0"#),
        Err(_) => report(r#"edge_ttl("")"#, "a panic", r#"0"#),
    }
}
