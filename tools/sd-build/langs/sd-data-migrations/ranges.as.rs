//== starter
use std::collections::HashMap;

type Table = HashMap<u32, String>;

/// The tests use this short way to write a table.
fn table(rows: &[(u32, &str)]) -> Table {
    rows.iter().map(|(n, value)| (*n, value.to_string())).collect()
}

/// The last test uses this: the rows from 0 up to end, without one of them.
fn numbered(end: u32, without: Option<u32>) -> Table {
    (0..end).filter(|n| Some(*n) != without).map(|n| (n, format!("row {n}"))).collect()
}

fn differing(old: &Table, new: &Table, low: u32, high: u32) -> (Vec<u32>, u32) {
    // your code here
    (vec![], 0)
}
//== solution
use std::collections::HashMap;

type Table = HashMap<u32, String>;

/// The tests use this short way to write a table.
fn table(rows: &[(u32, &str)]) -> Table {
    rows.iter().map(|(n, value)| (*n, value.to_string())).collect()
}

/// The last test uses this: the rows from 0 up to end, without one of them.
fn numbered(end: u32, without: Option<u32>) -> Table {
    (0..end).filter(|n| Some(*n) != without).map(|n| (n, format!("row {n}"))).collect()
}

fn differing(old: &Table, new: &Table, low: u32, high: u32) -> (Vec<u32>, u32) {
    if (low..high).all(|n| old.get(&n) == new.get(&n)) {
        return (vec![], 1);
    }
    if high - low == 1 {
        return (vec![low], 1);
    }
    let middle = (low + high) / 2;
    let (mut ids, a) = differing(old, new, low, middle);
    let (right, b) = differing(old, new, middle, high);
    ids.extend(right);
    (ids, a + b + 1)
}
//== tests
differing(&table(&[(1, "a")]), &table(&[(1, "a")]), 0, 8)
differing(&table(&[(1, "a")]), &table(&[(1, "b")]), 0, 8)
differing(&table(&[]), &table(&[(5, "x"), (6, "y")]), 0, 8)
differing(&table(&[(3, "a")]), &table(&[]), 3, 4)
differing(&numbered(1024, None), &numbered(1024, Some(700)), 0, 1024)
