//== starter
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
    // your code here
    Order(vec!["?"])
}
//== solution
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
//== tests
build_order(&[("service", &["repo", "clock"]), ("repo", &["pool"]), ("pool", &["config"])])
build_order(&[("orders", &["invoices"]), ("invoices", &["orders"])])
build_order(&[("web", &["orders"]), ("admin", &["orders"]), ("orders", &[])])
build_order(&[])
