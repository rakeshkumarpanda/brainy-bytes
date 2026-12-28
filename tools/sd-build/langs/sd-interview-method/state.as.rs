//== starter
use std::fmt;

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
    // your code here
    State { scans: 99, status: Some("?") }
}
//== solution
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
//== tests
state(&[("a", 1, "in"), ("b", 5, "done"), ("c", 3, "moving")])
state(&[("a", 1, "in"), ("a", 1, "in")])
state(&[])
state(&[("z", 9, "done"), ("y", 2, "in"), ("z", 9, "done")])
