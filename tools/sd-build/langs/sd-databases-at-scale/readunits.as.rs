//== starter
/// What is left out has its default: no prefix, no limit, no condition.
#[derive(Default)]
struct Options {
    prefix: &'static str,
    newest: bool,
    limit: Option<usize>,
    strong: bool,
    filter: Option<fn(&str) -> bool>, // where is a word of the language, so the name is filter
}

#[derive(Default)]
struct Table {}

impl Table {
    fn put(&mut self, pk: &str, sk: &str, size: u32) {
        // your code here
    }

    fn query(&self, pk: &str, options: Options) -> (Vec<String>, f64) {
        // your code here
        (vec![], 0.0)
    }
}

fn demo() -> Table {
    let mut t = Table::default();
    for n in 1..10 {
        t.put("c1", &format!("ORDER#{n}"), 1000);
    }
    t.put("c1", "PROFILE", 200);
    t.put("c2", "ORDER#1", 9000);
    t
}
//== solution
use std::collections::{BTreeMap, HashMap};

/// What is left out has its default: no prefix, no limit, no condition.
#[derive(Default)]
struct Options {
    prefix: &'static str,
    newest: bool,
    limit: Option<usize>,
    strong: bool,
    filter: Option<fn(&str) -> bool>, // where is a word of the language, so the name is filter
}

#[derive(Default)]
struct Table {
    parts: HashMap<String, BTreeMap<String, u32>>, // pk -> sort key -> size, sorted by the sort key
}

impl Table {
    fn put(&mut self, pk: &str, sk: &str, size: u32) {
        self.parts.entry(pk.to_string()).or_default().insert(sk.to_string(), size);
    }

    fn query(&self, pk: &str, options: Options) -> (Vec<String>, f64) {
        let part = self.parts.get(pk).into_iter().flatten();
        let mut read: Vec<_> = part.filter(|(sk, _)| sk.starts_with(options.prefix)).collect();
        if options.newest {
            read.reverse();
        }
        read.truncate(options.limit.unwrap_or(usize::MAX));
        let size: u32 = read.iter().map(|(_, size)| **size).sum();
        let units = f64::from(size.div_ceil(4096).max(1));
        let passes = |sk: &str| options.filter.is_none_or(|filter| filter(sk));
        let found = read.into_iter().map(|(sk, _)| sk.clone()).filter(|sk| passes(sk)).collect();
        (found, if options.strong { units } else { units / 2.0 })
    }
}

fn demo() -> Table {
    let mut t = Table::default();
    for n in 1..10 {
        t.put("c1", &format!("ORDER#{n}"), 1000);
    }
    t.put("c1", "PROFILE", 200);
    t.put("c2", "ORDER#1", 9000);
    t
}
//== tests
demo().query("c1", Options { prefix: "PROFILE", strong: true, ..Default::default() })
demo().query("c1", Options { prefix: "ORDER#", newest: true, limit: Some(3), ..Default::default() })
demo().query("c1", Options { prefix: "ORDER#", strong: true, ..Default::default() }).1
demo().query("c1", Options { prefix: "ORDER#", strong: true, filter: Some(|sk| sk.ends_with('4')), ..Default::default() })
demo().query("c2", Options { strong: false, ..Default::default() })
demo().query("nobody", Options { strong: true, ..Default::default() })
