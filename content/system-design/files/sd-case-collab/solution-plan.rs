// 8.4 Collaborative editing and offline sync
// Assignment: What to do with each file. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-plan.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

type Files = BTreeMap<&'static str, u32>; // file name -> version

// The tests make their maps with this short function.
fn files<const N: usize>(pairs: [(&'static str, u32); N]) -> Files {
    pairs.into()
}

/// Returns texts such as "a: download". Begin with the files of the laptop, and go on with those that only the server has.
fn plan(agreed: &Files, laptop: &Files, server: &Files) -> Vec<String> {
    let only_there = server.keys().filter(|name| !laptop.contains_key(*name));
    let action = |name: &&'static str| {
        let (a, l, s) = (agreed.get(name), laptop.get(name), server.get(name));
        let todo = match (l, s) {
            _ if l == s => return None,
            (_, None) if l == a => "delete here",
            (None, _) if s == a => "delete there",
            (_, Some(_)) if l == a => "download",
            (Some(_), _) if s == a => "upload",
            (None, _) => "download",
            (_, None) => "upload",
            _ => "keep both",
        };
        Some(format!("{name}: {todo}"))
    };
    laptop.keys().chain(only_there).filter_map(action).collect()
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
    match std::panic::catch_unwind(|| format!("{:?}", plan(&files([("a", 1)]), &files([("a", 1)]), &files([("a", 2)])))) {
        Ok(text) => report(r#"plan(&files([("a", 1)]), &files([("a", 1)]), &files([("a", 2)]))"#, &text, r#"["a: download"]"#),
        Err(_) => report(r#"plan(&files([("a", 1)]), &files([("a", 1)]), &files([("a", 2)]))"#, "a panic", r#"["a: download"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&files([("a", 1), ("b", 1)]), &files([("a", 1)]), &files([("b", 1)])))) {
        Ok(text) => report(r#"plan(&files([("a", 1), ("b", 1)]), &files([("a", 1)]), &files([("b", 1)]))"#, &text, r#"["a: delete here", "b: delete there"]"#),
        Err(_) => report(r#"plan(&files([("a", 1), ("b", 1)]), &files([("a", 1)]), &files([("b", 1)]))"#, "a panic", r#"["a: delete here", "b: delete there"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&files([]), &files([("n", 1)]), &files([("m", 1)])))) {
        Ok(text) => report(r#"plan(&files([]), &files([("n", 1)]), &files([("m", 1)]))"#, &text, r#"["n: upload", "m: download"]"#),
        Err(_) => report(r#"plan(&files([]), &files([("n", 1)]), &files([("m", 1)]))"#, "a panic", r#"["n: upload", "m: download"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&files([("p", 1)]), &files([("p", 2)]), &files([("p", 3)])))) {
        Ok(text) => report(r#"plan(&files([("p", 1)]), &files([("p", 2)]), &files([("p", 3)]))"#, &text, r#"["p: keep both"]"#),
        Err(_) => report(r#"plan(&files([("p", 1)]), &files([("p", 2)]), &files([("p", 3)]))"#, "a panic", r#"["p: keep both"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&files([("p", 1), ("q", 1)]), &files([("p", 2)]), &files([("q", 2)])))) {
        Ok(text) => report(r#"plan(&files([("p", 1), ("q", 1)]), &files([("p", 2)]), &files([("q", 2)]))"#, &text, r#"["p: upload", "q: download"]"#),
        Err(_) => report(r#"plan(&files([("p", 1), ("q", 1)]), &files([("p", 2)]), &files([("q", 2)]))"#, "a panic", r#"["p: upload", "q: download"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", plan(&files([("s", 1)]), &files([("s", 5)]), &files([("s", 5)])))) {
        Ok(text) => report(r#"plan(&files([("s", 1)]), &files([("s", 5)]), &files([("s", 5)]))"#, &text, r#"[]"#),
        Err(_) => report(r#"plan(&files([("s", 1)]), &files([("s", 5)]), &files([("s", 5)]))"#, "a panic", r#"[]"#),
    }
}
