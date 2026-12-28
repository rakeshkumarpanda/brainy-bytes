// 8.15 Staff level design
// Program "plan" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 plan.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Which work decides when the programme ends? Weeks and dependencies of the example.
use std::collections::HashMap;

type Piece = (&'static str, u32, &'static [&'static str]);

fn plan(work: &[Piece]) -> (u32, Vec<&'static str>) {
    let mut end: HashMap<&str, u32> = HashMap::new();
    let mut before: HashMap<&str, &'static str> = HashMap::new();
    for (name, weeks, needs) in work {
        // the list is written so that needs come first
        let last = needs.iter().max_by_key(|need| end[**need]);
        if let Some(last) = last {
            before.insert(name, last);
        }
        end.insert(name, last.map_or(0, |last| end[last]) + weeks);
    }
    let latest = work.iter().map(|(name, _, _)| *name).max_by_key(|name| end[name]);
    let mut path: Vec<_> = std::iter::successors(latest, |name| before.get(name).copied()).collect();
    path.reverse();
    (latest.map_or(0, |name| end[name]), path)
}

fn main() {
    let work: [Piece; 7] = [
        ("agree on the design", 3, &[]),
        ("build the new login", 8, &["agree on the design"]),
        ("write the tool", 5, &["agree on the design"]),
        ("pilot with payments", 4, &["build the new login"]),
        ("move seven easy teams", 6, &["write the tool", "pilot with payments"]),
        ("move the old app", 9, &["pilot with payments"]),
        ("switch off", 2, &["move seven easy teams", "move the old app"]),
    ];
    let (weeks, path) = plan(&work);
    println!("{weeks} weeks: {}", path.join(" > "));
    for (i, (name, _, _)) in work.iter().enumerate() {
        let mut changed = work;
        changed[i].1 += 3;
        println!("three weeks late: {name:22} the end moves by {}", plan(&changed).0 - weeks);
    }
}
