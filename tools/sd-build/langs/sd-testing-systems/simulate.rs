//@note The random numbers come from a small generator with a seed, because Rust has none in its standard library. For real async code, the crates turmoil and madsim build such worlds.
//@varies The random numbers are others than those of Python. Here 10 of the 300 worlds are wrong, and the first of them has the seed 36. The diary shows the same mistake, payment 2 comes for the second time after payment 3.
// A whole small world in one program: a client, a bank, and a network that loses, delays and doubles. One seed rules it.
use std::collections::HashSet;

struct Random(u64);

impl Random {
    /// A number from 0 up to 1. The generator is called SplitMix64.
    fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) >> 11) as f64 / (1_u64 << 53) as f64
    }
}

#[derive(Debug, Clone, Copy)]
enum Message {
    Pay,  // to the client itself: it is time to pay
    Take, // to the bank
    Done, // to the client
}
use Message::{Done, Pay, Take};

struct World {
    rng: Random,
    clock: f64,
    events: Vec<(f64, Message, u32)>, // time, message, payment
    log: Vec<String>,
}

impl World {
    fn send(&mut self, message: Message, payment: u32) {
        let copies = match self.rng.next() {
            chance if chance < 0.02 => 0, // lost
            chance if chance < 0.98 => 1, // delivered
            _ => 2,                       // delivered twice
        };
        for _ in 0..copies {
            let time = self.clock + 0.01 + self.rng.next() * 0.89;
            self.events.push((time, message, payment));
        }
    }

    fn later(&mut self, seconds: f64, payment: u32) {
        self.events.push((self.clock + seconds, Pay, payment));
    }

    fn next(&mut self) -> Option<(f64, Message, u32)> {
        let (i, _) = self.events.iter().enumerate().min_by(|(_, a), (_, b)| a.0.total_cmp(&b.0))?;
        Some(self.events.swap_remove(i))
    }

    fn run(&mut self, remember_all: bool) -> i32 {
        let (mut balance, mut last) = (100, 0);
        let (mut seen, mut confirmed) = (HashSet::new(), HashSet::new());
        for payment in 1..=3 {
            self.later(f64::from(payment), payment); // three payments of 10
        }
        while self.clock < 60.0 {
            let Some((time, message, payment)) = self.next() else { break };
            self.clock = time; // the clock jumps to the next event
            let to = if let Take = message { "bank" } else { "client" };
            self.log.push(format!("{time:6.2} s  {to:6} {message:?} {payment}"));
            match message {
                Pay if confirmed.contains(&payment) => {}
                Pay => {
                    self.send(Take, payment);
                    self.later(2.0, payment); // no answer after two seconds: once more
                }
                Done => {
                    confirmed.insert(payment);
                }
                Take => {
                    let known = if remember_all { seen.contains(&payment) } else { payment == last };
                    if !known {
                        balance -= 10;
                    }
                    seen.insert(payment);
                    last = payment;
                    self.send(Done, payment);
                }
            }
        }
        balance
    }
}

fn world(seed: u64) -> World {
    World { rng: Random(10 * seed), clock: 0.0, events: Vec::new(), log: Vec::new() }
}

fn main() {
    const SEEDS: u64 = 300;
    let wrong = |remember_all| (0..SEEDS).filter(|s| world(*s).run(remember_all) != 70).collect::<Vec<u64>>();
    let bad = wrong(false);
    let first = bad[0];
    println!("the bank remembers the last payment: {} of {SEEDS} worlds are wrong, first seed {first}", bad.len());
    let mut diary = world(first);
    println!("seed {first} again: {} and again: {}", diary.run(false), world(first).run(false));
    for line in diary.log.iter().filter(|line| line.contains("Take")) {
        println!("{line}");
    }
    println!("the bank remembers all payments: {} wrong", wrong(true).len());
}
