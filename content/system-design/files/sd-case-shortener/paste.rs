// 8.1 URL shortener and pastebin
// Program "paste" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add hex sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// A tiny pastebin. The text lies under the hash of its content, and the small row holds the rest.
use sha2::{Digest, Sha256};
use std::collections::{HashMap, HashSet};

struct Row {
    text: String,
    until: Option<u32>, // None means that the paste stays
}

impl Row {
    fn expired(&self, now: u32) -> bool {
        self.until.is_some_and(|until| now >= until)
    }
}

#[derive(Default)]
struct Pastebin {
    texts: HashMap<String, String>, // stands for the object store
    rows: HashMap<String, Row>,     // stands for the database
}

impl Pastebin {
    fn save(&mut self, code: &str, text: &str, now: u32, days: Option<u32>) -> &'static str {
        let name = hex::encode(&Sha256::digest(text)[..6]); // six bytes are twelve characters
        let known = self.texts.insert(name.clone(), text.to_string()).is_some(); // the same text twice is stored once
        self.rows.insert(code.to_string(), Row { text: name, until: days.map(|days| now + days) });
        if known { "known already" } else { "stored" }
    }

    fn read(&self, code: &str, now: u32) -> String {
        match self.rows.get(code) {
            None => "404 never existed".to_string(),
            Some(row) if row.expired(now) => "410 has expired".to_string(),
            Some(row) => format!("200 {}", self.texts[&row.text]),
        }
    }

    fn clean(&mut self, now: u32) {
        self.rows.retain(|_, row| !row.expired(now));
        let used: HashSet<&String> = self.rows.values().map(|row| &row.text).collect();
        self.texts.retain(|name, _| used.contains(name));
    }
}

fn main() {
    let mut bin = Pastebin::default();
    println!("aB3: {}", bin.save("aB3", "print('hello')", 0, Some(1)));
    println!("kP9: {}", bin.save("kP9", "print('hello')", 0, None));
    println!("day 0: {} | {} | texts: {}", bin.read("aB3", 0), bin.read("kP9", 0), bin.texts.len());
    println!("day 1: {} | rows: {}", bin.read("aB3", 1), bin.rows.len());
    bin.clean(1);
    let (first, second) = (bin.read("aB3", 1), bin.read("kP9", 1));
    println!("after cleaning: {first} | {second} | rows: {} texts: {}", bin.rows.len(), bin.texts.len());
}
