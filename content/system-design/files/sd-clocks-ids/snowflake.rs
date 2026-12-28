// 4.2 Time, order and unique ids
// Program "snowflake" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 snowflake.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A maker of ids in the way of Snowflake: 41 bits of time, 10 bits of machine, 12 bits of counter.
const EPOCH: i64 = 1_700_000_000_000; // our own year zero, in milliseconds

struct Maker {
    machine: i64,
    last: i64,
    n: i64,
}

impl Maker {
    fn new(machine: i64) -> Self {
        Maker { machine, last: -1, n: 0 }
    }

    fn make(&mut self, now: i64) -> Result<i64, String> {
        if now < self.last {
            return Err(format!("the clock went back by {} ms, no id", self.last - now));
        }
        if now == self.last {
            self.n += 1;
            if self.n == 4096 {
                return Err("4096 ids in one millisecond, wait for the next".to_string());
            }
        } else {
            (self.last, self.n) = (now, 0);
        }
        Ok((now - EPOCH) << 22 | self.machine << 12 | self.n)
    }
}

fn read(id: i64) -> String {
    format!("time {}, machine {}, counter {}", id >> 22, id >> 12 & 1023, id & 4095)
}

fn main() -> Result<(), String> {
    let mut m = Maker::new(7);
    let t = EPOCH + 5;
    for now in [t, t, t + 1] {
        let x = m.make(now)?;
        println!("{x:12}  = {}", read(x));
    }
    let other = Maker::new(8).make(t + 1)?;
    println!("{other:12}  = {}   from machine 8", read(other));
    if let Err(reason) = m.make(t - 20) {
        println!("refused: {reason}");
    }
    let years = 2f64.powi(41) / 1000.0 / 86400.0 / 365.25;
    println!("years until 41 bits are used up: {years:.1}");
    println!("ids per second from one machine, at most: {}", 4096 * 1000);
    Ok(())
}
