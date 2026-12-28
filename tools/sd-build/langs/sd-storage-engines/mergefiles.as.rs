//== starter
type Entry = (u32, Option<&'static str>); // key and value, None is a tombstone

/// Writes the entries as text for the tests, for example [(1, a), (2, None)].
fn show(entries: Vec<Entry>) -> String {
    let texts: Vec<String> = entries.iter().map(|(key, value)| format!("({key}, {})", value.unwrap_or("None"))).collect();
    format!("[{}]", texts.join(", "))
}

fn merge_files(files: &[Vec<Entry>], last: bool) -> Vec<Entry> {
    // your code here
    vec![(0, None)]
}
//== solution
use std::collections::BTreeMap;

type Entry = (u32, Option<&'static str>); // key and value, None is a tombstone

/// Writes the entries as text for the tests, for example [(1, a), (2, None)].
fn show(entries: Vec<Entry>) -> String {
    let texts: Vec<String> = entries.iter().map(|(key, value)| format!("({key}, {})", value.unwrap_or("None"))).collect();
    format!("[{}]", texts.join(", "))
}

fn merge_files(files: &[Vec<Entry>], last: bool) -> Vec<Entry> {
    // a BTreeMap is sorted by the key, and a later entry overwrites an earlier one
    let newest: BTreeMap<_, _> = files.iter().rev().flatten().copied().collect();
    newest.into_iter().filter(|(_, value)| !last || value.is_some()).collect()
}
//== tests
show(merge_files(&[vec![(1, Some("new")), (3, Some("c"))], vec![(1, Some("old")), (2, Some("b"))]], true))
show(merge_files(&[vec![(2, None)], vec![(1, Some("a")), (2, Some("b"))]], true))
show(merge_files(&[vec![(2, None)], vec![(1, Some("a")), (2, Some("b"))]], false))
show(merge_files(&[vec![(5, Some("z"))], vec![(5, None)], vec![(5, Some("y"))]], true))
show(merge_files(&[], true))
