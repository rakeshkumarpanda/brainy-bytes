// 1.3 Structs and methods
// Example "selfmove" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

struct Ticket {
    id: u32,
    used: bool,
}

impl Ticket {
    fn new(id: u32) -> Self {
        Ticket { id, used: false }
    }
    fn is_used(&self) -> bool {
        self.used
    }
    fn punch(&mut self) {
        self.used = true;
    }
    fn into_receipt(self) -> String {          // takes ownership: the ticket is gone after
        format!("receipt for ticket {}", self.id)
    }
}

fn main() {
    let mut t = Ticket::new(7);
    println!("used? {}", t.is_used());
    t.punch();
    println!("used? {}", t.is_used());
    let r = t.into_receipt();
    println!("{r}");
}
