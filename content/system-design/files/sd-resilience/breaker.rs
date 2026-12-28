// 6.7 Resilience: when the neighbours are in trouble
// Program "breaker" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 breaker.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A circuit breaker. The clock is handed over, so that we can move it by hand.
use std::cell::Cell;
use std::fmt;

#[derive(Clone, Copy, PartialEq)]
enum State {
    Closed,
    Open { since: u32 },
    HalfOpen,
}

impl fmt::Display for State {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.pad(match self {
            State::Closed => "closed",
            State::Open { .. } => "open",
            State::HalfOpen => "half open",
        })
    }
}

enum Trouble<E> {
    Refused,
    Failed(E),
}

struct Breaker<C> {
    clock: C,
    limit: u32,
    rest: u32,
    state: State,
    failures: u32,
}

impl<C: Fn() -> u32> Breaker<C> {
    fn new(clock: C, limit: u32, rest: u32) -> Self {
        Breaker { clock, limit, rest, state: State::Closed, failures: 0 }
    }

    fn call<T, E>(&mut self, work: impl FnOnce() -> Result<T, E>) -> Result<T, Trouble<E>> {
        if let State::Open { since } = self.state {
            if (self.clock)() < since + self.rest {
                return Err(Trouble::Refused);
            }
            self.state = State::HalfOpen;
        }
        match work() {
            Ok(result) => {
                (self.state, self.failures) = (State::Closed, 0);
                Ok(result)
            }
            Err(error) => {
                self.failures += 1;
                if self.state == State::HalfOpen || self.failures >= self.limit {
                    self.state = State::Open { since: (self.clock)() };
                }
                Err(Trouble::Failed(error))
            }
        }
    }
}

const HEALTHY_FROM: u32 = 20;

fn main() {
    let time = Cell::new(0);
    let reviews = || if time.get() < HEALTHY_FROM { Err("no answer after 1 s") } else { Ok("5 stars") };
    let mut breaker = Breaker::new(|| time.get(), 3, 10);
    let mut waited = 0;
    for second in [0, 2, 4, 6, 8, 13, 15, 16, 22, 24, 26] {
        time.set(second);
        let answer = match breaker.call(reviews) {
            Ok(stars) => stars.into(),
            Err(Trouble::Refused) => "page without stars (not even tried)".into(),
            Err(Trouble::Failed(error)) => {
                waited += 1;
                format!("page without stars ({error})")
            }
        };
        println!("second {second:2}  {:9} {answer}", breaker.state);
    }
    println!("customers who waited for nothing: {waited}");
}
