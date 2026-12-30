// 6.7 Resilience: when the neighbours are in trouble
// Assignment: Who goes down with him. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-blast.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;
use std::fmt;

/// The three lists of the result.
#[derive(Default)]
struct Blast {
    down: Vec<&'static str>,
    part: Vec<&'static str>,
    fine: Vec<&'static str>,
}

impl fmt::Debug for Blast {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{{down: {:?}, part: {:?}, fine: {:?}}}", self.down, self.part, self.fine)
    }
}

/// A BTreeMap keeps the names in alphabetical order.
fn blast(hands: BTreeMap<&'static str, Vec<u32>>, bad: &str) -> Blast {
    let dead = &hands[bad];
    let mut out = Blast::default();
    for (&name, hand) in hands.iter().filter(|(name, _)| **name != bad) {
        let lost = hand.iter().filter(|server| dead.contains(server)).count();
        let kind = match lost {
            0 => &mut out.fine,
            _ if lost == hand.len() => &mut out.down,
            _ => &mut out.part,
        };
        kind.push(name);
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
    match std::panic::catch_unwind(|| format!("{:?}", blast(BTreeMap::from([("a", vec![1, 4]), ("b", vec![1, 2]), ("c", vec![4, 1]), ("d", vec![5, 6])]), "a"))) {
        Ok(text) => report(r#"blast(BTreeMap::from([("a", vec![1, 4]), ("b", vec![1, 2]), ("c", vec![4, 1]), ("d", vec![5, 6])]), "a")"#, &text, r#"{down: ["c"], part: ["b"], fine: ["d"]}"#),
        Err(_) => report(r#"blast(BTreeMap::from([("a", vec![1, 4]), ("b", vec![1, 2]), ("c", vec![4, 1]), ("d", vec![5, 6])]), "a")"#, "a panic", r#"{down: ["c"], part: ["b"], fine: ["d"]}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", blast(BTreeMap::from([("a", vec![1, 2]), ("b", vec![1, 2]), ("c", vec![3, 4]), ("d", vec![3, 4])]), "c"))) {
        Ok(text) => report(r#"blast(BTreeMap::from([("a", vec![1, 2]), ("b", vec![1, 2]), ("c", vec![3, 4]), ("d", vec![3, 4])]), "c")"#, &text, r#"{down: ["d"], part: [], fine: ["a", "b"]}"#),
        Err(_) => report(r#"blast(BTreeMap::from([("a", vec![1, 2]), ("b", vec![1, 2]), ("c", vec![3, 4]), ("d", vec![3, 4])]), "c")"#, "a panic", r#"{down: ["d"], part: [], fine: ["a", "b"]}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", blast(BTreeMap::from([("a", vec![1])]), "a"))) {
        Ok(text) => report(r#"blast(BTreeMap::from([("a", vec![1])]), "a")"#, &text, r#"{down: [], part: [], fine: []}"#),
        Err(_) => report(r#"blast(BTreeMap::from([("a", vec![1])]), "a")"#, "a panic", r#"{down: [], part: [], fine: []}"#),
    }
}
