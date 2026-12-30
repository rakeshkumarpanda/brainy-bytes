//== starter
type Sign = (u32, &'static str, &'static str); // second, person, device

fn online(signs: &[Sign], now: u32, patience: u32) -> Vec<(&'static str, usize)> {
    // your code here
    vec![("?", 0)]
}
//== solution
use std::collections::BTreeMap;

type Sign = (u32, &'static str, &'static str); // second, person, device

fn online(signs: &[Sign], now: u32, patience: u32) -> Vec<(&'static str, usize)> {
    let mut last = BTreeMap::new(); // (person, device) -> last sign
    for &(second, person, device) in signs.iter().filter(|sign| sign.0 <= now) {
        let known = last.entry((person, device)).or_insert(second);
        *known = second.max(*known);
    }
    let mut count = BTreeMap::new(); // sorted by the name
    for ((person, _), second) in last {
        if now - second < patience {
            *count.entry(person).or_insert(0) += 1;
        }
    }
    count.into_iter().collect()
}
//== tests
online(&[(0, "asha", "phone"), (5, "asha", "laptop"), (5, "ben", "phone")], 10, 25)
online(&[(0, "asha", "phone"), (20, "asha", "laptop"), (5, "ben", "phone")], 30, 25)
online(&[(20, "ben", "phone"), (0, "ben", "phone")], 30, 25)
online(&[(50, "ben", "phone")], 30, 25)
online(&[], 30, 25)
