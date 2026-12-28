//@note A BTreeMap keeps its keys sorted, so it is a ready partition. The method range gives the part between two sort keys, and rev reads it backwards. That is the work of bisect in the Python version. The struct Random is a small generator called SplitMix64, because the standard library has no random numbers.
//@varies The random numbers of Rust are others than those of Python, so the number of open orders and of orders in March is another one. The read units are the same, because every order has the same size.
use std::collections::{BTreeMap, HashMap};

type Data = Vec<(&'static str, String)>;
type Item<'a> = (&'a String, &'a Data);

/// Items live in partitions by pk and are sorted by sk inside a partition.
#[derive(Default)]
struct Table {
    parts: HashMap<String, BTreeMap<String, Data>>,
}

impl Table {
    fn put(&mut self, pk: String, sk: String, data: Data) {
        self.parts.entry(pk).or_default().insert(sk, data);
    }

    /// The items of a partition whose sort key begins with the prefix.
    fn query(&self, pk: &str, prefix: &str) -> impl DoubleEndedIterator<Item = Item<'_>> {
        let end = format!("{prefix}\u{ffff}");
        self.parts.get(pk).into_iter().flat_map(move |part| part.range(prefix.to_string()..end.clone()))
    }
}

fn size(items: &[Item]) -> usize {
    let data = |data: &Data| data.iter().map(|(name, value)| name.len() + value.len()).sum::<usize>();
    items.iter().map(|(sk, d)| sk.len() + data(d)).sum()
}

/// Strongly consistent: 4 KB for each unit, rounded up for the whole answer.
fn units(items: &[Item]) -> usize {
    size(items).div_ceil(4096)
}

fn show(what: &str, items: &[Item]) {
    println!("{what:24} {:3} items {:6} bytes {} read units", items.len(), size(items), units(items));
}

fn comma(n: usize) -> String {
    format!("{},{:03}", n / 1000, n % 1000)
}

struct Random(u64);

impl Random {
    /// A whole number from 0 to n - 1.
    fn below(&mut self, n: u64) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        (z ^ (z >> 31)) % n
    }
}

fn main() {
    let mut random = Random(2);
    let mut shop = Table::default();
    for c in 0..2000 {
        let pk = format!("CUSTOMER#{c}");
        shop.put(pk.clone(), "PROFILE".into(), vec![("name", format!("customer {c}")), ("city", "Pune".into())]);
        for n in 0..30 {
            let sk = format!("ORDER#2026-{:02}-{:02}#{n:04}", 1 + random.below(12), 1 + random.below(28));
            let status = ["paid", "paid", "paid", "open"][random.below(4) as usize];
            shop.put(pk.clone(), sk, vec![("status", status.into()), ("text", "x".repeat(350))]);
        }
    }

    let customer = "CUSTOMER#42";
    show("the profile", &shop.query(customer, "PROFILE").collect::<Vec<_>>());
    show("the ten newest orders", &shop.query(customer, "ORDER#").rev().take(10).collect::<Vec<_>>());
    show("orders of March", &shop.query(customer, "ORDER#2026-03").collect::<Vec<_>>());
    show("profile and all orders", &shop.query(customer, "").collect::<Vec<_>>());

    // a question that nobody planned for: all open orders of the whole shop
    let is_open = |data: &Data| data.iter().any(|(name, value)| *name == "status" && value == "open");
    let seen: Vec<Item> = shop.parts.values().flatten().collect();
    let open = seen.iter().filter(|(_, data)| is_open(data)).count();
    println!("all open orders: {} found, {} items read, {} read units", comma(open), comma(seen.len()), comma(units(&seen)));

    // the same question with one more item for each open order, in partitions of its own, one for each month
    let mut months = Table::default();
    for (pk, part) in &shop.parts {
        for (sk, _) in part.iter().filter(|(_, data)| is_open(data)) {
            months.put(format!("OPEN#{}", &sk[6..13]), format!("{}{pk}", &sk[14..]), vec![("customer", pk.clone())]);
        }
    }
    let june: Vec<Item> = months.query("OPEN#2026-06", "").collect();
    println!("open orders of June: {} items, {} read units", june.len(), units(&june));
}
