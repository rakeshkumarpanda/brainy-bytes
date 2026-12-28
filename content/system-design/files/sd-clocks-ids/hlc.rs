// 4.2 Time, order and unique ids
// Program "hlc" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 hlc.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A hybrid clock: as close to the wall clock as possible, and never out of order.
type Stamp = (i32, i32);

struct Hybrid {
    error: i32,
    l: i32,
    c: i32,
}

impl Hybrid {
    fn new(error: i32) -> Self {
        Hybrid { error, l: 0, c: 0 }
    }

    /// A local event, or a message leaves.
    fn now(&mut self, true_time: i32) -> Stamp {
        let wall = true_time + self.error;
        if wall > self.l {
            (self.l, self.c) = (wall, 0);
        } else {
            self.c += 1;
        }
        (self.l, self.c)
    }

    /// A message with a stamp comes in.
    fn receive(&mut self, true_time: i32, (ml, mc): Stamp) -> Stamp {
        let wall = true_time + self.error;
        let largest = wall.max(self.l).max(ml);
        self.c = match (largest == self.l, largest == ml) {
            (true, true) => self.c.max(mc) + 1,
            (true, false) => self.c + 1,
            (false, true) => mc + 1,
            (false, false) => 0,
        };
        self.l = largest;
        (self.l, self.c)
    }
}

fn main() {
    let (mut a, mut b) = (Hybrid::new(0), Hybrid::new(-100)); // the clock of B is 100 ms behind
    let s1 = a.now(1000);
    println!("true 1000  A writes            wall {}  stamp {s1:?}", 1000);
    let s2 = b.receive(1020, s1);
    println!("true 1020  B hears of it       wall {}   stamp {s2:?}", 1020 - 100);
    let s3 = b.now(1050);
    println!("true 1050  B writes            wall {}   stamp {s3:?}", 1050 - 100);
    let s4 = b.now(1130);
    println!("true 1130  B writes again      wall {}  stamp {s4:?}", 1130 - 100);
    let right = [s1, s2, s3, s4].is_sorted_by(|x, y| x < y);
    let walls = [1000, 920, 950, 1030].is_sorted_by(|x, y| x < y);
    println!("in the right order: {right} | by the wall clocks it would be: {walls}");
}
