//== starter
use std::collections::BTreeMap;

type Pages = BTreeMap<&'static str, i32>;

#[derive(PartialEq)]
enum Entry {
    Set { tx: u32, page: &'static str, value: i32 },
    Commit(u32),
    Damaged,
}
use Entry::{Commit, Damaged};

fn set(tx: u32, page: &'static str, value: i32) -> Entry {
    Entry::Set { tx, page, value }
}

fn recover(disk: &Pages, log: &[Entry]) -> Pages {
    // your code here
    Pages::new()
}
//== solution
use std::collections::{BTreeMap, HashSet};

type Pages = BTreeMap<&'static str, i32>;

#[derive(PartialEq)]
enum Entry {
    Set { tx: u32, page: &'static str, value: i32 },
    Commit(u32),
    Damaged,
}
use Entry::{Commit, Damaged};

fn set(tx: u32, page: &'static str, value: i32) -> Entry {
    Entry::Set { tx, page, value }
}

fn recover(disk: &Pages, log: &[Entry]) -> Pages {
    // nothing after a damaged entry can be trusted
    let whole = || log.iter().take_while(|entry| **entry != Damaged);
    let done: HashSet<u32> = whole().filter_map(|entry| if let Commit(tx) = entry { Some(*tx) } else { None }).collect();
    let mut pages = disk.clone();
    for entry in whole() {
        if let Entry::Set { tx, page, value } = entry
            && done.contains(tx)
        {
            pages.insert(*page, *value);
        }
    }
    pages
}
//== tests
recover(&Pages::from([("a", 5), ("b", 3)]), &[set(1, "a", 4), set(1, "b", 4), Commit(1)])
recover(&Pages::from([("a", 4), ("b", 3)]), &[set(1, "a", 4), set(1, "b", 4), Commit(1), set(2, "a", 1)])
recover(&Pages::from([("a", 5)]), &[set(1, "a", 4), Damaged])
recover(&Pages::from([("a", 0)]), &[set(1, "a", 7), set(2, "a", 9), Commit(2), Commit(1)])
recover(&Pages::from([("a", 5)]), &[set(1, "a", 4), Damaged, Commit(1)])
