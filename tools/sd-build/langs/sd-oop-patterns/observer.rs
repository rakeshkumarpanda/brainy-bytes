//@note A listener in Rust says with its return value that something went wrong. The method checked_div gives None when the divisor is 0, so the listener can turn it into an Err, and nothing has to be caught.
//@varies The problem on the list is the text of our own error.
// The sale announces an event. Whoever is interested has put his name on the list.
use std::collections::HashMap;

struct Order {
    dishes: u32,
    cents: u32,
    guests: u32,
    to: &'static str,
}

type Listener = fn(&Order) -> Result<(), String>;

#[derive(Default)]
struct Bus {
    listeners: HashMap<&'static str, Vec<(&'static str, Listener)>>,
    problems: Vec<(&'static str, String)>,
}

impl Bus {
    fn on(&mut self, event: &'static str, name: &'static str, listener: Listener) {
        self.listeners.entry(event).or_default().push((name, listener));
    }

    fn announce(&mut self, event: &str, data: &Order) {
        for (name, listener) in self.listeners.get(event).into_iter().flatten() {
            if let Err(e) = listener(data) {
                self.problems.push((name, e));
            }
        }
    }
}

fn stock(order: &Order) -> Result<(), String> {
    println!("  stock: minus {}", order.dishes);
    Ok(())
}

fn points(order: &Order) -> Result<(), String> {
    let points = order.cents.checked_div(order.guests).ok_or("division by zero")?;
    println!("  points: plus {points}");
    Ok(())
}

fn mail(order: &Order) -> Result<(), String> {
    println!("  mail to {}", order.to);
    Ok(())
}

fn main() {
    let mut bus = Bus::default();
    bus.on("sold", "stock", stock);
    bus.on("sold", "points", points);
    bus.on("sold", "mail", mail);

    for order in [Order { dishes: 2, cents: 900, guests: 2, to: "mira" }, Order { dishes: 1, cents: 650, guests: 0, to: "tom" }] {
        println!("sold for {}", order.cents);
        bus.announce("sold", &order);
    }
    println!("problems to look at: {:?}", bus.problems);
}
