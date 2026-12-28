// 7.4 Changing data while the system runs
// Program "drill" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// Two copies of a table with 4,096 rows. Which rows differ? We compare sums of whole ranges first.
use sha2::{Digest, Sha256};
use std::collections::HashMap;

type Table = HashMap<u32, String>;

/// One short sum for many rows. In a database this is one question.
fn total(table: &Table, low: u32, high: u32) -> String {
    let row = |n: u32| format!("{n}={}", table.get(&n).map_or("None", String::as_str));
    let text = (low..high).map(row).collect::<Vec<_>>().join("|");
    Sha256::digest(text)[..4].iter().map(|byte| format!("{byte:02x}")).collect()
}

fn differ(old: &Table, new: &Table, low: u32, high: u32, asked: &mut u32) -> Vec<u32> {
    *asked += 1;
    if total(old, low, high) == total(new, low, high) {
        return vec![];
    }
    if high - low == 1 {
        return vec![low];
    }
    let middle = (low + high) / 2;
    let mut rows = differ(old, new, low, middle, asked);
    rows.extend(differ(old, new, middle, high, asked));
    rows
}

fn main() {
    let old: Table = (0..4096).map(|n| (n, format!("person {n}"))).collect();
    let mut new = old.clone();
    new.insert(1500, "person 15OO".to_string()); // letters in place of zeros
    new.insert(1501, String::new());
    new.remove(&4000);

    println!("count of rows: {} and {}", old.len(), new.len());
    println!("all in one sum: {} and {}", total(&old, 0, 4096), total(&new, 0, 4096));
    let mut asked = 0;
    let rows = differ(&old, &new, 0, 4096, &mut asked);
    println!("different rows: {rows:?}");
    println!("sums compared : {asked} instead of {} rows sent over the network", old.len());
    let show = |value: Option<&String>| value.map_or("None".to_string(), |text| format!("{text:?}"));
    for n in rows {
        println!("  {n}: {} and {}", show(old.get(&n)), show(new.get(&n)));
    }
}
