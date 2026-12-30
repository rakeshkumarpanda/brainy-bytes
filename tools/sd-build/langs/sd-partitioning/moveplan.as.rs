//== starter
type Machine = (&'static str, Vec<u32>); // the name and its boxes. The table is a slice, because its order counts.
type Move = (u32, &'static str, &'static str); // box, from, to

fn plan(table: &[Machine], machines: &[&'static str]) -> Vec<Move> {
    // your code here
    vec![]
}
//== solution
use std::cmp::Reverse;
use std::collections::{HashMap, VecDeque};

type Machine = (&'static str, Vec<u32>); // the name and its boxes. The table is a slice, because its order counts.
type Move = (u32, &'static str, &'static str); // box, from, to

fn plan(table: &[Machine], machines: &[&'static str]) -> Vec<Move> {
    let have: HashMap<&str, usize> = table.iter().map(|(name, boxes)| (*name, boxes.len())).collect();
    let has = |name: &str| have.get(name).copied().unwrap_or(0);
    let total: usize = have.values().sum();
    let (base, extra) = (total / machines.len(), total % machines.len());

    let mut by_load = machines.to_vec();
    by_load.sort_by_key(|name| Reverse(has(name))); // this sort keeps the order of equal ones
    let target: HashMap<&str, usize> =
        by_load.into_iter().enumerate().map(|(i, name)| (name, if i < extra { base + 1 } else { base })).collect();

    let mut spare = VecDeque::new();
    for (name, boxes) in table {
        let keep = target.get(name).copied().unwrap_or(0);
        spare.extend(boxes.iter().skip(keep).rev().map(|number| (*number, *name)));
    }
    let mut moves = vec![];
    for &to in machines {
        for _ in has(to)..target[to] {
            if let Some((number, from)) = spare.pop_front() {
                moves.push((number, from, to));
            }
        }
    }
    moves
}
//== tests
plan(&[("a", vec![0, 1, 2]), ("b", vec![3, 4, 5])], &["a", "b", "c"])
plan(&[("a", vec![0, 1]), ("b", vec![2, 3])], &["a", "b"])
plan(&[("a", vec![0, 1]), ("b", vec![2, 3]), ("c", vec![4, 5])], &["a", "b"])
plan(&[("a", vec![0, 1, 2, 3, 4]), ("b", vec![])], &["a", "b"])
plan(&["a", "b", "c", "d", "e", "f", "g", "h"].iter().zip(0..).map(|(name, i)| (*name, (i * 15..i * 15 + 15).collect())).collect::<Vec<Machine>>(), &["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l"]).len()
