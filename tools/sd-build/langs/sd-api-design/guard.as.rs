//== starter
/// The fields are pairs. In a request the second part says whether the field is required, in an answer it is the type.
struct Contract {
    request: &'static [(&'static str, bool)],
    answer: &'static [(&'static str, &'static str)],
}

fn breaks(old: &Contract, new: &Contract) -> Vec<&'static str> {
    // your code here
    vec!["?"]
}
//== solution
use std::collections::BTreeSet;

/// The fields are pairs. In a request the second part says whether the field is required, in an answer it is the type.
struct Contract {
    request: &'static [(&'static str, bool)],
    answer: &'static [(&'static str, &'static str)],
}

fn breaks(old: &Contract, new: &Contract) -> Vec<&'static str> {
    let mut bad = BTreeSet::new(); // keeps the names sorted and each name once
    for &(field, needed) in new.request {
        if needed && !old.request.contains(&(field, true)) {
            bad.insert(field);
        }
    }
    for promise in old.answer {
        if !new.answer.contains(promise) {
            bad.insert(promise.0);
        }
    }
    bad.into_iter().collect()
}
//== tests
breaks(&Contract { request: &[("a", true)], answer: &[("x", "int")] }, &Contract { request: &[("a", true)], answer: &[("x", "int"), ("y", "int")] })
breaks(&Contract { request: &[("a", true)], answer: &[("x", "int")] }, &Contract { request: &[("a", true), ("b", true), ("c", false)], answer: &[("x", "text")] })
breaks(&Contract { request: &[("a", false)], answer: &[("x", "int"), ("z", "int")] }, &Contract { request: &[("a", true)], answer: &[("x", "int")] })
breaks(&Contract { request: &[("a", true)], answer: &[] }, &Contract { request: &[], answer: &[] })
breaks(&Contract { request: &[], answer: &[("n", "int")] }, &Contract { request: &[("n", true)], answer: &[] })
