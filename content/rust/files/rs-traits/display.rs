// 2.3 Traits: shared behaviour
// Example "display" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fmt;

struct Money {
    paise: u64,
}

impl fmt::Display for Money {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "₹{}.{:02}", self.paise / 100, self.paise % 100)
    }
}

fn main() {
    let price = Money { paise: 12_345 };
    println!("Total: {price}");
    let text = price.to_string();     // Display gives to_string for free (a blanket impl)
    println!("{} characters", text.chars().count());
}
