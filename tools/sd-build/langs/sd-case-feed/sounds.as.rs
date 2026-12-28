//== starter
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
    // your code here
    vec![]
}
//== solution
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
//== tests
sounds(&[event(0, "a", "comment"), event(5, "a", "comment"), event(9, "b", "ad")], &["ad"], 2)
sounds(&[event(0, "a", "reply"), event(10, "b", "reply"), event(20, "c", "order"), event(30, "d", "reply")], &[], 2)
sounds(&[event(0, "a", "reply"), event(3600, "b", "reply")], &[], 1)
sounds(&[event(0, "a", "reply"), event(3599, "b", "reply"), event(3601, "c", "reply")], &[], 1)
