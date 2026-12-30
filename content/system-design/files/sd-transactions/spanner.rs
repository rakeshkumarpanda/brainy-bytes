// 4.5 Isolation anomalies and distributed transactions
// Program "spanner" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 spanner.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two shards, stamps from honest clocks, and a reader who wants one moment everywhere.
const E_MS: u32 = 4; // each clock may be wrong by this much

struct Shard {
    versions: Vec<(u32, i32)>, // stamp and value
    prepared: Option<(u32, i32)>,
    last: u32, // the latest stamp that this shard has given out
}

impl Shard {
    fn new(value: i32) -> Self {
        Shard { versions: vec![(0, value)], prepared: None, last: 0 }
    }

    /// Promise, and name a stamp that is later than everything this shard has given out.
    fn prepare(&mut self, now: u32, value: i32) -> u32 {
        self.last = self.last.max(now) + 1;
        self.prepared = Some((self.last, value));
        self.last
    }

    fn commit(&mut self, stamp: u32) {
        if let Some((_, value)) = self.prepared.take() {
            self.versions.push((stamp, value));
            self.last = self.last.max(stamp);
        }
    }

    fn read(&self, at: u32) -> Option<i32> {
        if self.prepared.is_some_and(|(stamp, _)| stamp <= at) {
            return None; // something may still get a stamp before this moment
        }
        self.versions.iter().rev().find(|(stamp, _)| *stamp <= at).map(|(_, value)| *value)
    }
}

fn main() {
    let (mut delhi, mut london) = (Shard::new(100), Shard::new(100));
    let mut real = 1000; // the true time in ms, nobody knows this number exactly
    let (p1, p2) = (delhi.prepare(real + 2, 70), london.prepare(real - 3, 130));
    println!("proposed stamps: delhi {p1}  london {p2}");
    let latest = real + 3 + E_MS; // the coordinator's clock is 3 ms ahead, plus the error
    let stamp = p1.max(p2).max(latest);
    println!("commit stamp: {stamp}");
    println!("a reader asks for the moment 1005 now: {:?} {:?} (both must wait)", delhi.read(1005), london.read(1005));
    while real + 3 - E_MS <= stamp {
        real += 1; // commit wait
    }
    println!("answer to the client at true time {real} after waiting {} ms", real - 1000);
    delhi.commit(stamp);
    london.commit(stamp);
    for at in [999, 1006, 1007, 1020] {
        if let (Some(a), Some(b)) = (delhi.read(at), london.read(at)) {
            println!("read at {at}: delhi {a:3}  london {b:3}  sum {}", a + b);
        }
    }
}
