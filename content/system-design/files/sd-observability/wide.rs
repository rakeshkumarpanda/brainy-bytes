// 7.1 Observability: seeing inside a running system
// Program "wide" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 wide.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The same eight requests, once as sentences and once as events with fields.
use std::collections::BTreeSet;

const SENTENCES: [&str; 8] = [
    "order 71 done", "order 72 done", "could not finish order 73", "order 74 done",
    "ERROR order 75", "order 76 done", "order 77 done", "payment refused for 78",
];

#[allow(dead_code)] // not every field is used in this question
struct Event {
    order: u32,
    status: u16,
    ms: u32,
    version: &'static str,
    country: &'static str,
    trace: &'static str,
}

const ROWS: [(u32, u16, u32, &str, &str, &str); 8] = [
    (71, 200, 80, "v41", "DE", "a1"), (72, 200, 95, "v41", "IN", "b7"), (73, 500, 31, "v42", "IN", "c2"),
    (74, 200, 88, "v41", "US", "d9"), (75, 500, 29, "v42", "DE", "e4"), (76, 200, 90, "v41", "IN", "f0"),
    (77, 200, 85, "v42", "US", "a8"), (78, 500, 33, "v42", "IN", "b3"),
];

impl Event {
    fn bad(&self) -> bool {
        self.status >= 500
    }
}

fn failures_by(name: &str, events: &[Event], field: fn(&Event) -> &'static str) {
    println!("failures by {name}");
    for value in events.iter().map(field).collect::<BTreeSet<_>>() {
        let group: Vec<&Event> = events.iter().filter(|e| field(e) == value).collect();
        println!("  {value}: {} of {}", group.iter().filter(|e| e.bad()).count(), group.len());
    }
}

fn main() {
    let events: Vec<Event> = ROWS
        .into_iter()
        .map(|(order, status, ms, version, country, trace)| Event { order, status, ms, version, country, trace })
        .collect();

    let found = SENTENCES.iter().filter(|s| s.to_lowercase().contains("error")).count();
    println!("sentences with the word error: {found}");
    let traces: Vec<&str> = events.iter().filter(|e| e.bad()).map(|e| e.trace).collect();
    println!("events with status 500       : {}", traces.len());

    failures_by("version", &events, |e| e.version);
    failures_by("country", &events, |e| e.country);
    println!("traces to open: {traces:?}");
}
