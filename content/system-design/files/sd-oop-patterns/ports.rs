// 8.13 Object oriented design and patterns
// Program "ports" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 ports.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The reminder rule knows only two small promises: somebody tells the hour, and somebody sends a text.
trait Clock {
    fn hour(&self) -> u32;
}

trait Sender {
    fn send(&mut self, to: &str, text: String);
}

struct Reminder<'a> {
    clock: &'a dyn Clock,
    sender: &'a mut dyn Sender,
}

impl Reminder<'_> {
    fn run(&mut self, guests: &[(&str, u32)]) -> &'static str {
        if !(9..20).contains(&self.clock.hour()) {
            return "too late for messages";
        }
        for (name, cents) in guests {
            if *cents < 300 {
                self.sender.send(name, format!("Your card has {:.2} left", f64::from(*cents) / 100.0));
            }
        }
        "done"
    }
}

// for tests: the hour is what we say
struct FixedClock(u32);
impl Clock for FixedClock {
    fn hour(&self) -> u32 {
        self.0
    }
}

// for tests: writes down instead of sending
#[derive(Default)]
struct Notebook {
    sent: Vec<String>,
}
impl Sender for Notebook {
    fn send(&mut self, to: &str, text: String) {
        self.sent.push(format!("({to}, {text})"));
    }
}

fn main() {
    let guests = [("Mira", 550), ("Tom", 120)];
    for hour in [12, 23] {
        let mut book = Notebook::default();
        let result = Reminder { clock: &FixedClock(hour), sender: &mut book }.run(&guests);
        println!("{hour}:00  {result}, {} sent {}", book.sent.len(), book.sent.join(" "));
    }
}
