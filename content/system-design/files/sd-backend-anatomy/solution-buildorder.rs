// 6.6 Anatomy of a production service
// Assignment: In which order are the parts built. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-buildorder.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::{BTreeSet, HashMap};
use std::fmt;

/// The result: the parts in their order, or Circle.
enum Answer {
    Order(Vec<&'static str>),
    Circle,
}
use Answer::{Circle, Order};

impl fmt::Debug for Answer {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Order(parts) => write!(f, "{parts:?}"),
            Circle => write!(f, "None"),
        }
    }
}

/// The needs are pairs of a part and the list of parts it needs.
fn build_order(needs: &[(&'static str, &[&'static str])]) -> Answer {
    let needs: HashMap<_, _> = needs.iter().copied().collect();
    let mut left: BTreeSet<_> = needs.keys().copied().chain(needs.values().copied().flatten().copied()).collect(); // in alphabetical order
    let mut done = vec![];
    while !left.is_empty() {
        let ready = |part: &str| needs.get(part).is_none_or(|list| list.iter().all(|need| done.contains(need)));
        let Some(next) = left.iter().copied().find(|part| ready(part)) else { return Circle };
        left.remove(next);
        done.push(next);
    }
    Order(done)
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
    match std::panic::catch_unwind(|| format!("{:?}", build_order(&[("service", &["repo", "clock"]), ("repo", &["pool"]), ("pool", &["config"])]))) {
        Ok(text) => report(r#"build_order(&[("service", &["repo", "clock"]), ("repo", &["pool"]), ("pool", &["config"])])"#, &text, r#"["clock", "config", "pool", "repo", "service"]"#),
        Err(_) => report(r#"build_order(&[("service", &["repo", "clock"]), ("repo", &["pool"]), ("pool", &["config"])])"#, "a panic", r#"["clock", "config", "pool", "repo", "service"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", build_order(&[("orders", &["invoices"]), ("invoices", &["orders"])]))) {
        Ok(text) => report(r#"build_order(&[("orders", &["invoices"]), ("invoices", &["orders"])])"#, &text, r#"None"#),
        Err(_) => report(r#"build_order(&[("orders", &["invoices"]), ("invoices", &["orders"])])"#, "a panic", r#"None"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", build_order(&[("web", &["orders"]), ("admin", &["orders"]), ("orders", &[])]))) {
        Ok(text) => report(r#"build_order(&[("web", &["orders"]), ("admin", &["orders"]), ("orders", &[])])"#, &text, r#"["orders", "admin", "web"]"#),
        Err(_) => report(r#"build_order(&[("web", &["orders"]), ("admin", &["orders"]), ("orders", &[])])"#, "a panic", r#"["orders", "admin", "web"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", build_order(&[]))) {
        Ok(text) => report(r#"build_order(&[])"#, &text, r#"[]"#),
        Err(_) => report(r#"build_order(&[])"#, "a panic", r#"[]"#),
    }
}
