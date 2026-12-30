//== starter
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
    // your code here
    Chain(vec![])
}
//== solution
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
//== tests
may(&[("carl", "leads"), ("leads", "team"), ("team", "tea"), ("tea", "plan")], "carl", "plan")
may(&[("carl", "leads"), ("team", "tea"), ("tea", "plan")], "carl", "plan")
may(&[("a", "g"), ("g", "h"), ("h", "g"), ("h", "d")], "a", "d")
may(&[("a", "z"), ("a", "b"), ("z", "d"), ("b", "d")], "a", "d")
may(&[("a", "b"), ("b", "c"), ("c", "d"), ("a", "z"), ("z", "d")], "a", "d")
may(&[("g", "h"), ("h", "g")], "a", "g")
