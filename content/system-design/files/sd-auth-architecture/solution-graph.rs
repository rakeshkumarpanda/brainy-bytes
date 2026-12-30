// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: Is there a path?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-graph.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashSet;
use std::fmt;

/// The result: a chain of names, or NoWay.
enum Answer<'a> {
    Chain(Vec<&'a str>),
    NoWay,
}
use Answer::{Chain, NoWay};

impl fmt::Debug for Answer<'_> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Chain(names) => write!(f, "{names:?}"),
            NoWay => write!(f, "None"),
        }
    }
}

fn may<'a>(facts: &[(&'a str, &'a str)], person: &'a str, thing: &str) -> Answer<'a> {
    let mut facts = facts.to_vec();
    facts.sort();
    let mut chains = vec![vec![person]]; // in alphabetical order on every level
    let mut seen = HashSet::from([person]);
    while !chains.is_empty() {
        let mut longer = vec![];
        for chain in &chains {
            for &(who, what) in &facts {
                if chain.last() != Some(&who) || !seen.insert(what) {
                    continue;
                }
                let mut next = chain.clone();
                next.push(what);
                if what == thing {
                    return Chain(next);
                }
                longer.push(next);
            }
        }
        chains = longer;
    }
    NoWay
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
    match std::panic::catch_unwind(|| format!("{:?}", may(&[("carl", "leads"), ("leads", "team"), ("team", "tea"), ("tea", "plan")], "carl", "plan"))) {
        Ok(text) => report(r#"may(&[("carl", "leads"), ("leads", "team"), ("team", "tea"), ("tea", "plan")], "carl", "plan")"#, &text, r#"["carl", "leads", "team", "tea", "plan"]"#),
        Err(_) => report(r#"may(&[("carl", "leads"), ("leads", "team"), ("team", "tea"), ("tea", "plan")], "carl", "plan")"#, "a panic", r#"["carl", "leads", "team", "tea", "plan"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", may(&[("carl", "leads"), ("team", "tea"), ("tea", "plan")], "carl", "plan"))) {
        Ok(text) => report(r#"may(&[("carl", "leads"), ("team", "tea"), ("tea", "plan")], "carl", "plan")"#, &text, r#"None"#),
        Err(_) => report(r#"may(&[("carl", "leads"), ("team", "tea"), ("tea", "plan")], "carl", "plan")"#, "a panic", r#"None"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", may(&[("a", "g"), ("g", "h"), ("h", "g"), ("h", "d")], "a", "d"))) {
        Ok(text) => report(r#"may(&[("a", "g"), ("g", "h"), ("h", "g"), ("h", "d")], "a", "d")"#, &text, r#"["a", "g", "h", "d"]"#),
        Err(_) => report(r#"may(&[("a", "g"), ("g", "h"), ("h", "g"), ("h", "d")], "a", "d")"#, "a panic", r#"["a", "g", "h", "d"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", may(&[("a", "z"), ("a", "b"), ("z", "d"), ("b", "d")], "a", "d"))) {
        Ok(text) => report(r#"may(&[("a", "z"), ("a", "b"), ("z", "d"), ("b", "d")], "a", "d")"#, &text, r#"["a", "b", "d"]"#),
        Err(_) => report(r#"may(&[("a", "z"), ("a", "b"), ("z", "d"), ("b", "d")], "a", "d")"#, "a panic", r#"["a", "b", "d"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", may(&[("a", "b"), ("b", "c"), ("c", "d"), ("a", "z"), ("z", "d")], "a", "d"))) {
        Ok(text) => report(r#"may(&[("a", "b"), ("b", "c"), ("c", "d"), ("a", "z"), ("z", "d")], "a", "d")"#, &text, r#"["a", "z", "d"]"#),
        Err(_) => report(r#"may(&[("a", "b"), ("b", "c"), ("c", "d"), ("a", "z"), ("z", "d")], "a", "d")"#, "a panic", r#"["a", "z", "d"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", may(&[("g", "h"), ("h", "g")], "a", "g"))) {
        Ok(text) => report(r#"may(&[("g", "h"), ("h", "g")], "a", "g")"#, &text, r#"None"#),
        Err(_) => report(r#"may(&[("g", "h"), ("h", "g")], "a", "g")"#, "a panic", r#"None"#),
    }
}
