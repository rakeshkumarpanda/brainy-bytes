//== starter
use std::collections::BTreeMap;

type Files = BTreeMap<&'static str, u32>; // file name -> version

// The tests make their maps with this short function.
fn files<const N: usize>(pairs: [(&'static str, u32); N]) -> Files {
    pairs.into()
}

/// Returns texts such as "a: download". Begin with the files of the laptop, and go on with those that only the server has.
fn plan(agreed: &Files, laptop: &Files, server: &Files) -> Vec<String> {
    // your code here. laptop.get("x") is None if there is no file x
    vec!["?".to_string()]
}
//== solution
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
//== tests
plan(&files([("a", 1)]), &files([("a", 1)]), &files([("a", 2)]))
plan(&files([("a", 1), ("b", 1)]), &files([("a", 1)]), &files([("b", 1)]))
plan(&files([]), &files([("n", 1)]), &files([("m", 1)]))
plan(&files([("p", 1)]), &files([("p", 2)]), &files([("p", 3)]))
plan(&files([("p", 1), ("q", 1)]), &files([("p", 2)]), &files([("q", 2)]))
plan(&files([("s", 1)]), &files([("s", 5)]), &files([("s", 5)]))
