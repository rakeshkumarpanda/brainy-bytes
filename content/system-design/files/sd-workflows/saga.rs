// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "saga" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 saga.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

struct Failed(&'static str);
struct NoAnswer;

/// What a saga needs to know about each step.
trait Companies {
    fn book(&mut self, what: &'static str) -> Result<(), Failed>;
    fn cancel(&mut self, what: &'static str) -> Result<(), NoAnswer>;
}

/// Three companies. Each one has its own records, and there is no transaction across them.
#[derive(Default)]
struct Trip {
    booked: Vec<(&'static str, &'static str)>,
    no_car: bool,
    hotel_line_bad: u32,
}

impl Companies for Trip {
    fn book(&mut self, what: &'static str) -> Result<(), Failed> {
        if what == "car" && self.no_car {
            return Err(Failed("no car left"));
        }
        self.booked.push((what, "booked"));
        Ok(())
    }

    fn cancel(&mut self, what: &'static str) -> Result<(), NoAnswer> {
        if what == "hotel" && self.hotel_line_bad > 0 {
            self.hotel_line_bad -= 1;
            return Err(NoAnswer);
        }
        for (name, state) in &mut self.booked {
            if *name == what {
                *state = "cancelled"; // doing it twice gives the same result
            }
        }
        Ok(())
    }
}

/// Go forward, and on a failure undo what was done, last one first.
fn saga(steps: &[&'static str], companies: &mut impl Companies) -> &'static str {
    let mut done = vec![];
    for name in steps {
        match companies.book(name) {
            Ok(()) => {
                println!("  done     {name}");
                done.push(name);
            }
            Err(Failed(why)) => {
                println!("  failed   {name} because {why}");
                for old in done.iter().rev() {
                    let mut tries = 1;
                    while companies.cancel(old).is_err() {
                        tries += 1; // an undo may never be given up
                    }
                    println!("  undone   {old} at try {tries}");
                }
                return "nothing booked";
            }
        }
    }
    "trip booked"
}

fn main() {
    for mut trip in [Trip::default(), Trip { no_car: true, hotel_line_bad: 2, ..Trip::default() }] {
        println!("{}", saga(&["flight", "hotel", "car"], &mut trip));
        let records: Vec<String> = trip.booked.iter().map(|(what, state)| format!("{what}: {state}")).collect();
        println!("  records: {{{}}}", records.join(", "));
    }
}
