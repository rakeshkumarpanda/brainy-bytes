// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "twoways" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 twoways.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

use std::collections::HashMap;
use std::rc::Rc;

type Listener = Rc<dyn Fn(&mut Bus)>;

#[derive(Default)]
struct Bus {
    listeners: HashMap<&'static str, Vec<Listener>>,
    log: Vec<&'static str>,
}

impl Bus {
    fn on(&mut self, event: &'static str, listener: impl Fn(&mut Bus) + 'static) {
        self.listeners.entry(event).or_default().push(Rc::new(listener));
    }

    fn send(&mut self, event: &'static str) {
        self.log.push(event);
        for listener in self.listeners.get(event).cloned().unwrap_or_default() {
            listener(self);
        }
    }
}

type Kitchen = fn() -> &'static str;

/// Choreography: each team listens for one event and says another. Nobody knows the whole.
fn dance(kitchen: Kitchen) -> String {
    let mut bus = Bus::default();
    bus.on("order placed", |bus| bus.send("paid")); // payment team
    bus.on("paid", move |bus| bus.send(kitchen())); // kitchen team
    bus.on("cooked", |bus| bus.send("delivered")); // courier team
    bus.on("kitchen closed", |bus| bus.send("money returned")); // payment team again
    bus.send("order placed");
    bus.log.join(" > ")
}

/// Orchestration: one program knows the way, calls the others and looks at each answer.
fn conductor(kitchen: Kitchen) -> String {
    let answer = kitchen();
    let next = match answer {
        "cooked" => "delivered".to_string(),
        "kitchen closed" => "money returned".to_string(),
        _ => format!("STOP, I do not know the answer '{answer}'"),
    };
    format!("order placed > paid > {answer} > {next}")
}

fn main() {
    let days: [(&str, Kitchen); 3] = [
        ("a good day", || "cooked"),
        ("no gas", || "kitchen closed"),
        ("the kitchen renames its event", || "meal ready"),
    ];
    for (name, kitchen) in days {
        println!("{name}");
        println!("  dance:     {}", dance(kitchen));
        println!("  conductor: {}", conductor(kitchen));
    }
}
