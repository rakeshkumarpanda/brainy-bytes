// 3.3 Logs, LSM trees and B-trees
// Program "lsm" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 lsm.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A small LSM tree: a memtable, sorted files, reading from new to old, and a merge.
use std::collections::BTreeMap;

const LIMIT: usize = 4; // entries in the memtable
const GONE: Value = None; // the tombstone

type Value = Option<String>;
type File = Vec<(u32, Value)>; // sorted by the key

#[derive(Default)]
struct Tree {
    memtable: BTreeMap<u32, Value>,
    files: Vec<File>, // newest first
    written: usize,   // entries written to disk, for the write amplification
}

impl Tree {
    fn put(&mut self, key: u32, value: Value) {
        self.memtable.insert(key, value);
        if self.memtable.len() == LIMIT {
            let table = std::mem::take(&mut self.memtable);
            self.files.insert(0, table.into_iter().collect());
            self.written += LIMIT;
        }
    }

    /// The value and the number of files that were opened.
    fn get(&self, key: u32) -> (Value, usize) {
        if let Some(value) = self.memtable.get(&key) {
            return (value.clone(), 0);
        }
        for (i, file) in self.files.iter().enumerate() {
            // halving, because the file is sorted
            if let Ok(at) = file.binary_search_by_key(&key, |(k, _)| *k) {
                return (file[at].1.clone(), i + 1);
            }
        }
        (None, self.files.len())
    }

    fn compact(&mut self) {
        let mut newest = BTreeMap::new();
        // oldest first, so newer values overwrite
        for file in self.files.drain(..).rev() {
            newest.extend(file);
        }
        let alive: File = newest.into_iter().filter(|(_, value)| *value != GONE).collect();
        self.written += alive.len();
        self.files.push(alive);
    }
}

fn text(value: &Value) -> &str {
    value.as_deref().unwrap_or("None")
}

fn show(file: &File) -> String {
    let parts: Vec<String> = file.iter().map(|(key, value)| format!("({key}, {})", text(value))).collect();
    format!("[{}]", parts.join(", "))
}

fn main() {
    let mut t = Tree::default();
    for (i, key) in [5, 9, 2, 7, 5, 1, 8, 2, 9, 3, 5, 6].into_iter().enumerate() {
        t.put(key, Some(format!("v{}", i + 1)));
    }
    t.put(7, GONE);
    t.put(4, Some("v13".into()));
    t.put(6, GONE);
    t.put(8, Some("v14".into()));

    for file in &t.files {
        println!("{}", show(file));
    }
    for key in [8, 1, 7, 100] {
        let (value, looked) = t.get(key);
        println!("get {key}: {}, {looked} files opened", text(&value));
    }
    t.compact();
    println!("after compaction: {}", show(&t.files[0]));
    let (value, looked) = t.get(1);
    println!("get 1: ({}, {looked})  entries written for 16 puts: {}", text(&value), t.written);
}
