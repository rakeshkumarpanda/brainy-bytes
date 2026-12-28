//@note The Rust standard library has no ordered map with a move to the back. This version keeps the order in a VecDeque beside a HashMap, which is easy to read. Finding a key in the deque walks through it, so for a large cache take the lru crate, which links the entries instead.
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
        //@ Used just now, so the key leaves its place and goes to the back.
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
        //@ The front was not used for the longest time.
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
