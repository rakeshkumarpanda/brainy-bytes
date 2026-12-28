// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "gaps" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 gaps.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

struct Account {
    rupees: i32,
    waiting: i32,
}

impl Account {
    fn spend(&mut self, rupees: i32) -> &'static str {
        let free = self.rupees - self.waiting;
        if free < rupees {
            return "refused";
        }
        self.rupees -= rupees;
        "allowed"
    }
}

fn money_seen_too_early() -> (&'static str, i32) {
    let mut a = Account { rupees: 100, waiting: 0 };
    a.rupees += 700; // saga 1, step 1: a refund is paid in
    let second = a.spend(500); // saga 2 sees the money and spends it
    a.rupees -= 700; // saga 1 fails later and takes the refund back
    (second, a.rupees)
}

fn old_value_written_back() -> i32 {
    let mut a = Account { rupees: 1000, waiting: 0 };
    let before = a.rupees; // saga 1 remembers what it found
    a.rupees -= 700; // saga 1, step 1
    a.spend(100); // saga 2 buys something and succeeds
    a.rupees = before; // saga 1 undoes by writing the old value
    a.rupees
}

fn with_a_mark() -> (&'static str, i32) {
    let mut a = Account { rupees: 100, waiting: 0 };
    a.rupees += 700;
    a.waiting += 700; // the money is there, and nobody may use it yet
    let second = a.spend(500);
    a.rupees -= 700;
    a.waiting -= 700;
    (second, a.rupees)
}

fn main() {
    let (second, left) = money_seen_too_early();
    println!("seen too early:     saga 2 was {second} {left} rupees left");
    println!("old value put back: {} rupees, but 1000 - 100 = 900", old_value_written_back());
    let (second, left) = with_a_mark();
    println!("with a mark:        saga 2 was {second} {left} rupees left");
}
