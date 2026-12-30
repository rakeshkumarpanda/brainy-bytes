// 2.2 Caching patterns and failures
// Program "lru" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 lru.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// An LRU cache in a few lines. The deque keeps the order, the oldest key is at the front.
use std::collections::{HashMap, VecDeque};

struct Lru {
    size: usize,
    data: HashMap<String, String>,
    order: VecDeque<String>, // the keys, the oldest one first
}

impl Lru {
    fn new(size: usize) -> Self {
        Lru { size, data: HashMap::new(), order: VecDeque::new() }
    }

    fn get(&mut self, key: &str) -> Option<&String> {
        if !self.data.contains_key(key) {
            return None;
        }
        self.order.retain(|k| k != key);
        self.order.push_back(key.to_string());
        self.data.get(key)
    }

    fn put(&mut self, key: &str, value: String) -> Option<String> {
        self.data.insert(key.to_string(), value);
        self.order.retain(|k| k != key);
        self.order.push_back(key.to_string());
        if self.data.len() <= self.size {
            return None;
        }
        let old = self.order.pop_front()?;
        self.data.remove(&old);
        Some(old)
    }

    fn keys(&self) -> String {
        self.order.iter().map(String::as_str).collect::<Vec<_>>().join(" ")
    }
}

fn main() {
    let mut cache = Lru::new(3);
    for key in "A B C A D E A".split(' ') {
        if cache.get(key).is_none() {
            let thrown = cache.put(key, format!("page {key}"));
            println!("{key} miss   throws out {}   now {}", thrown.as_deref().unwrap_or("nothing"), cache.keys());
        } else {
            println!("{key} hit                      now {}", cache.keys());
        }
    }
}
