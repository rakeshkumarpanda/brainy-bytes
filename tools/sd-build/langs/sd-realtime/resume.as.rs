//== starter
use std::fmt;

/// Either the texts that were missed, or the advice to load everything. The tests print it.
enum Answer {
    Missed(Vec<&'static str>),
    Load,
}
use Answer::{Load, Missed};

impl fmt::Debug for Answer {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Missed(texts) => write!(f, "{texts:?}"),
            Load => write!(f, "load"),
        }
    }
}

fn resume(memory: &[(u32, &'static str)], newest: u32, last: u32) -> Answer {
    // your code here
    Missed(vec!["?"])
}
//== solution
use std::fmt;

/// Either the texts that were missed, or the advice to load everything. The tests print it.
enum Answer {
    Missed(Vec<&'static str>),
    Load,
}
use Answer::{Load, Missed};

impl fmt::Debug for Answer {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Missed(texts) => write!(f, "{texts:?}"),
            Load => write!(f, "load"),
        }
    }
}

fn resume(memory: &[(u32, &'static str)], newest: u32, last: u32) -> Answer {
    let missed: Vec<_> = memory.iter().filter(|(number, _)| *number > last).map(|(_, text)| *text).collect();
    // there must be exactly this many. A client from the future gives None here
    match newest.checked_sub(last) {
        Some(needed) if missed.len() == needed as usize => Missed(missed),
        _ => Load,
    }
}
//== tests
resume(&[(4, "d"), (5, "e")], 5, 3)
resume(&[(4, "d"), (5, "e")], 5, 5)
resume(&[(4, "d"), (5, "e")], 5, 2)
resume(&[(4, "d"), (5, "e")], 5, 9)
resume(&[], 5, 5)
resume(&[], 5, 4)
resume(&[(4, "d"), (5, "e")], 5, 4)
