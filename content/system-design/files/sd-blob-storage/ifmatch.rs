// 2.4 Object and blob storage
// Program "ifmatch" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add hex md-5 in it.
// Save the file as src/main.rs and run it with cargo run.

// Two people edit the same object. Without a condition the later one silently wins.
use md5::{Digest, Md5};
use std::collections::HashMap;

enum Condition {
    None,
    IfMatch(String), // only if the object still has this tag
    IfNew,           // only if there is no object, in HTTP this is If-None-Match: *
}

#[derive(Default)]
struct Store {
    data: HashMap<String, String>,
}

impl Store {
    /// Returns the content and its tag, or nothing if the object is not there.
    fn get(&self, key: &str) -> Option<(String, String)> {
        let body = self.data.get(key)?;
        Some((body.clone(), hex::encode(Md5::digest(body))[..6].to_string()))
    }

    fn put(&mut self, key: &str, body: String, when: Condition) -> u16 {
        let now = self.get(key);
        let allowed = match when {
            Condition::None => true,
            Condition::IfMatch(tag) => now.is_some_and(|(_, current)| current == tag),
            Condition::IfNew => now.is_none(),
        };
        if !allowed {
            return 412; // precondition failed: somebody was faster
        }
        self.data.insert(key.to_string(), body);
        200
    }
}

fn both_edit(careful: bool) -> Option<()> {
    let only_if = |tag| if careful { Condition::IfMatch(tag) } else { Condition::None };
    let mut store = Store::default();
    store.put("list", "milk".to_string(), Condition::None);
    let (asha, tag_a) = store.get("list")?;
    let (ben, tag_b) = store.get("list")?;
    let first = store.put("list", asha + ", eggs", only_if(tag_a));
    let mut second = store.put("list", ben + ", rice", only_if(tag_b));
    println!("  Asha {first}  Ben {second}");
    while second == 412 {
        // read again, change again, try again
        let (ben, tag_b) = store.get("list")?;
        second = store.put("list", ben + ", rice", Condition::IfMatch(tag_b));
        println!("  Ben tries again: {second}");
    }
    println!("  the list: {}", store.get("list")?.0);
    Some(())
}

fn main() {
    println!("no condition");
    both_edit(false);
    println!("only if nobody changed it");
    both_edit(true);
    let mut s = Store::default();
    let first = s.put("job-7.lock", "worker 1".to_string(), Condition::IfNew);
    let second = s.put("job-7.lock", "worker 2".to_string(), Condition::IfNew);
    println!("create if new: {first} {second}");
}
