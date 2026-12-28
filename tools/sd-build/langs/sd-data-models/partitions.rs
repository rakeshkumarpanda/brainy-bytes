//@note The text speaks of the function insort of Python. Here a BTreeMap keeps the rows of a partition sorted by the hour, wherever a new row belongs. The outer map is a BTreeMap too, because a HashMap would print its partitions in a random order.
// A tiny wide column table: a hash of the partition key picks the machine, the rows inside stay sorted.
use std::collections::BTreeMap;

const MACHINES: usize = 3;

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Key {
    day: u32,
    channel: &'static str,
}

type Rows = BTreeMap<u32, &'static str>; // hour -> text, hour is the clustering key
type Store = [BTreeMap<Key, Rows>; MACHINES]; // machine -> partition key -> sorted rows

/// A simple hash, so that every run gives the same result.
fn machine_of(key: Key) -> usize {
    let text = format!("('{}', {})", key.channel, key.day);
    text.bytes().fold(7, |h, letter| (h * 31 + usize::from(letter)) % 9973) % MACHINES
}

fn insert(store: &mut Store, channel: &'static str, day: u32, hour: u32, text: &'static str) {
    let key = Key { day, channel }; // the partition key
    store[machine_of(key)].entry(key).or_default().insert(hour, text);
}

/// One machine, one partition, the last rows.
fn newest(store: &Store, channel: &'static str, day: u32, n: usize) -> Vec<(u32, &'static str)> {
    let key = Key { day, channel };
    let rows = store[machine_of(key)].get(&key);
    rows.into_iter().flatten().rev().take(n).map(|(hour, text)| (*hour, *text)).collect()
}

fn main() {
    let mut store = Store::default();
    insert(&mut store, "family", 1, 9, "good morning");
    insert(&mut store, "work", 1, 10, "meeting at noon");
    insert(&mut store, "family", 1, 12, "lunch is ready");
    insert(&mut store, "family", 1, 11, "a late message");
    insert(&mut store, "family", 2, 8, "new day");

    println!("newest two of family on day 1: {:?}", newest(&store, "family", 1, 2));
    let mut looked = 0;
    for (i, partitions) in store.iter().enumerate() {
        let parts: Vec<String> =
            partitions.iter().map(|(key, rows)| format!("('{}', {}): {}", key.channel, key.day, rows.len())).collect();
        println!("machine {} holds {{{}}}", i + 1, parts.join(", "));
        looked += partitions.values().map(BTreeMap::len).sum::<usize>();
    }

    let wanted = "lunch is ready";
    println!("who wrote '{wanted}'? no key given, so all {looked} rows on all {MACHINES} machines must be read");
}
