// 8.2 News feed and notifications
// Assignment: Which events may ring. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-sounds.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashSet;

struct Event {
    second: i32,
    id: &'static str,
    kind: &'static str,
}

// The tests make an event with this short function.
fn event(second: i32, id: &'static str, kind: &'static str) -> Event {
    Event { second, id, kind }
}

fn sounds(events: &[Event], off: &[&str], limit: usize) -> Vec<&'static str> {
    let mut seen = HashSet::new();
    let mut counted: Vec<i32> = Vec::new(); // the seconds of the sounds that count
    let mut out = Vec::new();
    for e in events {
        // insert says false for an id that was there
        if off.contains(&e.kind) || !seen.insert(e.id) {
            continue;
        }
        if e.kind == "order" {
            out.push(e.id);
            continue;
        }
        counted.retain(|&s| s > e.second - 3600);
        if counted.len() < limit {
            counted.push(e.second);
            out.push(e.id);
        }
    }
    out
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
    match std::panic::catch_unwind(|| format!("{:?}", sounds(&[event(0, "a", "comment"), event(5, "a", "comment"), event(9, "b", "ad")], &["ad"], 2))) {
        Ok(text) => report(r#"sounds(&[event(0, "a", "comment"), event(5, "a", "comment"), event(9, "b", "ad")], &["ad"], 2)"#, &text, r#"["a"]"#),
        Err(_) => report(r#"sounds(&[event(0, "a", "comment"), event(5, "a", "comment"), event(9, "b", "ad")], &["ad"], 2)"#, "a panic", r#"["a"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", sounds(&[event(0, "a", "reply"), event(10, "b", "reply"), event(20, "c", "order"), event(30, "d", "reply")], &[], 2))) {
        Ok(text) => report(r#"sounds(&[event(0, "a", "reply"), event(10, "b", "reply"), event(20, "c", "order"), event(30, "d", "reply")], &[], 2)"#, &text, r#"["a", "b", "c"]"#),
        Err(_) => report(r#"sounds(&[event(0, "a", "reply"), event(10, "b", "reply"), event(20, "c", "order"), event(30, "d", "reply")], &[], 2)"#, "a panic", r#"["a", "b", "c"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", sounds(&[event(0, "a", "reply"), event(3600, "b", "reply")], &[], 1))) {
        Ok(text) => report(r#"sounds(&[event(0, "a", "reply"), event(3600, "b", "reply")], &[], 1)"#, &text, r#"["a", "b"]"#),
        Err(_) => report(r#"sounds(&[event(0, "a", "reply"), event(3600, "b", "reply")], &[], 1)"#, "a panic", r#"["a", "b"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", sounds(&[event(0, "a", "reply"), event(3599, "b", "reply"), event(3601, "c", "reply")], &[], 1))) {
        Ok(text) => report(r#"sounds(&[event(0, "a", "reply"), event(3599, "b", "reply"), event(3601, "c", "reply")], &[], 1)"#, &text, r#"["a", "c"]"#),
        Err(_) => report(r#"sounds(&[event(0, "a", "reply"), event(3599, "b", "reply"), event(3601, "c", "reply")], &[], 1)"#, "a panic", r#"["a", "c"]"#),
    }
}
