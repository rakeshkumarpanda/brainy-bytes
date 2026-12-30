// 4.5 Isolation anomalies and distributed transactions
// Program "percolator" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 percolator.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Transactions over a plain key value store. No coordinator remembers anything, the cells remember it all.
use std::collections::{BTreeMap, HashMap};

type Key = &'static str;

/// Each key has three columns: data (by start time), lock, and write (commit time -> start time).
#[derive(Default)]
struct Store {
    data: BTreeMap<(Key, u32), i32>,
    lock: HashMap<Key, (u32, Key)>, // the start time of the transaction and its primary
    write: BTreeMap<(Key, u32), u32>,
    clock: u32,
}

#[derive(PartialEq)]
enum Dies {
    Never,
    Before,
    After,
}

impl Store {
    /// The oracle: every number once, always larger.
    fn now(&mut self) -> u32 {
        self.clock += 1;
        self.clock
    }

    fn get(&mut self, key: Key, at: u32) -> i32 {
        if self.lock.get(key).is_some_and(|&(start, _)| start <= at) {
            self.clean(key); // somebody left a lock behind, find out what became of it
        }
        let newest = self.write.range((key, 0)..=(key, at)).next_back();
        newest.map_or(0, |(_, &start)| self.data[&(key, start)])
    }

    fn clean(&mut self, key: Key) {
        let Some((start, primary)) = self.lock.remove(key) else { return };
        let done = self.write.range((primary, 0)..=(primary, u32::MAX)).find(|&(_, &s)| s == start);
        if let Some((&(_, commit), _)) = done {
            // the primary was committed: roll forward
            self.write.insert((key, commit), start);
            println!("   (a reader finishes {key} for a dead client)");
        } else {
            // not committed: take everything back
            println!("   (a reader takes back the lock on {key})");
            self.unlock(primary, start);
        }
    }

    /// Takes a lock away, but only if it belongs to this transaction.
    fn unlock(&mut self, key: Key, start: u32) {
        if self.lock.get(key).is_some_and(|&(s, _)| s == start) {
            self.lock.remove(key);
        }
    }

    /// The work of the client that began at start. The first of its keys is the primary.
    fn commit(&mut self, start: u32, changes: &[(Key, i32)], dies: Dies) -> String {
        for &(k, value) in changes {
            // phase 1: lock and write, but nobody sees it
            let newer = self.write.range((k, start + 1)..=(k, u32::MAX)).next().is_some();
            if newer || self.lock.contains_key(k) {
                for (u, _) in changes {
                    self.unlock(u, start);
                }
                return "conflict, try again".to_string();
            }
            self.lock.insert(k, (start, changes[0].0));
            self.data.insert((k, start), value);
        }
        if dies == Dies::Before {
            return "client dies before the commit point".to_string();
        }
        let at = self.now();
        for &(k, _) in changes {
            // phase 2: the first key decides everything
            self.write.insert((k, at), start);
            self.lock.remove(k);
            if dies == Dies::After {
                return "client dies right after the commit point".to_string();
            }
        }
        format!("committed at {at}")
    }

    fn transfer(&mut self, amount: i32, dies: Dies) -> String {
        let start = self.now();
        let (a, b) = (self.get("asha", start), self.get("bilal", start));
        self.commit(start, &[("asha", a - amount), ("bilal", b + amount)], dies)
    }

    fn look(&mut self) -> String {
        let at = self.now();
        format!("asha {}, bilal {}", self.get("asha", at), self.get("bilal", at))
    }
}

fn main() {
    let mut s = Store::default();
    let first = s.now();
    println!("open accounts: {} | {}", s.commit(first, &[("asha", 100), ("bilal", 100)], Dies::Never), s.look());
    println!("transfer 30:   {} | {}", s.transfer(30, Dies::Never), s.look());
    println!("transfer 20:   {}", s.transfer(20, Dies::Before));
    println!("   {}", s.look());
    println!("transfer 10:   {}", s.transfer(10, Dies::After));
    println!("   {}", s.look());
    let (x, y) = (s.now(), s.now());
    println!("two at once:   {} and {}", s.commit(x, &[("asha", 1)], Dies::Never), s.commit(y, &[("asha", 2)], Dies::Never));
}
