//== starter
use std::collections::HashMap;

type Clock = HashMap<&'static str, u32>;

fn relation(a: &Clock, b: &Clock) -> &'static str {
    // your code here
    "equal"
}

fn keep(versions: &[(Clock, &'static str)]) -> Vec<&'static str> {
    // your code here
    versions.iter().map(|(_, value)| *value).collect()
}
//== solution
use std::collections::HashMap;

type Clock = HashMap<&'static str, u32>;

/// No number of a is larger than the one of b. A name that is not in b counts as 0.
fn at_most(a: &Clock, b: &Clock) -> bool {
    a.iter().all(|(name, n)| n <= b.get(name).unwrap_or(&0))
}

fn relation(a: &Clock, b: &Clock) -> &'static str {
    match (at_most(a, b), at_most(b, a)) {
        (true, true) => "equal",
        (true, false) => "before",
        (false, true) => "after",
        (false, false) => "concurrent",
    }
}

fn keep(versions: &[(Clock, &'static str)]) -> Vec<&'static str> {
    let mut good = vec![];
    for (i, (clock, value)) in versions.iter().enumerate() {
        let older = versions.iter().any(|(other, _)| relation(clock, other) == "before");
        let twin = versions[..i].iter().any(|(other, _)| relation(clock, other) == "equal");
        if !older && !twin {
            good.push(*value);
        }
    }
    good
}
//== tests
relation(&Clock::from([("p", 1)]), &Clock::from([("p", 2)]))
relation(&Clock::from([("p", 2)]), &Clock::from([("p", 1), ("l", 1)]))
relation(&Clock::from([("p", 1), ("l", 0)]), &Clock::from([("p", 1)]))
keep(&[(Clock::from([("p", 1)]), "milk"), (Clock::from([("p", 2)]), "tea"), (Clock::from([("p", 1), ("l", 1)]), "rice")])
keep(&[(Clock::from([("p", 2), ("l", 1)]), "all"), (Clock::from([("p", 2)]), "tea"), (Clock::from([("p", 1), ("l", 1)]), "rice")])
keep(&[(Clock::from([("p", 1)]), "a"), (Clock::from([("p", 1)]), "b")])
