// 6.7 Resilience: when the neighbours are in trouble
// Program "budget" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 budget.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One deadline for the whole journey. Every step looks at the time that is left. The clock is a number we move ourselves.
struct TooLate(&'static str);

struct Journey {
    now: u32,
    deadline: u32,
}

impl Journey {
    /// takes: how long it lasts today. usual: how long it normally lasts.
    fn call(&mut self, name: &'static str, takes: u32, usual: u32) -> Result<(), TooLate> {
        let left = self.deadline - self.now;
        if left < usual {
            println!("  {:5} ms  {name}: {left} ms left, usually needs {usual}. Not even started", self.now);
            return Err(TooLate(name));
        }
        let spent = takes.min(left);
        self.now += spent;
        if takes > left {
            println!("  {:5} ms  {name}: stopped after {spent} ms, the time is up", self.now);
            return Err(TooLate(name));
        }
        println!("  {:5} ms  {name}: done, {} ms left", self.now, self.deadline - self.now);
        Ok(())
    }
}

fn order(stock_ms: u32, payment_ms: u32, deadline: u32) -> Result<(), TooLate> {
    let mut journey = Journey { now: 0, deadline };
    journey.call("stock", stock_ms, 100)?;
    journey.call("payment", payment_ms, 400)?;
    journey.call("save", 50, 50)
}

fn main() {
    for (stock_ms, payment_ms) in [(100, 400), (700, 400), (100, 5000)] {
        println!("stock takes {stock_ms} ms, payment {payment_ms} ms");
        match order(stock_ms, payment_ms, 1000) {
            Ok(()) => println!("  -> order accepted"),
            Err(TooLate(name)) => println!("  -> sorry, please try again ({name})"),
        }
    }
}
