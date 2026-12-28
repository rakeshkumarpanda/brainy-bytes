//@note The counts are lists of pairs. Reverse in the sort key turns the order around, so the largest number comes first, as the minus sign does in Python.
// Three servers counted songs. Each one sends only its own best three. Who is number one of all?
use std::cmp::Reverse;
use std::collections::BTreeMap;

type Entry = (&'static str, u32); // song, plays

fn top3(mut counts: Vec<Entry>) -> Vec<Entry> {
    counts.sort_by_key(|(_, plays)| Reverse(*plays));
    counts.truncate(3);
    counts
}

fn merge(lists: &[Vec<Entry>]) -> Vec<Entry> {
    let mut total = BTreeMap::new();
    for (song, plays) in lists.concat() {
        *total.entry(song).or_insert(0) += plays;
    }
    top3(total.into_iter().collect())
}

fn main() {
    let servers = [
        vec![("ant", 90), ("bee", 85), ("cat", 80), ("owl", 79)],
        vec![("dog", 95), ("elk", 88), ("fox", 84), ("owl", 78)],
        vec![("gnu", 92), ("hen", 86), ("jay", 81), ("owl", 77)],
    ];
    println!("each sends its best 3: {:?}", merge(&servers.clone().map(top3)));
    println!("each sends everything: {:?}", merge(&servers));

    let mut homes = [vec![], vec![], vec![]]; // now each song belongs to one server, chosen by its name
    for (song, plays) in servers.concat() {
        let sum: usize = song.bytes().map(usize::from).sum();
        homes[sum % 3].push((song, plays));
    }
    let best = homes.map(|home| merge(&[home])); // each home adds up its songs and sends its best three
    println!("divided by song first: {:?}", merge(&best));
}
