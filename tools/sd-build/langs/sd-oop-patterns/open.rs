//@note The promise is a trait. Box<dyn PriceRule> means any type that keeps it, so rules of different kinds fit into one map.
// Prices by kind of guest. A new kind is a new type and one more entry, and total() is never opened again.
use std::collections::HashMap;

trait PriceRule {
    fn price(&self, cents: u32) -> u32;
}

struct FullPrice;
impl PriceRule for FullPrice {
    fn price(&self, cents: u32) -> u32 {
        cents
    }
}

struct StudentPrice;
impl PriceRule for StudentPrice {
    fn price(&self, cents: u32) -> u32 {
        cents * 70 / 100
    }
}

struct StaffPrice;
impl PriceRule for StaffPrice {
    fn price(&self, cents: u32) -> u32 {
        cents.saturating_sub(200) // never below 0
    }
}

type Rules = HashMap<&'static str, Box<dyn PriceRule>>;

fn total(rules: &Rules, kind: &str, dishes: &[u32]) -> u32 {
    let rule = &rules[kind];
    dishes.iter().map(|&cents| rule.price(cents)).sum()
}

// added on Friday, in a new file
struct HappyHour;
impl PriceRule for HappyHour {
    fn price(&self, cents: u32) -> u32 {
        cents / 2
    }
}

fn main() {
    let mut rules = Rules::new();
    rules.insert("guest", Box::new(FullPrice));
    rules.insert("student", Box::new(StudentPrice));
    rules.insert("staff", Box::new(StaffPrice));

    let lunch = [650, 250];
    for kind in ["guest", "student", "staff"] {
        println!("{kind:8}{:5}", total(&rules, kind, &lunch));
    }

    rules.insert("happy", Box::new(HappyHour));
    println!("{:8}{:5}", "happy", total(&rules, "happy", &lunch));
}
