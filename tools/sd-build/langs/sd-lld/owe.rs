use std::collections::BTreeMap;

/// A table from name to cents, in the order of the names.
type Cents = BTreeMap<&'static str, i32>;

struct Payment {
    from: &'static str,
    to: &'static str,
    cents: i32,
}

/// Shares the last cents out one by one, so that the shares always add up.
fn equal(cents: i32, people: &[&'static str]) -> Cents {
    let n = people.len() as i32;
    let share = |i: i32| cents / n + i32::from(i < cents % n);
    people.iter().zip(0..).map(|(person, i)| (*person, share(i))).collect()
}

struct Group {
    balance: Cents, // above zero: gets money. The sum is always 0
}

impl Group {
    fn new(people: &[&'static str]) -> Self {
        Group { balance: people.iter().map(|p| (*p, 0)).collect() }
    }

    fn spend(&mut self, payer: &'static str, cents: i32, shares: &Cents) -> bool {
        let sum: i32 = shares.values().sum();
        let known = shares.keys().chain([&payer]).all(|p| self.balance.contains_key(p));
        //@ All checks stand before the first change. A wrong expense leaves everything as it was.
        if cents <= 0 || sum != cents || !known {
            return false;
        }
        //@ The payer gets the full amount, and all who share it pay their part, the payer too if he took part.
        *self.balance.entry(payer).or_default() += cents;
        for (person, share) in shares {
            *self.balance.entry(person).or_default() -= share;
        }
        true
    }

    fn settle(&self) -> Vec<Payment> {
        let mut left = self.balance.clone(); // a copy, so that the balances stay as they are
        let mut plan = vec![];
        //@ min_by_key takes the first of two equal ones. The names are in order, so the result is the same on each run.
        while let Some((&from, &low)) = left.iter().min_by_key(|(_, cents)| **cents)
            && let Some((&to, &high)) = left.iter().min_by_key(|(_, cents)| -**cents)
            && high > 0
        {
            let cents = high.min(-low);
            left.insert(from, low + cents);
            left.insert(to, high - cents);
            plan.push(Payment { from, to, cents });
        }
        plan
    }
}

fn main() {
    let everybody = ["Ana", "Ben", "Cem", "Dia"];
    let mut trip = Group::new(&everybody);
    trip.spend("Ana", 10000, &equal(10000, &["Ana", "Ben", "Cem"]));
    trip.spend("Ben", 6000, &equal(6000, &everybody));
    trip.spend("Cem", 2500, &Cents::from([("Ana", 1000), ("Dia", 1500)]));
    let accepted = trip.spend("Dia", 900, &Cents::from([("Ana", 400), ("Ben", 400)]));
    println!("wrong sum: {}", if accepted { "yes" } else { "no" });
    let balances: Vec<_> = trip.balance.iter().map(|(p, c)| format!("{p} {c}")).collect();
    println!("balances: {}", balances.join(" "));
    println!("sum: {}", trip.balance.values().sum::<i32>());
    for p in trip.settle() {
        println!("{} gives {} {}", p.from, p.to, p.cents);
    }
}
