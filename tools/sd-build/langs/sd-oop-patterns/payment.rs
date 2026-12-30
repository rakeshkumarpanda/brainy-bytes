/// The promise: take the money and return true, or change nothing and return false.
//@ trait is the word of Rust for a promise. A method without a body must be written by every type that keeps it.
trait Payment {
    fn pay(&mut self, cents: u32) -> bool;
    fn name(&self) -> &str;
}

struct LunchCard {
    //@ A field without pub is private for the module.
    cents: u32,
}

//@ This block says that a LunchCard is a Payment, and the compiler checks that nothing is missing.
impl Payment for LunchCard {
    fn pay(&mut self, cents: u32) -> bool {
        if cents > self.cents {
            return false;
        }
        self.cents -= cents;
        true
    }

    fn name(&self) -> &str {
        "LunchCard"
    }
}

struct Voucher {
    used: bool,
}

impl Payment for Voucher {
    fn pay(&mut self, cents: u32) -> bool {
        if self.used || cents > 700 {
            return false;
        }
        self.used = true;
        true
    }

    fn name(&self) -> &str {
        "Voucher"
    }
}

//@ Box<dyn Payment> is any type that keeps the promise, so the kinds may be mixed in one list.
fn buy(dish: &str, cents: u32, ways: &mut [Box<dyn Payment>]) -> String {
    for way in ways {
        if way.pay(cents) {
            return format!("{dish}: paid with {}", way.name());
        }
    }
    format!("{dish}: please pay in cash")
}

fn main() {
    let mut ways: Vec<Box<dyn Payment>> = vec![Box::new(Voucher { used: false }), Box::new(LunchCard { cents: 1000 })];
    println!("{}", buy("soup", 450, &mut ways));
    println!("{}", buy("fish", 650, &mut ways));
    println!("{}", buy("rice", 500, &mut ways));
}
