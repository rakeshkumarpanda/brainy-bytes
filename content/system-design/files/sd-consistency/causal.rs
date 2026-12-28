// 4.3 Consistency: what readers may expect
// Program "causal" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 causal.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A copy that shows a message only when everything that its writer had seen is there too.
#[derive(Clone, Copy)]
struct Message {
    name: &'static str,
    needs: &'static [&'static str],
}

struct Replica {
    careful: bool,
    shown: Vec<&'static str>,
    waiting: Vec<Message>,
}

impl Replica {
    fn ready(&self, m: &Message) -> bool {
        !self.careful || m.needs.iter().all(|n| self.shown.contains(n))
    }

    fn receive(&mut self, message: Message) {
        self.waiting.push(message);
        while let Some(i) = self.waiting.iter().position(|m| self.ready(m)) {
            let free = self.waiting.remove(i);
            self.shown.push(free.name);
        }
    }
}

fn main() {
    let lost = Message { name: "A: I lost my ring", needs: &[] };
    let found = Message { name: "A: I found it", needs: &["A: I lost my ring"] };
    let nice = Message { name: "B: how wonderful", needs: &["A: I lost my ring", "A: I found it"] };
    let cat = Message { name: "C: my cat sleeps", needs: &[] };

    let arrivals = [lost, nice, cat, found]; // the order in which the messages reach Tokyo
    for careful in [false, true] {
        let mut tokyo = Replica { careful, shown: vec![], waiting: vec![] };
        println!("{}", if careful { "causal copy:" } else { "simple copy:" });
        for message in arrivals {
            tokyo.receive(message);
            let seen: Vec<&str> = tokyo.shown.iter().map(|s| &s[3..]).collect();
            println!("   {:15} arrives, readers see: {}", &message.name[3..], seen.join(" | "));
        }
    }
}
