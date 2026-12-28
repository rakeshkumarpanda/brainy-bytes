//== starter
enum Event {
    Login(&'static str),
    Refresh(&'static str, &'static str), // the old token and the new one
}
use Event::{Login, Refresh};

fn replay(events: &[Event]) -> Vec<&'static str> {
    // your code here
    vec!["?"]
}
//== solution
use std::collections::{HashMap, HashSet};

enum Event {
    Login(&'static str),
    Refresh(&'static str, &'static str), // the old token and the new one
}
use Event::{Login, Refresh};

fn replay(events: &[Event]) -> Vec<&'static str> {
    let mut family = HashMap::new(); // token -> the login it goes back to
    let (mut used, mut dead) = (HashSet::new(), HashSet::new());
    let mut out = vec![];
    for event in events {
        match *event {
            Login(token) => {
                family.insert(token, token);
            }
            Refresh(old, new) => out.push(match family.get(old).copied() {
                None => "unknown",
                Some(first) if dead.contains(first) => "dead",
                Some(first) if used.contains(old) => {
                    dead.insert(first);
                    "reuse"
                }
                Some(first) => {
                    used.insert(old);
                    family.insert(new, first);
                    "ok"
                }
            }),
        }
    }
    out
}
//== tests
replay(&[Login("a"), Refresh("a", "b"), Refresh("b", "c")])
replay(&[Login("a"), Refresh("a", "b"), Refresh("a", "x"), Refresh("b", "c")])
replay(&[Login("a"), Login("k"), Refresh("a", "b"), Refresh("a", "x"), Refresh("k", "l"), Refresh("x", "y")])
replay(&[Refresh("z", "q")])
replay(&[])
