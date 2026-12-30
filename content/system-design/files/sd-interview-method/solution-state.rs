// 1.5 The design interview method
// Assignment: The state of a parcel. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-state.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::{collections::HashSet, fmt};

type Scan = (&'static str, u32, &'static str); // event id, time of the scan, status

struct State {
    scans: usize,
    status: Option<&'static str>,
}

// The tests compare this text. You do not have to change it.
impl fmt::Debug for State {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "({}, {})", self.scans, self.status.unwrap_or("None"))
    }
}

fn state(scans: &[Scan]) -> State {
    let events: HashSet<_> = scans.iter().map(|scan| scan.0).collect(); // a set keeps every id once
    let latest = scans.iter().max_by_key(|scan| scan.1);
    State { scans: events.len(), status: latest.map(|scan| scan.2) }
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
    match std::panic::catch_unwind(|| format!("{:?}", state(&[("a", 1, "in"), ("b", 5, "done"), ("c", 3, "moving")]))) {
        Ok(text) => report(r#"state(&[("a", 1, "in"), ("b", 5, "done"), ("c", 3, "moving")])"#, &text, r#"(3, done)"#),
        Err(_) => report(r#"state(&[("a", 1, "in"), ("b", 5, "done"), ("c", 3, "moving")])"#, "a panic", r#"(3, done)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", state(&[("a", 1, "in"), ("a", 1, "in")]))) {
        Ok(text) => report(r#"state(&[("a", 1, "in"), ("a", 1, "in")])"#, &text, r#"(1, in)"#),
        Err(_) => report(r#"state(&[("a", 1, "in"), ("a", 1, "in")])"#, "a panic", r#"(1, in)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", state(&[]))) {
        Ok(text) => report(r#"state(&[])"#, &text, r#"(0, None)"#),
        Err(_) => report(r#"state(&[])"#, "a panic", r#"(0, None)"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", state(&[("z", 9, "done"), ("y", 2, "in"), ("z", 9, "done")]))) {
        Ok(text) => report(r#"state(&[("z", 9, "done"), ("y", 2, "in"), ("z", 9, "done")])"#, &text, r#"(2, done)"#),
        Err(_) => report(r#"state(&[("z", 9, "done"), ("y", 2, "in"), ("z", 9, "done")])"#, "a panic", r#"(2, done)"#),
    }
}
