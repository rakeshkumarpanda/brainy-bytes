// 3.3 Logs, LSM trees and B-trees
// Program "bitcask" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 bitcask.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A key and value store in 40 lines: a log that only grows and a table of places in memory.
use std::collections::BTreeMap;

struct Store {
    log: String,                     // stands for the file on the disk
    place: BTreeMap<String, usize>, // key -> where its newest record begins
}

impl Store {
    fn new(log: &str) -> Self {
        let mut store = Store { log: log.to_string(), place: BTreeMap::new() };
        // after a restart: read the whole log once
        let mut at = 0;
        for line in log.lines() {
            let (key, value) = line.split_once('=').unwrap_or((line, ""));
            store.remember(key, value, at);
            at += line.len() + 1;
        }
        store
    }

    fn remember(&mut self, key: &str, value: &str, at: usize) {
        if value.is_empty() {
            self.place.remove(key); // an empty value is our tombstone
        } else {
            self.place.insert(key.to_string(), at);
        }
    }

    fn set(&mut self, key: &str, value: &str) {
        let at = self.log.len();
        self.log += &format!("{key}={value}\n"); // always at the end, never in the middle
        self.remember(key, value, at);
    }

    fn delete(&mut self, key: &str) {
        self.set(key, "");
    }

    fn get(&self, key: &str) -> Option<&str> {
        let at = *self.place.get(key)?;
        let line = self.log[at..].lines().next()?;
        line.split_once('=').map(|(_, value)| value)
    }

    fn merge(&self) -> Store {
        let mut fresh = Store::new("");
        for key in self.place.keys() {
            fresh.set(key, self.get(key).unwrap_or_default());
        }
        fresh
    }
}

fn main() {
    let mut s = Store::new("");
    s.set("asha", "Pune");
    s.set("bilal", "Delhi");
    s.set("asha", "Mumbai");
    s.delete("bilal");
    s.set("chen", "Goa");
    println!("{}", s.log);
    println!("places: {:?}", s.place);
    println!("asha: {}  bilal: {}", s.get("asha").unwrap_or("None"), s.get("bilal").unwrap_or("None"));

    let again = Store::new(&s.log); // the program was stopped and starts again
    println!("after a restart: {}", again.place == s.place);
    let small = s.merge();
    let lines: Vec<&str> = small.log.lines().collect();
    println!("merged from {} to {} bytes: {lines:?}", s.log.len(), small.log.len());
}
