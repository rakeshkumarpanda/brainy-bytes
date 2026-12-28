// 3.5 Replication
// Program "crdt" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 crdt.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

use std::collections::{BTreeSet, HashMap, HashSet};

type Counts = HashMap<&'static str, i32>;

/// The larger number in each place.
fn merge(mut a: Counts, b: &Counts) -> Counts {
    for (&device, &n) in b {
        let mine = a.entry(device).or_insert(0);
        *mine = n.max(*mine);
    }
    a
}

/// The items in every possible order.
fn permutations(items: &[usize]) -> Vec<Vec<usize>> {
    if items.is_empty() {
        return vec![vec![]];
    }
    let mut orders = Vec::new();
    for i in 0..items.len() {
        let mut others = items.to_vec();
        let first = others.remove(i);
        for rest in permutations(&others) {
            orders.push([vec![first], rest].concat());
        }
    }
    orders
}

// a shopping basket: every added thing gets a tag of its own, a removal lists the tags that it has seen
#[derive(Default)]
struct Basket {
    added: HashSet<(String, String)>,
    removed: HashSet<(String, String)>,
}

impl Basket {
    fn add(&mut self, thing: &str, tag: &str) {
        self.added.insert((thing.to_string(), tag.to_string()));
    }

    fn remove(&mut self, thing: &str) {
        self.removed.extend(self.added.iter().filter(|(name, _)| name == thing).cloned());
    }

    fn merge(&mut self, other: &Basket) {
        self.added.extend(other.added.iter().cloned());
        self.removed.extend(other.removed.iter().cloned());
    }

    /// The names that are left, sorted, every name once.
    fn things(&self) -> BTreeSet<&String> {
        self.added.difference(&self.removed).map(|(thing, _)| thing).collect()
    }
}

fn main() {
    // three phones counted alone. Likes and withdrawn likes are kept apart.
    let plus: [Counts; 3] = [[("a", 5)].into(), [("b", 2)].into(), [("c", 4)].into()];
    let minus: [Counts; 3] = [[("a", 1)].into(), [].into(), [("c", 1)].into()];

    let mut results = HashSet::new();
    // phone 0 even sends its state twice
    for order in permutations(&[0, 1, 2, 0]) {
        let (mut p, mut m) = (Counts::new(), Counts::new());
        for i in order {
            p = merge(p, &plus[i]);
            m = merge(m, &minus[i]);
        }
        results.insert(p.values().sum::<i32>() - m.values().sum::<i32>());
    }
    println!("counter, all orders give: {results:?}");

    let (mut phone, mut laptop) = (Basket::default(), Basket::default());
    phone.add("milk", "p1");
    phone.add("tea", "p2");
    laptop.merge(&phone);
    println!("both see: {:?}", laptop.things());
    phone.remove("milk"); // on the phone, without a network
    laptop.add("milk", "l1"); // at the same time on the laptop
    laptop.remove("tea");
    phone.merge(&laptop);
    laptop.merge(&phone);
    println!("phone:  {:?}  laptop: {:?}", phone.things(), laptop.things());
    phone.remove("milk");
    laptop.merge(&phone);
    println!(
        "after one more removal: {:?}  tags kept: {} added, {} removed",
        laptop.things(), laptop.added.len(), laptop.removed.len()
    );
}
