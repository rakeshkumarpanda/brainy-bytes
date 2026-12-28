// 2.7 Search and typeahead
// Program "segments" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 segments.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A tiny index made of segments that never change. New pages wait in a buffer until a refresh.
use std::collections::{BTreeMap, HashMap, HashSet};

type Lists = HashMap<String, Vec<u32>>; // word -> the pages that contain it

#[derive(Default)]
struct Index {
    buffer: BTreeMap<u32, String>, // sorted by the number of the page
    segments: Vec<Lists>,
    deleted: HashSet<u32>,
    next: u32,
}

impl Index {
    fn add(&mut self, text: &str) -> u32 {
        let page = self.next;
        self.buffer.insert(page, text.to_string());
        self.next += 1;
        page
    }

    fn delete(&mut self, page: u32) {
        self.buffer.remove(&page);
        self.deleted.insert(page); // the segments stay as they are
    }

    fn refresh(&mut self) {
        if self.buffer.is_empty() {
            return;
        }
        let mut lists = Lists::new();
        for (page, text) in std::mem::take(&mut self.buffer) {
            for word in text.split(' ').collect::<HashSet<_>>() {
                lists.entry(word.to_string()).or_default().push(page);
            }
        }
        self.segments.push(lists); // written once, never changed again
    }

    fn merge(&mut self) {
        let mut together = Lists::new();
        // old to new, so the lists stay sorted
        for (word, pages) in self.segments.drain(..).flatten() {
            let alive = pages.into_iter().filter(|p| !self.deleted.contains(p));
            together.entry(word).or_default().extend(alive);
        }
        self.segments.push(together);
        self.deleted.clear();
    }

    fn search(&self, word: &str) -> Vec<u32> {
        let found = self.segments.iter().filter_map(|lists| lists.get(word)).flatten();
        found.copied().filter(|p| !self.deleted.contains(p)).collect()
    }

    fn show(&self, what: &str) {
        let size: usize = self.segments.iter().flat_map(|lists| lists.values()).map(Vec::len).sum();
        let found = format!("{:?}", self.search("teapot"));
        println!("{what:26} teapot: {found:13} segments {}, entries {size}, deleted {}", self.segments.len(), self.deleted.len());
    }
}

fn main() {
    let mut index = Index::default();
    index.add("red teapot");
    index.show("added a page");
    index.refresh();
    index.show("refresh");
    for text in ["blue teapot", "blue cup"] {
        index.add(text);
    }
    index.refresh();
    index.show("two more and a refresh");
    index.delete(0);
    index.add("green teapot"); // a change is a delete and an add
    index.refresh();
    index.show("page 0 became page 3");
    index.merge();
    index.show("merge");
}
