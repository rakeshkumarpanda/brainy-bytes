//@note The name of a letter is a tuple, and tuples can be compared and can be the key of a map. A BTreeMap keeps its keys sorted, so reading it backwards gives the newest name first. The method extend is the whole merge, because a map and a set keep everything once.
// Letters with names. To merge two copies means to put their letters together.
use std::collections::{BTreeMap, BTreeSet};

type Name = (u32, &'static str); // number and person

const START: Name = (0, "");

#[derive(Clone, Default)]
struct Part {
    letters: BTreeMap<Name, (Name, char)>, // name: the name before it, and the letter
    deleted: BTreeSet<Name>,
}

impl Part {
    fn show(&self) -> String {
        let mut out = String::new();
        self.walk(START, &mut out);
        out
    }

    fn walk(&self, name: Name, out: &mut String) {
        if name != START && !self.deleted.contains(&name) {
            out.push(self.letters[&name].1);
        }
        // the newest name first
        for (&child, &(after, _)) in self.letters.iter().rev() {
            if after == name {
                self.walk(child, out);
            }
        }
    }

    fn typed(who: &'static str, mut clock: u32, mut after: Name, word: &str) -> Part {
        let mut part = Part::default();
        for ch in word.chars() {
            clock += 1;
            part.letters.insert((clock, who), (after, ch));
            after = (clock, who);
        }
        part
    }

    fn merge(parts: &[Part]) -> Part {
        let mut all = Part::default();
        for part in parts {
            all.letters.extend(&part.letters);
            all.deleted.extend(&part.deleted);
        }
        all
    }
}

fn permutations(items: &[Part]) -> Vec<Vec<Part>> {
    if items.is_empty() {
        return vec![vec![]];
    }
    let mut orders = Vec::new();
    for i in 0..items.len() {
        let mut others = items.to_vec();
        let first = others.remove(i);
        for mut order in permutations(&others) {
            order.push(first.clone());
            orders.push(order);
        }
    }
    orders
}

fn main() {
    let base = Part::typed("asha", 0, START, "Hi you"); // names (1, asha) to (6, asha)
    let asha = Part::typed("asha", 6, (2, "asha"), " dear"); // after the i, offline
    let ben = Part::typed("ben", 6, (2, "asha"), ", all");
    let gone = Part { deleted: [(4, "asha"), (5, "asha"), (6, "asha")].into(), ..Part::default() }; // Ben also deletes "you"
    println!("asha sees  {}", Part::merge(&[base.clone(), asha.clone()]).show());
    println!("ben sees   {}", Part::merge(&[base.clone(), ben.clone(), gone.clone()]).show());

    let parts = [base, asha.clone(), ben, gone, asha]; // the last one comes twice
    let results: BTreeSet<String> = permutations(&parts).iter().map(|order| Part::merge(order).show()).collect();
    let all = Part::merge(&parts);
    println!("all 120 orders of arrival give: {results:?}");
    println!("letters kept for {} visible ones: {}", all.show().len(), all.letters.len());
}
